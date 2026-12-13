#!/usr/bin/env bash
set -euo pipefail

export PATH="$HOME/.oci-venv/bin:$HOME/bin:$PATH"
export SUPPRESS_LABEL_WARNING=True

TENANCY_OCID=$(grep -E '^tenancy=' "$HOME/.oci/config" | head -n1 | cut -d'=' -f2 | tr -d '[:space:]')
SSH_KEY="$HOME/.ssh/ff7fs_oracle_ed25519"

VCN_ID=$(oci network vcn list --compartment-id "${TENANCY_OCID}" --query 'data[0].id' --raw-output)
SUBNET_ID=$(oci network subnet list --compartment-id "${TENANCY_OCID}" --vcn-id "${VCN_ID}" --query 'data[0].id' --raw-output)
echo "[ok] VCN & Subnet ready: ${SUBNET_ID}"

# Check if an instance already exists
INSTANCE_ID=$(oci compute instance list --compartment-id "${TENANCY_OCID}" --lifecycle-state RUNNING --query 'data[0].id' --raw-output 2>/dev/null || true)

if [ -z "${INSTANCE_ID}" ] || [ "${INSTANCE_ID}" = "null" ]; then
    IMAGE_ARM=$(oci compute image list --compartment-id "${TENANCY_OCID}" --operating-system "Canonical Ubuntu" --operating-system-version "24.04" --shape "VM.Standard.A1.Flex" --sort-by TIMECREATED --sort-order DESC --query 'data[0].id' --raw-output)
    ADS=$(oci iam availability-domain list --compartment-id "${TENANCY_OCID}" --query 'data[*].name' | python3 -c "import json,sys; print(' '.join(json.load(sys.stdin)))")

    for AD in ${ADS}; do
        echo "[4/5] Trying Ampere A1 (1 OCPU, 6GB RAM) in ${AD}..."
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
            --query 'data.id' --raw-output 2>/dev/null || true)
        if [ -n "${INSTANCE_ID}" ] && [ "${INSTANCE_ID}" != "null" ]; then
            echo "[ok] Launched Ampere A1 in ${AD}!"
            break
        fi
    done
fi

if [ -z "${INSTANCE_ID}" ] || [ "${INSTANCE_ID}" = "null" ]; then
    IMAGE_AMD=$(oci compute image list --compartment-id "${TENANCY_OCID}" --operating-system "Canonical Ubuntu" --operating-system-version "24.04" --shape "VM.Standard.E2.1.Micro" --sort-by TIMECREATED --sort-order DESC --query 'data[0].id' --raw-output)
    ADS=$(oci iam availability-domain list --compartment-id "${TENANCY_OCID}" --query 'data[*].name' | python3 -c "import json,sys; print(' '.join(json.load(sys.stdin)))")
    for AD in ${ADS}; do
        echo "[4/5] Trying Always Free AMD E2.1.Micro in ${AD}..."
        INSTANCE_ID=$(oci compute instance launch \
            --compartment-id "${TENANCY_OCID}" \
            --availability-domain "${AD}" \
            --shape "VM.Standard.E2.1.Micro" \
            --image-id "${IMAGE_AMD}" \
            --subnet-id "${SUBNET_ID}" \
            --assign-public-ip true \
            --display-name "ff7fs-match-server" \
            --ssh-authorized-keys-file "${SSH_KEY}.pub" \
            --query 'data.id' --raw-output 2>/dev/null || true)
        if [ -n "${INSTANCE_ID}" ] && [ "${INSTANCE_ID}" != "null" ]; then
            echo "[ok] Launched AMD E2.1.Micro in ${AD}!"
            break
        fi
    done
fi

if [ -z "${INSTANCE_ID}" ] || [ "${INSTANCE_ID}" = "null" ]; then
    echo "[error] No Always Free capacity available right now in uk-london-1. Try again in a few minutes."
    exit 1
fi

echo "[4/5] Waiting for VM public IPv4..."
PUBLIC_IP=""
for i in $(seq 1 30); do
    PUBLIC_IP=$(oci compute instance list-vnics --instance-id "${INSTANCE_ID}" --query 'data[0]."public-ip"' --raw-output 2>/dev/null || true)
    if [ -n "${PUBLIC_IP}" ] && [ "${PUBLIC_IP}" != "null" ]; then
        break
    fi
    sleep 5
done
echo "[ok] VM Public IPv4: ${PUBLIC_IP}"

echo "[5/5] Waiting for SSH on ${PUBLIC_IP} and deploying FF7FS server..."
for i in $(seq 1 36); do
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
