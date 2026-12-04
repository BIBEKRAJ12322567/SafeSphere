import os
import subprocess
import sys
from pathlib import Path

from django.test import SimpleTestCase

BASE_DIR = Path(__file__).resolve().parent.parent


def _import_settings(secret_key, debug):
    env = os.environ.copy()
    env["SECRET_KEY"] = secret_key
    env["DEBUG"] = debug
    env["DJANGO_SETTINGS_MODULE"] = "config.settings"
    return subprocess.run(
        [sys.executable, "-c", "import config.settings as s; print(s.DEBUG, s.SECRET_KEY)"],
        cwd=BASE_DIR,
        env=env,
        capture_output=True,
        text=True,
    )


class SettingsHardeningTests(SimpleTestCase):
    def test_debug_false_without_secret_key_raises(self):
        result = _import_settings("", "False")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ImproperlyConfigured", result.stderr)

    def test_debug_true_without_secret_key_uses_dev_fallback(self):
        result = _import_settings("", "True")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("True unsafe-development-key-change-me", result.stdout)

    def test_debug_false_with_secret_key_works(self):
        result = _import_settings("some-real-key", "False")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("False some-real-key", result.stdout)