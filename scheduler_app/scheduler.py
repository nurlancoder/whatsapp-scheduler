"""
scheduler.py
------------
Arxa planda işləyən "bir dəfəlik" (one-shot) tapşırıq planlayıcısı.

ORİJİNAL LAYİHƏDƏKİ ƏSAS BAQ:
Köhnə kod `schedule.every().day.at(HH:MM).do(...)` istifadə edirdi. Bu, "schedule"
kitabxanasının HƏR GÜN həmin saatda işi təkrar-təkrar icra edəcəyi mənasına gəlir -
tarix (il-ay-gün) ümumiyyətlə nəzərə alınmırdı! Nəticədə:
  1) Mesaj seçilmiş tarixdən asılı olmayaraq hər gün göndərilə bilərdi.
  2) Proqram bağlanıb yenidən açılanda planlaşdırılmış mesaj tamamilə itirdi.
  3) Eyni tapşırığın iki dəfə işə düşməsinin qarşısı alınmırdı.

Bu modul əvəzinə hər tapşırığın dəqiq tarix+saat damğasını (timestamp) yadda
saxlayır, hər bir neçə saniyədən bir yoxlayır və vaxtı çatan (və yalnız bir
dəfə) "pending" tapşırıqları icra edib statuslarını "sent"/"failed" olaraq
yeniləyir.
"""

import logging
import threading
import time
from datetime import datetime
from typing import Callable, Optional

from .models import ScheduledMessage
from .storage import JobStorage
from . import sender

logger = logging.getLogger("whatsapp_scheduler")


class SchedulerThread(threading.Thread):
    def __init__(
        self,
        storage: JobStorage,
        poll_interval: int = 15,
        on_change: Optional[Callable[[], None]] = None,
    ):
        super().__init__(daemon=True)
        self.storage = storage
        self.poll_interval = poll_interval
        self.on_change = on_change
        self._stop_event = threading.Event()
        self._in_flight = set()  # eyni işin iki dəfə göndərilməsinin qarşısını alır

    def stop(self):
        self._stop_event.set()

    def run(self):
        logger.info("Planlayıcı (scheduler) işə düşdü. Yoxlama intervalı: %ss", self.poll_interval)
        while not self._stop_event.is_set():
            try:
                self._check_and_send()
            except Exception:
                logger.exception("Planlayıcı dövründə gözlənilməz xəta.")
            self._stop_event.wait(self.poll_interval)

    def _check_and_send(self):
        now = datetime.now()
        for job in self.storage.pending_due():
            if job.id in self._in_flight:
                continue
            try:
                target = job.target_dt()
            except ValueError:
                job.status = "failed"
                job.error_message = "Tarix/saat formatı oxuna bilmədi."
                self.storage.update(job)
                continue

            if target <= now:
                self._in_flight.add(job.id)
                self._send_job(job)
                self._in_flight.discard(job.id)

    def _send_job(self, job: ScheduledMessage):
        logger.info("Tapşırıq icra olunur: %s -> %s", job.id, job.phone)
        try:
            sender.send_now(job.phone, job.message, is_group=job.is_group)
            job.status = "sent"
            job.error_message = ""
        except sender.SendError as exc:
            job.status = "failed"
            job.error_message = str(exc)
        finally:
            self.storage.update(job)
            if self.on_change:
                try:
                    self.on_change()
                except Exception:
                    logger.exception("on_change callback xətası")
