#!/usr/bin/env python3
"""
main.py
-------
WhatsApp Mesaj Zamanlayıcı - proqramın giriş nöqtəsi.

İşə salmaq üçün:
    python main.py

Ətraflı təlimat üçün README.md faylına baxın.
"""

import logging
import os
import sys
import tkinter as tk

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
JOBS_FILE = os.path.join(DATA_DIR, "jobs.json")
LOG_FILE = os.path.join(DATA_DIR, "app.log")

sys.path.insert(0, BASE_DIR)

from scheduler_app.storage import JobStorage          # noqa: E402
from scheduler_app.scheduler import SchedulerThread    # noqa: E402
from scheduler_app.gui import App                      # noqa: E402


def setup_logging():
    os.makedirs(DATA_DIR, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )


def check_dependencies():
    """pywhatkit quraşdırılıbmı deyə yoxlayır və aydın xəta mesajı verir."""
    try:
        import pywhatkit  # noqa: F401
    except ImportError:
        print(
            "\nXƏTA: 'pywhatkit' kitabxanası tapılmadı.\n"
            "Zəhmət olmasa əvvəlcə asılılıqları quraşdırın:\n\n"
            "    pip install -r requirements.txt\n"
        )
        sys.exit(1)


def main():
    check_dependencies()
    setup_logging()
    logger = logging.getLogger("whatsapp_scheduler")
    logger.info("Proqram başladılır...")

    storage = JobStorage(JOBS_FILE)

    scheduler = SchedulerThread(storage, poll_interval=15)
    scheduler.start()

    root = tk.Tk()
    app = App(root, storage, scheduler)

    def on_close():
        logger.info("Proqram bağlanır...")
        scheduler.stop()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    root.mainloop()


if __name__ == "__main__":
    main()
