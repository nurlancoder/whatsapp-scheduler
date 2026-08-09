"""
storage.py
----------
Zamanlanmış mesajların diskdə (JSON faylında) saxlanması.
Orijinal layihədə heç bir yaddaş (persistence) yox idi - proqram bağlananda
bütün planlaşdırılmış mesajlar itirdi. Bu modul bunu həll edir.
"""

import json
import os
import threading
from typing import List, Optional

from .models import ScheduledMessage

_LOCK = threading.Lock()


class JobStorage:
    def __init__(self, filepath: str):
        self.filepath = filepath
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        if not os.path.exists(filepath):
            self._write([])

    # ---------- low level ----------
    def _read(self) -> List[dict]:
        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []

    def _write(self, data: List[dict]) -> None:
        tmp_path = self.filepath + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, self.filepath)

    # ---------- public API ----------
    def add(self, job: ScheduledMessage) -> None:
        with _LOCK:
            data = self._read()
            data.append(job.to_dict())
            self._write(data)

    def get_all(self) -> List[ScheduledMessage]:
        with _LOCK:
            return [ScheduledMessage.from_dict(d) for d in self._read()]

    def get(self, job_id: str) -> Optional[ScheduledMessage]:
        for job in self.get_all():
            if job.id == job_id:
                return job
        return None

    def update(self, job: ScheduledMessage) -> None:
        with _LOCK:
            data = self._read()
            for i, d in enumerate(data):
                if d.get("id") == job.id:
                    data[i] = job.to_dict()
                    break
            self._write(data)

    def delete(self, job_id: str) -> None:
        with _LOCK:
            data = self._read()
            data = [d for d in data if d.get("id") != job_id]
            self._write(data)

    def pending_due(self) -> List[ScheduledMessage]:
        """status == pending olan bütün işləri qaytarır (vaxt yoxlaması scheduler-də edilir)."""
        return [j for j in self.get_all() if j.status == "pending"]
