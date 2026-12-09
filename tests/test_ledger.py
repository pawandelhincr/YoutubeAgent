import tempfile
import unittest
from unittest.mock import patch, Mock
from upload_ledger import publish_once


class LedgerTests(unittest.TestCase):
    def test_duplicate_and_platform_independence(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict("os.environ", {"OUTPUT_DIR": folder, "UPLOAD_LEDGER_BUCKET": "", "CLOUD_RUN_JOB": ""}):
            fn = Mock(return_value="video")
            self.assertEqual(publish_once("youtube", "Remote Jobs", fn), "video")
            with self.assertRaises(FileExistsError):
                publish_once("youtube", " remote  jobs ", fn)
            fn.assert_called_once()
            self.assertEqual(publish_once("facebook", "Remote Jobs", fn), "video")

    def test_ambiguous_failure_retains_claim(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict("os.environ", {"OUTPUT_DIR": folder, "UPLOAD_LEDGER_BUCKET": "", "CLOUD_RUN_JOB": ""}):
            with self.assertRaises(ValueError):
                publish_once("youtube", "Jobs", Mock(side_effect=ValueError))
            with self.assertRaises(FileExistsError):
                publish_once("youtube", "Jobs", Mock())

    def test_cloud_requires_bucket(self):
        with patch.dict("os.environ", {"UPLOAD_LEDGER_BUCKET": "", "CLOUD_RUN_JOB": "agent"}):
            with self.assertRaises(RuntimeError):
                publish_once("youtube", "Jobs", Mock())
