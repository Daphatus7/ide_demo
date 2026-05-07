"""
Maribyrnong Flood Watch — HTTP server
Serves the HTML frontend and exposes /data for live sensor readings.
"""

import json
import math
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import serial
import serial.tools.list_ports

BAUD_RATE = 9600

_USB_KEYWORDS = ('usbserial', 'usbmodem', 'SLAB_USBtoUART', 'CH340', 'Arduino', 'ttyUSB', 'ttyACM')

def _find_serial_port() -> str:
    ports = serial.tools.list_ports.comports()
    for p in ports:
        desc = f'{p.device} {p.description} {p.hwid}'.lower()
        if any(kw.lower() in desc for kw in _USB_KEYWORDS):
            print(f'Auto-detected serial port: {p.device}')
            return p.device
    if ports:
        print(f'No USB serial device matched; defaulting to first port: {ports[0].device}')
        return ports[0].device
    raise serial.SerialException('No serial ports found. Is the device plugged in?')
FRONTEND_PATH = os.path.join(os.path.dirname(__file__), '..', 'frontend', 'maribyrnong-flood-watch.html')
HOST = '0.0.0.0'
PORT = 8080

# Shared sensor state — written by reader thread, read by HTTP handler
_state: dict[str, float | str | None] = {'level': None, 'updated_at': None, 'error': None}
_state_lock = threading.Lock()


def _reader_thread(port_name: str) -> None:
    """Background thread: reads serial lines and updates _state."""
    ser = None
    while True:
        try:
            ser = serial.Serial(port_name, BAUD_RATE, timeout=2)
            ser.reset_input_buffer()
            time.sleep(1)
            with _state_lock:
                _state['error'] = None

            while True:
                line = ser.readline().decode('utf-8', errors='replace').strip()
                if ': ' in line:
                    try:
                        value = float(line.split(': ', 1)[1])
                        if not math.isnan(value):
                            with _state_lock:
                                _state['level'] = value
                                _state['updated_at'] = time.time()
                    except ValueError:
                        pass

        except serial.SerialException as exc:
            with _state_lock:
                _state['error'] = str(exc)
            if ser and ser.is_open:
                ser.close()
            time.sleep(5)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):  # silence per-request noise  # noqa: A002
        pass

    def do_GET(self):
        if self.path in ('/', '/index.html'):
            self._serve_file()
        elif self.path == '/data':
            self._serve_data()
        else:
            self.send_error(404)

    def _serve_file(self):
        try:
            with open(FRONTEND_PATH, 'rb') as f:
                body = f.read()
        except OSError:
            self.send_error(500, 'Frontend file not found')
            return

        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _serve_data(self):
        with _state_lock:
            snapshot = dict(_state)

        payload = {
            'level': snapshot['level'],
            'updated_at': snapshot['updated_at'],
            'error': snapshot['error'],
        }
        body = json.dumps(payload).encode()

        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(body)


def main():
    # Start serial reader in background
    t = threading.Thread(target=_reader_thread, args=(_find_serial_port(),), daemon=True)
    t.start()

    server = HTTPServer((HOST, PORT), Handler)
    print(f'Maribyrnong Flood Watch running at http://localhost:{PORT}')
    print(f'Sensor data at                   http://localhost:{PORT}/data')
    print('Press Ctrl-C to stop.')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nStopped.')


if __name__ == '__main__':
    main()