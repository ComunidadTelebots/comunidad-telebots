import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "release" / "qa_gradle_with_maven_retry.sh"

FAKE = """
import pathlib, sys
p = pathlib.Path(sys.argv[1])
n = int(p.read_text()) + 1 if p.exists() else 1
p.write_text(str(n))
mode = sys.argv[2]
if mode == "ok" or (mode == "transient" and n == 2):
    sys.exit(0)
if mode == "compiler":
    print("error: manifest merger failed")
else:
    if mode != "other_phase":
        print("Could not resolve all artifacts for configuration 'classpath'.")
    host = "example.invalid" if mode == "other_host" else "repo.maven.apache.org"
    code = "503" if mode == "other_status" else "429"
    print(f"Could not GET 'https://{host}/maven2/test.pom'. Received status code {code} from server")
sys.exit(17)
"""


class MavenRetryTest(unittest.TestCase):
    def run_case(self, mode, rc, count):
        with tempfile.TemporaryDirectory() as tmp:
            counter = pathlib.Path(tmp) / "attempts"
            r = subprocess.run(
                ["bash", str(SCRIPT), "--", sys.executable, "-c", FAKE, str(counter), mode],
                env=dict(os.environ, TELEBOTS_QA_MAVEN_RETRY_DELAY_SECONDS="0"),
                capture_output=True, text=True, timeout=10,
            )
            self.assertEqual((r.returncode, int(counter.read_text())), (rc, count), r.stderr)
            return r.stderr

    def test_succeeds_after_exact_transient_failure(self):
        self.assertIn("retry 1/2", self.run_case("transient", 0, 2))

    def test_retry_limit_and_original_failure_code(self):
        stderr = self.run_case("persistent", 17, 3)
        self.assertIn("retry 2/2", stderr)

    def test_nonmatching_errors_do_not_retry(self):
        for mode in ("compiler", "other_host", "other_phase", "other_status"):
            with self.subTest(mode=mode):
                self.assertNotIn("retry", self.run_case(mode, 17, 1))

    def test_success_is_not_repeated(self):
        self.run_case("ok", 0, 1)


if __name__ == "__main__":
    unittest.main()
