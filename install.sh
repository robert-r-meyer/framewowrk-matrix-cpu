#!/bin/bash
# Framework LED Matrix CPU Monitor - Installation Script

set -e

# Configuration
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVICE_NAME="cpu-monitor"
SERVICE_USER="${USER}"
GITHUB_LED_MATRIX="https://raw.githubusercontent.com/Encampeded/led_matrix.py/main/led_matrix.py"

echo "================================================"
echo "Framework LED Matrix CPU Monitor - Installer"
echo "================================================"
echo ""

# Step 0: Check for uv installation
echo "Step 0: Checking for uv installation..."
if ! command -v uv &> /dev/null; then
    echo "✗ uv is not installed"
    echo ""
    echo "Please install uv from: https://docs.astral.sh/uv/getting-started/"
    echo ""
    echo "Quick install on most systems:"
    echo "  curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi
echo "✓ uv found: $(uv --version)"
echo ""

# Step 1: Sync dependencies with uv
echo "Step 1: Syncing Python dependencies with uv..."
cd "${PROJECT_DIR}"
uv sync
echo "✓ Dependencies synced"
echo ""

# Step 2: Download led_matrix.py
echo "Step 2: Downloading led_matrix.py library..."
if command -v wget &> /dev/null; then
    wget -O "${PROJECT_DIR}/led_matrix.py" "${GITHUB_LED_MATRIX}" 2>/dev/null
elif command -v curl &> /dev/null; then
    curl -L -o "${PROJECT_DIR}/led_matrix.py" "${GITHUB_LED_MATRIX}" 2>/dev/null
else
    echo "✗ Neither wget nor curl found. Please download led_matrix.py manually from:"
    echo "  ${GITHUB_LED_MATRIX}"
    exit 1
fi
echo "✓ led_matrix.py downloaded"
echo ""

# Step 3: Create systemd service
echo "Step 3: Setting up systemd service..."
SERVICE_FILE="${HOME}/.config/systemd/user/${SERVICE_NAME}.service"
SERVICE_DIR="$(dirname "${SERVICE_FILE}")"

mkdir -p "${SERVICE_DIR}"
cp "${PROJECT_DIR}/${SERVICE_NAME}.service" "${SERVICE_FILE}"

# Update the service file with actual paths
sed -i "s|WorkingDirectory=.*|WorkingDirectory=${PROJECT_DIR}|g" "${SERVICE_FILE}"
sed -i "s|ExecStart=.*|ExecStart=uv run --directory ${PROJECT_DIR} cpu_monitor.py|g" "${SERVICE_FILE}"

echo "✓ Systemd service file created at ${SERVICE_FILE}"
echo ""

# Step 4: Reload systemd and enable service
echo "Step 4: Enabling systemd service..."
systemctl --user daemon-reload
systemctl --user enable "${SERVICE_NAME}.service"
echo "✓ Service enabled"
echo ""

# Step 5: Check for USB permissions
echo "Step 5: Checking USB permissions..."
if [ -e /etc/udev/rules.d/99-framework-led.rules ]; then
    echo "✓ USB permissions already configured"
else
    echo "⚠ USB permissions may need to be configured for non-root access"
    echo "  If you get permission errors, run:"
    echo "  sudo mkdir -p /etc/udev/rules.d"
    echo "  sudo tee /etc/udev/rules.d/99-framework-led.rules > /dev/null <<'EOF'"
    echo "SUBSYSTEM==\"usb\", ATTRS{idVendor}==\"32ac\", MODE=\"0666\""
    echo "SUBSYSTEM==\"usb_device\", ATTRS{idVendor}==\"32ac\", MODE=\"0666\""
    echo "EOF"
    echo "  sudo udevadm control --reload-rules"
fi
echo ""

# Step 6: Start the service
echo "Step 6: Starting service..."
if systemctl --user start "${SERVICE_NAME}.service"; then
    echo "✓ Service started successfully"
    echo ""
    echo "✓ Installation complete!"
    echo ""
    echo "Service Status:"
    systemctl --user status "${SERVICE_NAME}.service"
    echo ""
    echo "View logs with: journalctl --user -u ${SERVICE_NAME} -f"
else
    echo "✗ Failed to start service"
    echo "Check logs with: journalctl --user -u ${SERVICE_NAME} -n 50"
    exit 1
fi
