import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from scheduler_app.storage import JobStorage
from scheduler_app.models import ScheduledMessage
from scheduler_app.scheduler import SchedulerThread
from scheduler_app import sender


class TestSchedulerLogic(unittest.TestCase):
    """
    Bu testlər əsas baqın (hər gün təkrarlanma) həll olunduğunu və bir
    tapşırığın YALNIZ vaxtı çatanda və YALNIZ bir dəfə göndərildiyini yoxlayır.
    Real pywhatkit/brauzer çağırışı `sender.send_now` mock edilərək önlənir.
    """

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.filepath = os.path.join(self.tmpdir.name, "jobs.json")
        self.storage = JobStorage(self.filepath)
        self.scheduler = SchedulerThread(self.storage, poll_interval=1)

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_future_job_not_sent_yet(self):
        future = (datetime.now() + timedelta(hours=1)).strftime("%Y-%m-%d %H:%M")
        job = ScheduledMessage(phone="+994501234567", message="salam", send_datetime=future)
        self.storage.add(job)

        with patch.object(sender, "send_now") as mock_send:
            self.scheduler._check_and_send()
            mock_send.assert_not_called()

        self.assertEqual(self.storage.get(job.id).status, "pending")

    def test_due_job_is_sent_exactly_once(self):
        past = (datetime.now() - timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M")
        job = ScheduledMessage(phone="+994501234567", message="salam", send_datetime=past)
        self.storage.add(job)

        with patch.object(sender, "send_now") as mock_send:
            self.scheduler._check_and_send()
            self.scheduler._check_and_send()  # ikinci yoxlama təkrar göndərməməlidir
            self.assertEqual(mock_send.call_count, 1)

        self.assertEqual(self.storage.get(job.id).status, "sent")

    def test_send_failure_marks_job_as_failed(self):
        past = (datetime.now() - timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M")
        job = ScheduledMessage(phone="+994501234567", message="salam", send_datetime=past)
        self.storage.add(job)

        with patch.object(sender, "send_now", side_effect=sender.SendError("brauzer açılmadı")):
            self.scheduler._check_and_send()

        updated = self.storage.get(job.id)
        self.assertEqual(updated.status, "failed")
        self.assertIn("brauzer", updated.error_message)

    def test_cancelled_job_is_never_sent(self):
        past = (datetime.now() - timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M")
        job = ScheduledMessage(phone="+994501234567", message="salam", send_datetime=past, status="cancelled")
        self.storage.add(job)

        with patch.object(sender, "send_now") as mock_send:
            self.scheduler._check_and_send()
            mock_send.assert_not_called()


if __name__ == "__main__":
    unittest.main()
