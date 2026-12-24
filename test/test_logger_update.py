import tempfile
import unittest
from pathlib import Path

from piper_sdk.utils.logger_mag import LogLevel, LogManager


class LoggerUpdateTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "original.log"
        self.name = self.id()
        LogManager.init_logger(self.name, level=LogLevel.INFO, log_file_path=str(self.path))
        self.instance = LogManager._instances[self.name]
        self.logger = LogManager.get_logger(self.name)

    def tearDown(self):
        logger = LogManager._instances.pop(self.name)["logger"]
        for handler in logger.handlers[:]:
            logger.removeHandler(handler)
            handler.close()

    def update(self, path, **kwargs):
        LogManager.update_logger(
            self.name, local_area="test", log_to_file=True, log_file_path=str(path), **kwargs
        )

    def test_enable_logging_in_new_directory(self):
        target = self.path.parent / "logs" / "arm.log"
        self.update(target)
        self.logger.info("first record")
        self.assertIn("first record", target.read_text(encoding="utf-8"))

    def test_ignored_update_preserves_file_settings(self):
        self.update(self.path)
        self.update(self.path.with_name("other.log"), file_mode="a")
        self.assertEqual(LogManager.get_log_file_path(self.name), str(self.path))
        self.assertEqual(self.instance["file_mode"], "w")

    def test_failed_switch_keeps_writing_to_original_file(self):
        self.update(self.path)
        self.addCleanup(self.instance["file_handler"].close)
        with self.assertRaises(OSError):
            self.update(self.path.parent, force_update=True)
        self.logger.info("after failure")
        self.assertIn("after failure", self.path.read_text(encoding="utf-8"))
        self.assertEqual(LogManager.get_log_file_path(self.name), str(self.path))

    def test_same_target_as_path_does_not_truncate(self):
        self.update(self.path)
        self.logger.info("keep this record")
        LogManager.update_logger(
            self.name, local_area="test", log_to_file=True, log_file_path=self.path, force_update=True
        )
        self.assertIn("keep this record", self.path.read_text(encoding="utf-8"))

    def test_switch_closes_old_file(self):
        self.update(self.path)
        old = self.instance["file_handler"]
        target = self.path.with_name("other.log")
        self.update(target, file_mode="a", force_update=True)
        self.assertIsNone(old.stream)
        self.logger.info("only in new log")
        self.assertIn("only in new log", target.read_text(encoding="utf-8"))
        self.assertNotIn("only in new log", self.path.read_text(encoding="utf-8"))
