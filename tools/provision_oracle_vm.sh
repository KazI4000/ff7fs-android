#!/usr/bin/env bash
set -euo pipefail

echo "=== FF7FS Automated Oracle Cloud VM Provisioner ==="

# 1. Install Oracle Cloud CLI (oci) if not already installed
if ! command -v oci >/dev/null 2>&1; then
    echo "[1/5] Installing Oracle Cloud CLI..."
    bash -c "$(curl -L https://raw.https://githubusercontent.comoracle/oci-cli/master/scripts/install/install.sh)" -- --accept-all-defaults
    export PATH="$HOME/bin:$PATH"
fi

# 2. Configure OCI authentication if not yet configured
if [ ! -f "$HOME/.oci/config" ]; then
    echo ""
    echo "[2/5] Running 'oci setup bootstrap' — a browser login window will open."
    echo "      Sign in to your Oracle Cloud account and select your Home Region (e.g. uk-london-1)."
    oci setup bootstrap
fi

TENANCY_OCID=$(grep -E '^tenancy=' "$HOME/.oci/config" | head -n1 | cut -d'=' -f2 | tr -d '[:space:]')
REGION=$(grep -E '^region=' "$HOME/.oci/config" | head -n1 | cut -d'=' -f2 | tr -d '[:space:]')
echo "[ok] Using Tenancy: ${TENANCY_OCID} | Region: ${REGION}"

# 3. Generate SSH keypair if needed
SSH_KEY="$HOME/.ssh/ff7fs_oracle_ed25519"
if [ ! -f "${SSH_KEY}" ]; then
    mkdir -p "$HOME/.ssh"
    ssh-keygen -t ed25519 -f "${SSH_KEY}" -N "" -q
    echo "[ok] Generated SSH key: ${SSH_KEY}"
fi

# 4. Find Availability Domain, VCN/Subnet, and Ubuntu 24.04 ARM/AMD image
AD=$(oci iam availability-domain list --compartment-id "${TENANCY_OCID}" --query 'data[0].name' --raw-output)
echo "[ok] Availability Domain: ${AD}"

VCN_ID=$(oci network vcn list --compartment-id "${TENANCY_OCID}" --query 'data[0].id' --raw-output 2>/dev/null || true)
if [ -z "${VCN_ID}" ] || [ "${VCN_ID}" = "null" ]; then
    echo "[3/5] Creating VCN, Internet Gateway, Route Table, and Public Subnet..."
    VCN_ID=$(oci network vcn create --compartment-id "${TENANCY_OCID}" --cidr-block "10.0.0.0/16" --display-name "ff7fs-vcn" --dns-label "ff7fsvcn" --wait-for-state AVAILABLE --query 'data.id' --raw-output)
    IGW_ID=$(oci network internet-gateway create --compartment-id "${TENANCY_OCID}" --vcn-id "${VCN_ID}" --is-enabled true --display-name "ff7fs-igw" --wait-for-state AVAILABLE --query 'data.id' --raw-output)
    RT_ID=$(oci network vcn get --vcn-id "${VCN_ID}" --query 'data."default-route-table-id"' --raw-output)
    oci network route-table update --rt-id "${RT_ID}" --route-rules "[{\"destination\":\"0.0.0.0/0\",\"destinationType\":\"CIDR_BLOCK\",\"networkEntityId\":\"${IGW_ID}\"}]" --force >/dev/null
    SUBNET_ID=$(oci network subnet create --compartment-id "${TENANCY_OCID}" --vcn-id "${VCN_ID}" --cidr-block "10.0.0.0/24" --display-name "ff7fs-public-subnet" --dns-label "ff7fssubnet" --wait-for-state AVAILABLE --query 'data.id' --raw-output)
else
    SUBNET_ID=$(oci network subnet list --compartment-id "${TENANCY_OCID}" --vcn-id "${VCN_ID}" --query 'data[0].id' --raw-output)
fi

# Open TCP 18080 & UDP 7777 in Default Security List
SL_ID=$(oci network vcn get --vcn-id "${VCN_ID}" --query 'data."default-security-list-id"' --raw-output)
EXISTING_RULES=$(oci network security-list get --security-list-id "${SL_ID}" --query 'data."ingress-security-rules"')
UPDATED_RULES=$(python3 -c '
import json, sys
rules = json.loads(sys.argv[1])
needed = [
    {"source": "0.0.0.0/0", "protocol": "6", "isStateless": False, "tcpOptions": {"destinationPortRange": {"min": 18080, "max": 18080}}},
    {"source": "0.0.0.0/0", "protocol": "17", "isStateless": False, "udpOptions": {"destinationPortRange": {"min": 7777, "max": 7777}}},
]
for n in needed:
    if not any(r.get("protocol") == n["protocol"] and (r.get("tcpOptions") == n.get("tcpOptions") and r.get("udpOptions") == n.get("udpOptions")) for r in rules):
        rules.append(n)
print(json.dumps(rules))
' "${EXISTING_RULES}")
oci network security-list update --security-list-id "${SL_ID}" --ingress-security-rules "${UPDATED_RULES}" --force >/dev/null
echo "[ok] Opened TCP 18080 and UDP 7777 in VCN Security List."

# 5. Launch Always Free VM (try Ampere A1 ARM first, fall back to AMD E2.1.Micro)
echo "[4/5] Launching Always Free Ubuntu VM..."
IMAGE_ARM=$(oci compute image list --compartment-id "${TENANCY_OCID}" --operating-system "Canonical Ubuntu" --operating-system-version "24.04" --shape "VM.Standard.A1.Flex" --sort-by TIMECREATED --sort-order DESC --query 'data[0].id' --raw-output)
INSTANCE_ID=$(oci compute instance launch \
    --compartment-id "${TENANCY_OCID}" \
    --availability-domain "${AD}" \
    --shape "VM.Standard.A1.Flex" \
    --shape-config '{"ocpus": 1, "memoryInGBs": 6}' \
    --image-id "${IMAGE_ARM}" \
    --subnet-id "${SUBNET_ID}" \
    --assign-public-ip true \
    --display-name "ff7fs-match-server" \
    --ssh-authorized-keys-file "${SSH_KEY}.pub" \
    --wait-for-state RUNNING \
    --query 'data.id' --raw-output 2>/dev/null || true)

if [ -z "${INSTANCE_ID}" ] || [ "${INSTANCE_ID}" = "null" ]; then
    echo "[warn] Ampere A1 out of capacity in ${AD}; falling back to Always Free VM.Standard.E2.1.Micro..."
    IMAGE_AMD=$(oci compute image list --compartment-id "${TENANCY_OCID}" --operating-system "Canonical Ubuntu" --operating-system-version "24.04" --shape "VM.Standard.E2.1.Micro" --sort-by TIMECREATED --sort-order DESC --query 'data[0].id' --raw-output)
    INSTANCE_ID=$(oci compute instance launch \
        --compartment-id "${TENANCY_OCID}" \
        --availability-domain "${AD}" \
        --shape "VM.Standard.E2.1.Micro" \
        --image-id "${IMAGE_AMD}" \
        --subnet-id "${SUBNET_ID}" \
        --assign-public-ip true \
        --display-name "ff7fs-match-server" \
        --ssh-authorized-keys-file "${SSH_KEY}.pub" \
        --wait-for-state RUNNING \
        --query 'data.id' --raw-output)
fi

PUBLIC_IP=$(oci compute instance list-vnics --instance-id "${INSTANCE_ID}" --query 'data[0]."public-ip"' --raw-output)
echo "[ok] VM Running! Public IPv4: ${PUBLIC_IP}"

# 6. Wait for SSH and run oracle_setup.sh automatically
echo "[5/5] Waiting for SSH on ${PUBLIC_IP} and deploying FF7FS server..."
for i in $(seq 1 30); do
    if ssh -o StrictHostKeyChecking=no -o ConnectTimeout=5 -i "${SSH_KEY}" "ubuntu@${PUBLIC_IP}" "echo ready" >/dev/null 2>&1; then
        break
    fi
    sleep 5
done

scp -o StrictHostKeyChecking=no -i "${SSH_KEY}" tools/oracle_setup.sh "ubuntu@${PUBLIC_IP}:~/oracle_setup.sh"
ssh -t -o StrictHostKeyChecking=no -i "${SSH_KEY}" "ubuntu@${PUBLIC_IP}" "bash ~/oracle_setup.sh"

echo ""
echo "=========================================================="
echo " ALL DONE! Public Server URL: http://${PUBLIC_IP}:18080"
echo " SSH Command: ssh -i ${SSH_KEY} ubuntu@${PUBLIC_IP}"
echo "=========================================================="
