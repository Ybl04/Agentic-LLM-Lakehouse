"""Smoke tests for the shared configuration contract."""

import os
import unittest
from pathlib import Path
from unittest.mock import patch

from lakehouse.settings import load_settings


class SettingsTests(unittest.TestCase):
    def test_defaults(self):
        with patch.dict(os.environ, {}, clear=True):
            settings = load_settings()
        self.assertEqual(settings.data_dir, Path("data"))
        self.assertEqual(settings.chutes_dataset, "harvardMadsys/chutes_metadata")
        self.assertEqual(settings.freeinference_history_hours, 2)
        self.assertEqual(settings.freeinference_poll_minutes, 5)

    def test_environment_overrides(self):
        overrides = {
            "LAKEHOUSE_DATA_DIR": "scratch-data",
            "FREEINFERENCE_HISTORY_URL": "https://example.org/history",
            "FREEINFERENCE_POLL_MINUTES": "15",
        }
        with patch.dict(os.environ, overrides, clear=True):
            settings = load_settings()
        self.assertEqual(settings.data_dir, Path("scratch-data"))
        self.assertEqual(settings.freeinference_history_url, "https://example.org/history")
        self.assertEqual(settings.freeinference_poll_minutes, 15)

    def test_invalid_poll_interval(self):
        with patch.dict(os.environ, {"FREEINFERENCE_POLL_MINUTES": "0"}, clear=True):
            with self.assertRaises(ValueError):
                load_settings()


if __name__ == "__main__":
    unittest.main()
