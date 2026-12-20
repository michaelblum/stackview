"""Install only into an isolated directory and check the delivered skill."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Installation(unittest.TestCase):
    def test_install_and_conflict(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "personal skills"
            cmd = [sys.executable, "-B", str(ROOT / "tools/install.py"), "--directory", str(dest)]
            subprocess.run([*cmd, "--dry-run"], check=True, capture_output=True)
            self.assertFalse(dest.exists())
            for _ in range(2):
                subprocess.run(cmd, check=True, capture_output=True)
            skill = dest / "review-with-jury"
            result = subprocess.check_output(
                [sys.executable, "-B", str(skill / "scripts/jury.py"), "demo"], cwd=tmp)
            self.assertEqual(result, (ROOT / "examples/scorecard.md").read_bytes())
            (skill / "SKILL.md").write_text("Keep this.")
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual((skill / "SKILL.md").read_text(), "Keep this.")

    def test_license(self):
        self.assertEqual((ROOT / "LICENSE").read_bytes(),
                         (ROOT / "skills/review-with-jury/LICENSE").read_bytes())
