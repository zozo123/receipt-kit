import hashlib
import json
import os
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import receipt


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        labels = {"workload": "chat-v1", "metric": "latency", "unit": "s"}
        self.claim = dict(labels, claimed=0.2, tolerance_pct=5)
        self.runs = dict(labels, samples=[0.18, 0.2])

    def cli(self, *args, status=0):
        proc = subprocess.run(
            [sys.executable, receipt.__file__, *args], cwd=self.root,
            env={**os.environ, "API_KEY": "secret-canary"}, capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, status, proc.stderr)
        return proc

    def test_check_and_replay(self):
        self.runs["prompt"] = "private-canary"
        hashes = {}
        for key, data in [("claim", self.claim), ("runs", self.runs)]:
            raw = (json.dumps(data) + "\n").encode()
            (self.root / f"my {key}.json").write_bytes(raw)
            hashes[key] = hashlib.sha256(raw).hexdigest()
        self.cli("check", "my claim.json", "my runs.json")
        paths = [self.root / name for name in ("receipt.json", "receipt.md")]
        before = [p.read_bytes() for p in paths]
        report = json.loads(before[0])
        self.assertEqual(report["verdict"], "green")
        self.assertEqual(report["measured"], 0.19)
        self.assertEqual(report["delta_pct"], -5)
        self.assertEqual(report["sha256"], hashes)
        self.assertEqual(set(report["environment"]), {"python", "platform"})
        self.assertNotIn(b"canary", b"".join(before))
        self.assertIn(report["reproduce_command"].encode(), before[1])
        for path in paths:
            path.unlink()
        subprocess.run(shlex.split(report["reproduce_command"]), cwd=self.root,
                       check=True, capture_output=True)
        self.assertEqual(before, [p.read_bytes() for p in paths])

    def test_demo_and_red_exit(self):
        self.cli("demo")
        for color, mean, delta in [("green", 204, 2), ("red", 248, 24)]:
            folder = self.root / "demo" / color
            report = json.loads((folder / "receipt.json").read_bytes())
            self.assertEqual(report["verdict"], color)
            self.assertEqual(report["reproduced"], color == "green")
            self.assertEqual((report["measured"], report["delta_pct"]), (mean, delta))
            self.assertIn(color, (folder / "receipt.md").read_text())
            command = shlex.split(report["reproduce_command"])
            replay = subprocess.run(command, cwd=folder, capture_output=True)
            self.assertEqual(replay.returncode, 1 if color == "red" else 0)

    def test_inclusive_tolerance(self):
        for value, expected in [(0.19, True), (0.21, True), (0.189, False), (0.211, False)]:
            result = receipt.compare(self.claim, dict(self.runs, samples=[value]))
            self.assertEqual(result["reproduced"], expected)

    def test_invalid_claims(self):
        for change in ({"claimed": 0}, {"claimed": True}, {"tolerance_pct": -1}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                receipt.compare({**self.claim, **change}, self.runs)

    def test_invalid_runs(self):
        for samples in ([], [None], ["1"], [-1], [float("nan")], [float("inf")]):
            with self.subTest(samples=samples), self.assertRaises(ValueError):
                receipt.compare(self.claim, dict(self.runs, samples=samples))
        for key in ("workload", "metric", "unit"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                receipt.compare(self.claim, {**self.runs, key: "different"})

    def test_bad_json(self):
        (self.root / "bad.json").write_text("not json")
        self.cli("check", "bad.json", "bad.json", status=2)
        self.assertFalse(list(self.root.glob("receipt.*")))
