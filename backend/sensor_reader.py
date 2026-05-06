import serial
import time

SERIAL_PORT = '/dev/cu.usbserial-2110'  # macOS: use /dev/cu.usb... (not COM3 which is Windows)
BAUD_RATE = 9600

ser = None
try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    print(f"正在监听 {SERIAL_PORT}...")

    while True:
        if ser.in_waiting > 0:
            line = ser.readline().decode('utf-8').strip()
            print(f"接收到数据: {line}")

        time.sleep(0.1)

except KeyboardInterrupt:
    print("程序已停止")
finally:
    if ser and ser.is_open:
        ser.close()