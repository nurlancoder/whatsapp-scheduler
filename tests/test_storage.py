import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from scheduler_app.storage import JobStorage
from scheduler_app.models import ScheduledMessage


class TestJobStorage(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.filepath = os.path.join(self.tmpdir.name, "jobs.json")
        self.storage = JobStorage(self.filepath)

    def tearDown(self):
        self.tmpdir.cleanup()

    def _make_job(self, **overrides):
        defaults = dict(
            phone="+994501234567",
            message="Salam",
            send_datetime="2030-01-01 10:00",
        )
        defaults.update(overrides)
        return ScheduledMessage(**defaults)

    def test_add_and_get_all(self):
        job = self._make_job()
        self.storage.add(job)
        jobs = self.storage.get_all()
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0].id, job.id)

    def test_persists_across_instances(self):
        job = self._make_job()
        self.storage.add(job)
        reopened = JobStorage(self.filepath)
        jobs = reopened.get_all()
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0].phone, "+994501234567")

    def test_update_status(self):
        job = self._make_job()
        self.storage.add(job)
        job.status = "sent"
        self.storage.update(job)
        fetched = self.storage.get(job.id)
        self.assertEqual(fetched.status, "sent")

    def test_delete(self):
        job = self._make_job()
        self.storage.add(job)
        self.storage.delete(job.id)
        self.assertIsNone(self.storage.get(job.id))

    def test_pending_due_filters_by_status(self):
        job1 = self._make_job()
        job2 = self._make_job(status="sent")
        self.storage.add(job1)
        self.storage.add(job2)
        pending = self.storage.pending_due()
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0].id, job1.id)


if __name__ == "__main__":
    unittest.main()
