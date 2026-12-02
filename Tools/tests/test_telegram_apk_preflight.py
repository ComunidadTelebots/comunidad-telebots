import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from telegram_apk_preflight import plan


class ReleasePreflightTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.apk = Path(self.temp.name) / "test.apk"
        self.apk.write_bytes(b"synthetic APK input")
        self.sha = hashlib.sha256(self.apk.read_bytes()).hexdigest()
        self.cert = 'b' * 64
        self.policy = {"bot": "@comunidadtelebotsapkbot", "channel_id": -1000000001234,
                       "stages": ["rc"], "current_api": 36,
                       "certificate_sha256": {"rc": self.cert}}
        self.report = {"stage": "rc", "signing_mode": "distribution", "package_id": "org.comunidadtelebots.rc",
                       "certificate_sha256": self.cert, "source_sha": "a" * 40, "version_code": 123,
                       "apk_sha256": self.sha, "size_bytes": self.apk.stat().st_size,
                       "manifest_ok": True, "zip_alignment_ok": True, "firebase_enabled": True,
                       "crashlytics_id_ok": True, "elf_alignment_ok": ["arm64-v8a"], "abis": ["arm64-v8a"],
                       "min_sdk": 23, "target_sdk": 36, "upgrade_retains_data": True, "ui_tested": True,
                       "tests": [self.case(23), self.case(36, "SM-A566B"), self.case(36, "SM-X216B", 16384)]}

    def case(self, api, model=None, page_size=4096):
        return {"api": api, "model": model, "kind": "physical" if model else "emulator",
                "abi": "arm64-v8a", "page_size": page_size, "apk_sha256": self.sha, "installed": True,
                "started": True, "resumed": True, "no_crash_or_anr": True}

    def check(self):
        return plan(self.apk, self.report, self.policy)

    def test_selects_transport_without_sending(self):
        result = self.check()
        self.assertEqual(result["method"], "document")
        self.assertFalse(result["automatic_send"])

    def test_channel_must_be_configured(self):
        self.policy["channel_id"] = None
        with self.assertRaisesRegex(ValueError, "channel"):
            self.check()

    def test_diagnostic_signatures_are_rejected(self):
        self.report["signing_mode"] = "disposable"
        with self.assertRaisesRegex(ValueError, "diagnostic"):
            self.check()

    def test_wrong_bytes_fail(self):
        self.apk.write_bytes(b"different")
        with self.assertRaisesRegex(ValueError, "bytes"):
            self.check()

    def test_wrong_certificate_fail(self):
        self.policy["certificate_sha256"]["rc"] = "c" * 64
        with self.assertRaisesRegex(ValueError, "certificate"):
            self.check()

    def test_no_physical_tab_fails(self):
        self.report["tests"][-1]["kind"] = "emulator"
        with self.assertRaisesRegex(ValueError, "SM-X216B"):
            self.check()

    def test_no_boundary_api_fails(self):
        self.report["tests"][0]["api"] = 24
        with self.assertRaisesRegex(ValueError, "API 23"):
            self.check()

    def test_zip_alignment_alone_is_not_16k_runtime(self):
        self.report["tests"][-1]["page_size"] = 4096
        with self.assertRaisesRegex(ValueError, "16 KiB"):
            self.check()

    def test_large_apk_and_unverified_download_cannot_pass(self):
        with patch("telegram_apk_preflight.MAX_SERVERLESS_FETCH_BYTES", 1):
            with self.assertRaisesRegex(ValueError, "large APK"):
                self.check()
            self.report["public_release_asset"] = (
                "https://github.com/ComunidadTelebots/comunidad-telebots/releases/download/v1/telebots.apk")
            self.report["public_download_verified_sha256"] = self.sha
            self.assertEqual(self.check()["method"], "release_link")
            self.report["public_release_asset"] += "?x=signed"
            with self.assertRaisesRegex(ValueError, "large APK"):
                self.check()


if __name__ == "__main__":
    unittest.main()
