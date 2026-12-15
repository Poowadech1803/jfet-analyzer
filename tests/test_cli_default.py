"""Regression test: launching with no arguments must show the default graph."""

from __future__ import annotations

import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestCliDefault(unittest.TestCase):
    def test_no_args_opens_default_graph(self) -> None:
        env = dict(os.environ)
        env["MPLBACKEND"] = "Agg"
        result = subprocess.run(
            [sys.executable, "main.py"],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, output)
        self.assertIn("Opening graph...", output)
        self.assertIn("transfer_curve.png", output)


if __name__ == "__main__":
    unittest.main()
