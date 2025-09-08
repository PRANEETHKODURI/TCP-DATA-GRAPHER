{\rtf1\ansi\ansicpg1252\cocoartf2822
\cocoatextscaling0\cocoaplatform0{\fonttbl\f0\fswiss\fcharset0 Helvetica;}
{\colortbl;\red255\green255\blue255;}
{\*\expandedcolortbl;;}
\paperw11900\paperh16840\margl1440\margr1440\vieww11520\viewh8400\viewkind0
\pard\tx720\tx1440\tx2160\tx2880\tx3600\tx4320\tx5040\tx5760\tx6480\tx7200\tx7920\tx8640\pardirnatural\partightenfactor0

\f0\fs24 \cf0 import socket\
import threading\
import tkinter as tk\
from tkinter import ttk\
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg\
import matplotlib.pyplot as plt\
import time\
import sys\
import collections\
\
# === Configuration ===\
HOST = '192.168.1.10'\
PORT = 7\
FRAME_SIZE = 128     # window size (x-axis always 1..128)\
MAX_HISTORY = 10000  # keep 10k samples in history\
\
# === Shared State ===\
buffer = collections.deque(maxlen=MAX_HISTORY)  # store longer history\
lock = threading.Lock()\
stop_flag = False\
paused = False\
user_scrolling = False\
scroll_pos = 0\
\
info_label = None\
\
# === TCP Receiver Thread ===\
def tcp_receiver():\
    global stop_flag\
    try:\
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:\
            s.connect((HOST, PORT))\
            print("\uc0\u9989  Connected to board.")\
\
            data_size = 16  # 128 bits = 16 bytes\
\
            while not stop_flag:\
                if not paused:\
                    data = b''\
                    while len(data) < data_size:\
                        chunk = s.recv(data_size - len(data))\
                        if not chunk:\
                            raise ConnectionError("Connection lost.")\
                        data += chunk\
\
                    if len(data) == data_size:\
                        value = int.from_bytes(data, 'big')\
                        with lock:\
                            buffer.append(value)  # circular overwrite\
                else:\
                    time.sleep(0.05)\
    except Exception as e:\
        print(f"\uc0\u10060  TCP Error: \{e\}")\
        stop_flag = True\
\
# === Plot Update ===\
def update_plot():\
    global scroll_pos, user_scrolling\
    with lock:\
        y = list(buffer)\
\
    ax.clear()\
    if len(y) > 0:\
        if not user_scrolling or scroll_pos == 0:\
            # auto-stick to latest\
            window_data = y[-FRAME_SIZE:]\
            scroll_pos = 0\
        else:\
            start = max(0, len(y) - FRAME_SIZE - scroll_pos)\
            end = start + FRAME_SIZE\
            window_data = y[start:end]\
\
        x = list(range(1, len(window_data)+1))\
        ax.plot(x, window_data, color='blue', linewidth=1)\
        ax.set_xlim(1, FRAME_SIZE)\
        ax.set_ylim(min(window_data) * 1.1, max(window_data) * 1.1)\
    else:\
        ax.text(0.5, 0.5, "\uc0\u55357 \u56545  Waiting for data...", ha='center', va='center',\
                transform=ax.transAxes, fontsize=12)\
\
    ax.set_title("Oscilloscope View (128 samples, scrollable history)")\
    ax.set_xlabel("Sample Index (1\'96\{\})".format(FRAME_SIZE))\
    ax.set_ylabel("Value")\
    ax.grid(True)\
    canvas.draw()\
\
    # Update scrollbar to reflect position\
    if len(y) > FRAME_SIZE:\
        fraction = 1 - scroll_pos / (len(y) - FRAME_SIZE)\
    else:\
        fraction = 1.0\
    scrollbar.set(fraction-0.01, fraction)  # small thumb width\
    root.after(30, update_plot)\
\
# === Mouse Hover ===\
def on_mouse_move(event):\
    if info_label is None or not event.inaxes:\
        return\
    x_data, y_data = event.xdata, event.ydata\
    if x_data is not None and y_data is not None:\
        idx = int(x_data) - 1\
        with lock:\
            if 0 <= idx < len(buffer):\
                val_at_x = list(buffer)[idx]\
                info_label.config(text=f"Sample: \{idx+1\}, Value: \{val_at_x\}")\
\
# === Pause/Resume Toggle ===\
def toggle_stream():\
    global paused\
    paused = not paused\
    toggle_btn.config(text="\uc0\u9654 \u65039  Resume" if paused else "\u9208 \u65039  Pause",\
                      bg="green" if paused else "red")\
\
# === Clear Button ===\
def clear_data():\
    with lock:\
        buffer.clear()\
    print("\uc0\u55358 \u56825  Cleared data.")\
\
# === Scrollbar Callback ===\
def on_scroll(*args):\
    global scroll_pos, user_scrolling\
    if args[0] == 'moveto':\
        fraction = float(args[1])\
        scroll_pos = int((1 - fraction) * max(len(buffer) - FRAME_SIZE, 0))\
        user_scrolling = scroll_pos > 0\
    elif args[0] == 'scroll':\
        step = int(args[1])\
        scroll_pos = max(0, min(scroll_pos + step*FRAME_SIZE, len(buffer)-FRAME_SIZE))\
        user_scrolling = scroll_pos > 0\
\
# === GUI Setup ===\
root = tk.Tk()\
root.title("\uc0\u55357 \u56522  128-bit Graph Viewer (Circular 128 samples)")\
\
style = ttk.Style()\
style.theme_use('clam')\
\
main_frame = ttk.Frame(root, padding="10")\
main_frame.pack(fill=tk.BOTH, expand=True)\
\
fig, ax = plt.subplots(figsize=(10, 4))\
canvas = FigureCanvasTkAgg(fig, master=main_frame)\
canvas_widget = canvas.get_tk_widget()\
canvas_widget.pack(fill=tk.BOTH, expand=True, pady=(0, 10))\
\
control_frame = ttk.Frame(main_frame)\
control_frame.pack(fill=tk.X, pady=5)\
\
info_label = ttk.Label(control_frame, text="Sample: ---, Value: ---",\
                       font=('Helvetica', 10, 'bold'),\
                       background='#f0f0f0', relief=tk.SUNKEN, padding=5)\
info_label.pack(side=tk.LEFT, padx=(0, 10))\
\
toggle_btn = tk.Button(control_frame, text="\uc0\u9208 \u65039  Pause", command=toggle_stream,\
                       bg="red", fg="white")\
toggle_btn.pack(side=tk.LEFT, padx=5)\
\
clear_btn = tk.Button(control_frame, text="\uc0\u55358 \u56825  Clear", command=clear_data,\
                      bg="#444", fg="white")\
clear_btn.pack(side=tk.LEFT, padx=5)\
\
# === Scrollbar ===\
scrollbar = ttk.Scrollbar(main_frame, orient=tk.HORIZONTAL, command=on_scroll)\
scrollbar.pack(fill=tk.X, pady=5)\
\
canvas.mpl_connect('motion_notify_event', on_mouse_move)\
\
def on_closing():\
    global stop_flag\
    stop_flag = True\
    root.destroy()\
    sys.exit(0)\
\
root.protocol("WM_DELETE_WINDOW", on_closing)\
\
# === Start Everything ===\
threading.Thread(target=tcp_receiver, daemon=True).start()\
update_plot()\
root.mainloop()}