# Framework LED Matrix CPU Monitor

Display real-time CPU usage as a scrolling bar graph on the Framework Laptop 16 LED Matrix expansion card.

## Overview

This application monitors your system's CPU usage and displays it as a dynamic, scrolling bar graph on the Framework LED Matrix. Each column represents CPU usage at a point in time, with bar height indicating load percentage. The display updates every 0.5-1 second for real-time visualization.

## Features

- **Real-time CPU monitoring**: Displays live CPU usage with 0.5-1 second update frequency
- **Scrolling visualization**: 34-sample circular buffer creates smooth left-scrolling animation
- **Configurable brightness**: Adjust LED brightness from 0-255
- **Auto-recovery**: Systemd service automatically restarts on failure
- **Clean shutdown**: LED matrix is cleared on exit
- **Journal logging**: All events logged to systemd journal for debugging

## Hardware Requirements

- Framework Laptop 16
- LED Matrix expansion card (9×34 pixel matrix)
- USB connection (typically available on Framework devices)

## Installation

### Prerequisites

- Python 3.7+
- [uv](https://docs.astral.sh/uv/getting-started/) Python package manager
- systemd with user services enabled
- USB access to LED Matrix device

### Quick Install

```bash
cd ~/dev/framework
chmod +x install.sh
./install.sh
```

The installer will:
1. Check for uv installation
2. Sync dependencies with uv
3. Download the led_matrix.py library from GitHub
4. Set up the systemd service
5. Start the monitor service

### Manual Installation

If you prefer to install manually:

```bash
# Sync dependencies with uv (creates managed environment)
uv sync

# Download led_matrix.py
wget https://raw.githubusercontent.com/Encampeded/led_matrix.py/main/led_matrix.py

# Copy service file
mkdir -p ~/.config/systemd/user
cp cpu-monitor.service ~/.config/systemd/user/

# Update paths in service file
sed -i "s|WorkingDirectory=.*|WorkingDirectory=$(pwd)|g" ~/.config/systemd/user/cpu-monitor.service

# Enable and start
systemctl --user daemon-reload
systemctl --user enable cpu-monitor.service
systemctl --user start cpu-monitor.service
```

### Installing uv

If you don't have uv installed, install it with:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

See [uv documentation](https://docs.astral.sh/uv/getting-started/) for other installation methods.

## Usage

### Manual Testing

Run the monitor directly from the command line:

```bash
# Run with default settings (brightness=128, update interval=0.5s)
uv run cpu_monitor.py

# Run with custom brightness (0-255)
uv run cpu_monitor.py --brightness 200

# Run with custom update interval (seconds)
uv run cpu_monitor.py --update-interval 1.0

# Combine options
uv run cpu_monitor.py --brightness 150 --update-interval 0.75
```

Press `Ctrl+C` to stop and clear the display.

### Service Management

```bash
# Check service status
systemctl --user status cpu-monitor.service

# View live logs
journalctl --user -u cpu-monitor -f

# View recent logs (last 50 lines)
journalctl --user -u cpu-monitor -n 50

# Stop the service
systemctl --user stop cpu-monitor.service

# Start the service
systemctl --user start cpu-monitor.service

# Restart the service
systemctl --user restart cpu-monitor.service
```

### Enable at Boot

The service is automatically enabled by the installer. To manually enable:

```bash
systemctl --user enable cpu-monitor.service
```

## Configuration

### Brightness

Adjust LED brightness by modifying the `--brightness` argument. Values range from 0 (off) to 255 (maximum brightness).

```bash
uv run cpu_monitor.py --brightness 100  # Dim
uv run cpu_monitor.py --brightness 200  # Bright
```

### Update Interval

Control how frequently CPU samples are taken:

```bash
uv run cpu_monitor.py --update-interval 0.5  # 0.5 second intervals (faster)
uv run cpu_monitor.py --update-interval 2.0  # 2 second intervals (slower)
```

Shorter intervals provide more responsive updates but may use more CPU. Longer intervals reduce CPU overhead.

## Display Layout

```
Row 0 (top):    ████ = 100% CPU
Row 1:          ███  = 87.5% CPU
Row 2:          ██   = 75% CPU
Row 3:          █    = 62.5% CPU
Row 4:          █    = 50% CPU
Row 5:          █    = 37.5% CPU
Row 6:          █    = 25% CPU
Row 7:          █    = 12.5% CPU
Row 8 (bottom): (0% CPU)

Columns 0-33: Time series (right = newest, left = oldest)
```

Each LED is fully lit (brightness 255) when active, or off (0) otherwise.

## Troubleshooting

### Service won't start

Check the logs for errors:

```bash
journalctl --user -u cpu-monitor -n 50
```

Common issues:

- **"Failed to connect to LED matrix"**: USB device not found or permissions issue
- **"led_matrix module not found"**: led_matrix.py not downloaded correctly
- **"Permission denied"**: USB permissions not configured (see below)

### USB Permission Issues

If you get permission denied errors, configure udev rules:

```bash
sudo mkdir -p /etc/udev/rules.d
sudo tee /etc/udev/rules.d/99-framework-led.rules > /dev/null <<'EOF'
SUBSYSTEM=="usb", ATTRS{idVendor}=="32ac", MODE="0666"
SUBSYSTEM=="usb_device", ATTRS{idVendor}=="32ac", MODE="0666"
EOF
sudo udevadm control --reload-rules
sudo udevadm trigger
```

Then reconnect the USB device or reboot.

### High CPU Usage

The monitor uses minimal CPU (~1-2%). If you observe high CPU usage:

1. Check if another application is using the LED matrix
2. Try increasing the update interval: `--update-interval 1.0`
3. Check system load with `top` or `htop`

### Display not updating

1. Verify the service is running: `systemctl --user status cpu-monitor.service`
2. Check logs: `journalctl --user -u cpu-monitor -f`
3. Test manual run: `uv run cpu_monitor.py`
4. Verify LED matrix is connected and powered

### Matrix shows random pixels

This typically indicates:

- USB connection issue (try reconnecting)
- Serial communication error (check logs)
- Corrupted data transfer (service will auto-restart)

## Performance Specifications

- **Update latency**: ~50ms with `qsend()`
- **CPU overhead**: <2% on typical systems
- **Memory usage**: ~60MB (uv-managed environment + dependencies)
- **Brightness range**: 0-255 (configurable)
- **Matrix dimensions**: 9 rows × 34 columns

## Architecture

### Project Structure

```
~/dev/framework/
├── cpu_monitor.py           # Main application
├── led_matrix.py            # Third-party library (downloaded)
├── pyproject.toml           # Project metadata and dependencies (uv)
├── uv.lock                  # Locked dependency versions
├── install.sh              # Installation script
├── cpu-monitor.service     # Systemd service file
└── README.md               # This file
```

### Data Flow

1. **CPU Sampling**: `psutil.cpu_percent()` reads system CPU usage
2. **History Buffer**: Latest 34 readings stored in circular buffer
3. **Rendering**: CPU % converted to pixel height (0-8 rows)
4. **Display**: Frame sent to LED matrix via `qsend()` (~50ms)
5. **Loop**: Repeat every 0.5-1 second

## External Resources

- [Framework LED Matrix Official](https://ledmatrix.frame.work/)
- [Framework GitHub: inputmodule-rs](https://github.com/FrameworkComputer/inputmodule-rs)
- [LED Matrix Python Library](https://github.com/Encampeded/led_matrix.py)
- [uv Python Package Manager](https://docs.astral.sh/uv/)
- [psutil Documentation](https://psutil.readthedocs.io/)
- [Python Serial Documentation](https://pyserial.readthedocs.io/)

## Development

### Running Tests

To stress test and verify the display:

```bash
# Terminal 1: Run the monitor
uv run cpu_monitor.py --brightness 150

# Terminal 2: Generate CPU load
stress --cpu 4 --timeout 60s
```

You should see the graph climb as CPU load increases.

### Code Structure

Key classes and functions in `cpu_monitor.py`:

- `CPUMonitor`: Main application class
  - `connect_matrix()`: Initialize LED matrix connection
  - `read_cpu_usage()`: Get current CPU percentage
  - `cpu_percent_to_height()`: Convert % to pixel height
  - `render_frame()`: Generate and send display frame
  - `run()`: Main monitoring loop

## License

This project uses the Framework LED Matrix library and psutil. See respective projects for licensing information.

## Support

For issues related to:

- **CPU Monitor Application**: Check logs with `journalctl --user -u cpu-monitor -f`
- **LED Matrix Hardware**: See Framework resources
- **Python Dependencies**: Check individual package documentation

For bug reports or feature requests, please refer to the Framework GitHub repositories.
