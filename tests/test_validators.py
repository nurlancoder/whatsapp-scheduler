import os
import sys
import unittest
from datetime import datetime, timedelta

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from scheduler_app import validators


class TestPhoneValidation(unittest.TestCase):
    def test_already_international(self):
        self.assertEqual(validators.normalize_phone("+994501234567"), "+994501234567")

    def test_local_number_gets_country_code(self):
        self.assertEqual(validators.normalize_phone("0501234567"), "+994501234567")

    def test_strips_spaces_and_dashes(self):
        self.assertEqual(validators.normalize_phone("+994 50-123-45-67"), "+994501234567")

    def test_empty_raises(self):
        with self.assertRaises(validators.ValidationError):
            validators.normalize_phone("")

    def test_invalid_raises(self):
        with self.assertRaises(validators.ValidationError):
            validators.normalize_phone("+1")


class TestDateTimeValidation(unittest.TestCase):
    def test_valid_date(self):
        self.assertEqual(validators.validate_date("2026-08-15"), "2026-08-15")

    def test_invalid_date_format(self):
        with self.assertRaises(validators.ValidationError):
            validators.validate_date("15-08-2026")

    def test_valid_time(self):
        self.assertEqual(validators.validate_time("14:30"), "14:30")

    def test_invalid_time_format(self):
        with self.assertRaises(validators.ValidationError):
            validators.validate_time("25:99")

    def test_future_ok(self):
        future = datetime.now() + timedelta(days=1)
        dt_str = future.strftime("%Y-%m-%d %H:%M")
        result = validators.validate_future(dt_str)
        self.assertIsInstance(result, datetime)

    def test_past_raises(self):
        past = datetime.now() - timedelta(days=1)
        dt_str = past.strftime("%Y-%m-%d %H:%M")
        with self.assertRaises(validators.ValidationError):
            validators.validate_future(dt_str)


class TestMessageValidation(unittest.TestCase):
    def test_empty_message_raises(self):
        with self.assertRaises(validators.ValidationError):
            validators.validate_message("   ")

    def test_trims_whitespace(self):
        self.assertEqual(validators.validate_message("  salam  "), "salam")


if __name__ == "__main__":
    unittest.main()
