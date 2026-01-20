#!/usr/bin/env python3
"""
Framework LED Matrix CPU Monitor
Displays real-time CPU usage as a scrolling bar graph on the LED matrix expansion card.
"""

import argparse
import logging
import os
import signal
import sys
import time
from collections import deque
from pathlib import Path

# Add current directory and script directory to path to find led_matrix.py
script_dir = os.path.dirname(os.path.abspath(__file__)) if __file__ else os.getcwd()
cwd = os.getcwd()
sys.path.insert(0, script_dir)
sys.path.insert(0, cwd)

import psutil

try:
    from led_matrix import Matrix
except ImportError:
    print("Error: led_matrix module not found. Please run install.sh or install manually.")
    sys.exit(1)


class CPUMonitor:
    """Monitor CPU usage and display on LED matrix."""

    # LED matrix dimensions
    MATRIX_ROWS = 9
    MATRIX_COLS = 34

    def __init__(self, brightness=128, update_interval=0.5):
        """Initialize CPU monitor.

        Args:
            brightness: LED brightness (0-255)
            update_interval: Time between CPU samples in seconds
        """
        self.brightness = brightness
        self.update_interval = update_interval
        self.running = True
        self.matrix = None
        self.cpu_history = deque(maxlen=self.MATRIX_COLS)

        # Setup logging to systemd journal
        self._setup_logging()

        # Setup signal handlers
        signal.signal(signal.SIGTERM, self._signal_handler)
        signal.signal(signal.SIGINT, self._signal_handler)

    def _setup_logging(self):
        """Configure logging to systemd journal."""
        logging.basicConfig(
            level=logging.INFO,
            format='%(message)s'
        )
        self.logger = logging.getLogger(__name__)

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully."""
        self.logger.info(f"Received signal {signum}, shutting down...")
        self.running = False

    def connect_matrix(self):
        """Connect to LED matrix device."""
        try:
            self.matrix = Matrix(default_brightness=self.brightness)
            self.logger.info("Successfully connected to LED matrix")
            return True
        except Exception as e:
            self.logger.error(f"Failed to connect to LED matrix: {e}")
            return False

    def disconnect_matrix(self):
        """Disconnect from LED matrix and clear display."""
        if self.matrix:
            try:
                self.matrix.reset()
                self.matrix.qsend()
                self.logger.info("LED matrix cleared")
            except Exception as e:
                self.logger.warning(f"Error clearing LED matrix: {e}")

    def cpu_percent_to_height(self, cpu_percent):
        """Convert CPU percentage to bar height.

        Args:
            cpu_percent: CPU usage percentage (0-100)

        Returns:
            Height in pixels (0-8)
        """
        height = int(cpu_percent / 100 * (self.MATRIX_ROWS - 1))
        return min(height, self.MATRIX_ROWS - 1)

    def read_cpu_usage(self):
        """Read current CPU usage percentage."""
        return psutil.cpu_percent(interval=self.update_interval)

    def render_frame(self):
        """Render current CPU history to LED matrix frame."""
        if not self.matrix or not self.cpu_history:
            return

        try:
            # Clear the matrix for the new frame
            self.matrix.reset(brightness=0)

            # Render each time sample as a column
            # y is column (0-33), x is row (0-8)
            for col_idx, cpu_value in enumerate(self.cpu_history):
                height = self.cpu_percent_to_height(cpu_value)

                # Draw vertical bar: light up rows from bottom (x=8) to top (x=8-height)
                # Row 8 is at the bottom, row 0 is at the top
                for row_idx in range(height + 1):
                    x = self.MATRIX_ROWS - 1 - row_idx  # Bottom to top: 8, 7, 6, ...
                    y = col_idx
                    self.matrix.set_matrix(x, y, self.brightness)

            # Send to display using qsend for fast updates
            self.matrix.qsend()

        except Exception as e:
            self.logger.error(f"Error rendering frame: {e}")

    def run(self):
        """Main monitoring loop."""
        if not self.connect_matrix():
            return

        self.logger.info(f"Starting CPU monitor (brightness={self.brightness}, "
                        f"update_interval={self.update_interval}s)")

        try:
            while self.running:
                # Read CPU usage
                cpu_usage = self.read_cpu_usage()
                self.cpu_history.append(cpu_usage)

                # Render to display
                self.render_frame()

                # Brief sleep to maintain update rate
                # (most of the time is spent in cpu_percent interval)
                time.sleep(0.01)

        except KeyboardInterrupt:
            self.logger.info("Keyboard interrupt received")
        except Exception as e:
            self.logger.error(f"Unexpected error: {e}", exc_info=True)
        finally:
            self.disconnect_matrix()
            self.logger.info("CPU monitor stopped")


def main():
    """Parse arguments and start monitor."""
    parser = argparse.ArgumentParser(
        description="Display real-time CPU usage on Framework LED Matrix"
    )
    parser.add_argument(
        "--brightness",
        type=int,
        default=128,
        help="LED brightness (0-255, default: 128)"
    )
    parser.add_argument(
        "--update-interval",
        type=float,
        default=0.5,
        help="CPU sample interval in seconds (default: 0.5)"
    )

    args = parser.parse_args()

    # Validate brightness
    if not 0 <= args.brightness <= 255:
        print("Error: brightness must be between 0 and 255")
        sys.exit(1)

    # Validate update interval
    if args.update_interval < 0.1:
        print("Error: update-interval must be at least 0.1 seconds")
        sys.exit(1)

    # Run monitor
    monitor = CPUMonitor(brightness=args.brightness, update_interval=args.update_interval)
    monitor.run()


if __name__ == "__main__":
    main()
