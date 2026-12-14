import os
import sys
import threading
import time
import webbrowser

import uvicorn

UAS_DIR = os.path.dirname(os.path.abspath(__file__))
if UAS_DIR not in sys.path:
    sys.path.insert(0, UAS_DIR)

HOST = "127.0.0.1"
PORT = 8765
URL = f"http://{HOST}:{PORT}"


def open_browser_when_ready():
    time.sleep(1.0)
    webbrowser.open(URL)


def main():
    no_browser = "--no-browser" in sys.argv
    print(f"FloodLab PCD berjalan di {URL}")
    print("Tekan Ctrl+C untuk menghentikan server.")
    if not no_browser:
        threading.Thread(target=open_browser_when_ready, daemon=True).start()
    uvicorn.run("app.server:app", host=HOST, port=PORT, log_level="warning")


if __name__ == "__main__":
    main()
