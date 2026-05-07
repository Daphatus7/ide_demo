import serial
import serial.tools.list_ports
import time
import tkinter as tk

BAUD_RATE = 9600

_USB_KEYWORDS = ('usbserial', 'usbmodem', 'SLAB_USBtoUART', 'CH340', 'Arduino', 'ttyUSB', 'ttyACM')

def _find_serial_port() -> str:
    ports = serial.tools.list_ports.comports()
    for p in ports:
        desc = f'{p.device} {p.description} {p.hwid}'.lower()
        if any(kw.lower() in desc for kw in _USB_KEYWORDS):
            return p.device
    if ports:
        return ports[0].device
    raise serial.SerialException('No serial ports found. Is the device plugged in?')

ser: serial.Serial | None = None

def read_level(port: serial.Serial) -> float:
    while port.in_waiting == 0:
        time.sleep(0.01)
    line = port.readline().decode('utf-8').strip()
    if ': ' in line:
        try:
            return float(line.split(': ')[1])
        except ValueError:
            pass
    return float('nan')

def main():
    global ser
    ser = serial.Serial(_find_serial_port(), BAUD_RATE, timeout=1)
    ser.reset_input_buffer()
    time.sleep(1)

    root = tk.Tk()
    root.title('Water Level Monitor')
    root.geometry('320x200')
    root.resizable(False, False)

    tk.Label(root, text='Current Level:', font=('Arial', 12)).place(x=20, y=50)
    val1 = tk.Label(root, text='0', font=('Arial', 12))
    val1.place(x=170, y=50)

    tk.Label(root, text='Rate (units/s):', font=('Arial', 12)).place(x=20, y=110)
    val2 = tk.Label(root, text='0', font=('Arial', 12))
    val2.place(x=170, y=110)

    current_level = read_level(ser)
    past_level = current_level
    past_time = time.time()
    val1.config(text=str(current_level))

    def update():
        nonlocal current_level, past_level, past_time

        if ser.in_waiting > 0:
            line = ser.readline().decode('utf-8').strip()
            if ': ' in line:
                try:
                    current_level = float(line.split(': ')[1])
                    val1.config(text=str(current_level))

                    elapsed = time.time() - past_time
                    if elapsed >= 60:
                        rate = (current_level - past_level) / elapsed
                        val2.config(text=f'{rate:.3f}')
                        past_level = current_level
                        past_time = time.time()
                except ValueError:
                    pass

        root.after(100, update)

    root.after(100, update)
    root.mainloop()

try:
    main()
except KeyboardInterrupt:
    print('program terminated by user')
finally:
    if isinstance(ser, serial.Serial) and ser.is_open:
        ser.close()