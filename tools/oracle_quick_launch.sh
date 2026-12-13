#!/usr/bin/env bash
set -euo pipefail

export PATH="$HOME/.oci-venv/bin:$HOME/bin:$PATH"

if ! command -v oci >/dev/null 2>&1; then
    python3 -m venv "$HOME/.oci-venv"
    "$HOME/.oci-venv/bin/pip" install -q oci-cli
fi

mkdir -p "$HOME/.oci"
API_KEY="$HOME/.oci/oci_api_key.pem"
if [ ! -f "${API_KEY}" ]; then
    openssl genrsa -out "${API_KEY}" 2048 2>/dev/null
    chmod 600 "${API_KEY}"
    openssl rsa -pubout -in "${API_KEY}" -out "${API_KEY%.pem}_public.pem" 2>/dev/null
fi

if [ ! -f "$HOME/.oci/config" ]; then
    echo "=========================================================="
    echo " STEP 1: Copy this Public API Key:"
    echo "=========================================================="
    cat "${API_KEY%.pem}_public.pem"
    echo "=========================================================="
    echo " STEP 2: In Oracle Cloud Console (https://oracle.com):"
    echo "   1. Click your Profile icon (top-right) -> My profile"
    echo "   2. Under Resources (bottom-left) -> API keys -> Add API key"
    echo "   3. Select 'Paste a public key', paste the block above, click Add"
    echo "   4. Copy the 'Configuration file preview' shown by Oracle"
    echo "=========================================================="
    echo ""
    echo "Paste the Configuration file preview below, then press Ctrl+D:"
    cat > "$HOME/.oci/config"
    # Ensure key_file points to our local private key
    sed -i '/^key_file=/d' "$HOME/.oci/config"
    echo "key_file=${API_KEY}" >> "$HOME/.oci/config"
    chmod 600 "$HOME/.oci/config"
fi

bash tools/provision_oracle_vm.sh
