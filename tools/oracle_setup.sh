#!/usr/bin/env bash
set -euo pipefail

GH_USER="Kaz1mi3rz"
REPO_URL="https://github.com/KazI4000/ff7fs-android.git"
INSTALL_DIR="/opt/ff7fs-server"
SERVICE_NAME="ff7fs-server"

echo "=== FF7FS Public Matchmaking Server Setup (Oracle Cloud Ubuntu) ==="

# 1. Prompt for GitHub token/password for Kaz1mi3rz (optional if repo is public)
read -rsp "Enter GitHub Personal Access Token / password for ${GH_USER} (leave blank for public clone): " GH_PASS
echo ""

# 2. Install system packages
sudo apt-get update -y
sudo apt-get install -y git python3 python3-venv python3-pip curl iptables-persistent

# 3. Configure Git credentials for Kaz1mi3rz
if [ -n "${GH_PASS}" ]; then
    git config --global credential.helper store
    printf "https://%s:%s@github.com\n" "${GH_USER}" "${GH_PASS}" > "${HOME}/.git-credentials"
    chmod 600 "${HOME}/.git-credentials"
    echo "[ok] Saved GitHub credentials for ${GH_USER}"
fi

# 4. Clone or update repository
if [ ! -d "${INSTALL_DIR}/.git" ]; then
    sudo mkdir -p "${INSTALL_DIR}"
    sudo chown -R "${USER}:${USER}" "${INSTALL_DIR}"
    git clone --branch main "${REPO_URL}" "${INSTALL_DIR}"
else
    cd "${INSTALL_DIR}"
    git fetch origin main
    git reset --hard origin/main
fi

cd "${INSTALL_DIR}"

# 5. Create Python virtualenv & install dependencies if requirements exist
python3 -m venv "${INSTALL_DIR}/.venv"
"${INSTALL_DIR}/.venv/bin/pip" install --upgrade pip
if [ -f "${INSTALL_DIR}/requirements.txt" ]; then
    "${INSTALL_DIR}/.venv/bin/pip" install -r "${INSTALL_DIR}/requirements.txt"
fi

# 6. Detect Oracle VM public IPv4
PUBLIC_IP=$(curl -s --max-time 5 https://api.ipify.org || curl -s --max-time 5 https://ifconfig.me || echo "127.0.0.1")
echo "[ok] Detected Public IPv4: ${PUBLIC_IP}"

# 7. Open Oracle Ubuntu OS firewall (iptables + ufw if active) for TCP 18080 & UDP 7777
sudo iptables -I INPUT 1 -p tcp --dport 18080 -j ACCEPT
sudo iptables -I INPUT 1 -p udp --dport 7777 -j ACCEPT
sudo netfilter-persistent save || true
if command -v ufw >/dev/null 2>&1 && sudo ufw status | grep -q "Status: active"; then
    sudo ufw allow 18080/tcp
    sudo ufw allow 7777/udp
fi

# 8. Install & start systemd service (runs 24/7 and auto-restarts)
sudo tee "/etc/systemd/system/${SERVICE_NAME}.service" > /dev/null << UNIT
[Unit]
Description=FF7: The First Soldier Public Matchmaking & Relay Server
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=${USER}
WorkingDirectory=${INSTALL_DIR}/server
Environment=PYTHONUNBUFFERED=1
Environment=FF7FS_BIND_HOST=0.0.0.0
Environment=FF7FS_PORT=18080
Environment=FF7FS_PUBLIC_IP=${PUBLIC_IP}
ExecStart=${INSTALL_DIR}/.venv/bin/python -u ff7fs_server.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
UNIT

sudo systemctl daemon-reload
sudo systemctl enable "${SERVICE_NAME}"
sudo systemctl restart "${SERVICE_NAME}"

echo ""
echo "=========================================================="
echo " FF7FS Server is LIVE!"
echo " Public Server URL : http://${PUBLIC_IP}:18080"
echo " Service Status    : sudo systemctl status ${SERVICE_NAME}"
echo " Live Logs         : sudo journalctl -u ${SERVICE_NAME} -f"
echo ""
echo " IMPORTANT: In Oracle Cloud Console -> VCN -> Security List,"
echo " ensure Ingress Rules allow TCP 18080 and UDP 7777 from 0.0.0.0/0."
echo "=========================================================="
