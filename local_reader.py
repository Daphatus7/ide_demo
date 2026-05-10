#!/usr/bin/env python3
"""
Local serial reader — reads from USB serial and pushes data to the Docker server.
Run this on the Mac where the sensor is plugged in.

Usage:
    python local_reader.py

Environment variables (optional):
    SERIAL_PORT  default: /dev/cu.usbserial-2110
    BAUD_RATE    default: 9600
    SERVER_URL   default: http://localhost:8080/update
"""

import json
import math
import os
import time
import urllib.request
from urllib.error import URLError

import serial

SERIAL_PORT = os.getenv('SERIAL_PORT', '//dev/cu.usbserial-2110')
BAUD_RATE = int(os.getenv('BAUD_RATE', '9600'))
SERVER_URL = os.getenv('SERVER_URL', 'http://localhost:8080/update')


def push(level: float) -> None:
    payload = json.dumps({'level': level}).encode()
    req = urllib.request.Request(
        SERVER_URL,
        data=payload,
        headers={'Content-Type': 'application/json'},
        method='POST',
    )
    try:
        with urllib.request.urlopen(req, timeout=3):
            pass
    except URLError as exc:
        print(f'Push failed: {exc}')


def main():
    print(f'Serial port: {SERIAL_PORT}')
    print(f'Server:      {SERVER_URL}')
    ser = None
    while True:
        try:
            ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
            ser.reset_input_buffer()
            time.sleep(1)
            print('Serial connected.')
            while True:
                line = ser.readline().decode('utf-8', errors='replace').strip()
                if ': ' not in line:
                    continue
                try:
                    value = float(line.split(': ', 1)[1])
                    if not math.isnan(value):
                        print(f'Level: {value:.3f}')
                        push(value)
                except ValueError:
                    pass
        except serial.SerialException as exc:
            print(f'Serial error: {exc} — retrying in 5 s')
            if ser and ser.is_open:
                ser.close()
            time.sleep(5)


if __name__ == '__main__':
    main()