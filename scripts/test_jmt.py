#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Unit tests for scripts/jmt.py.

Run: python3 -m unittest scripts/test_jmt.py
"""
import io
import json
import pathlib
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parent
sys.path.insert(0, str(SCRIPTS_DIR))

import jmt  # noqa: E402


SAMPLE_CARD_EMPTY_DP = """\
---
id: alpha-card
title: Alpha technique
renderer: [forward, deferred]
hardware: [m2]
bottleneck: [shader-bound]
effort: shader-code
exactness: exact-with-proof
detect:
  tool: shader-statistics
  threshold: "hot shader spills > 0 bytes"
suited_for: ["high-register fragment shaders"]
not_suited_for: ["bandwidth-bound passes"]
status: open
links: [cards/README.md]
---

# Alpha technique

## How to tell which shape you have

Inspect shader statistics for register spills.

## Data points

```yaml
[]
```
"""

SAMPLE_CARD_WITH_DP = """\
---
id: beta-card
title: Beta technique
renderer: [tiled, forward]
hardware: [m2, m4]
bottleneck: [serial-stages, bandwidth]
effort: renderer-code
exactness: exact
detect:
  tool: mst, stage-reader
  threshold: "overlap near zero"
suited_for: ["aliased transient targets"]
not_suited_for: ["single-pass frames"]
status: measured
links: [tools/README.md#apple]
---

# Beta technique

## How to tell which shape you have

Measure stage overlap with stage-reader.

## Data points

```yaml
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: not stated
  frame: ~20 ms, GPU-bound
  bottleneck: [serial-stages]
  change: scoped flush on aliased targets
  result: "-0.50 ms p50; A/A +-0.05 ms; 16 pairs"
  exactness: exact
  confidence: measured
  shape_note: "recovered vertex-beside-fragment overlap"
```
"""

SAMPLE_CARD_NO_YAML_DP = """\
---
id: gamma-card
title: Gamma technique
renderer: [deferred]
hardware: []
bottleneck: [bandwidth]
effort: desk
exactness: approximate
detect:
  tool: pass-dump
  threshold: "large uncompressed targets"
suited_for: ["bandwidth-bound frames"]
not_suited_for: ["compute-bound frames"]
status: bench-only
links: []
---

# Gamma technique

## Data points

No data points yet.
"""

SAMPLE_README = """\
# Technique cards

## Written

| Card | Effort | Exactness | Status |
|---|---|---|---|
| [alpha-card](alpha-card.md) | shader-code | exact-with-proof | open |
| [beta-card](beta-card.md) | renderer-code | exact | open |
| [gamma-card](gamma-card.md) | desk | approximate | bench-only |
"""

SAMPLE_ISSUE = """\
# Two-queue wait stalls on macOS

**Kind:** suspected OS bug  **Status:** candidate; needs repro

> **Filed as:** not yet filed. **File this:** see REPORTING.md.

## Symptom

A render command buffer on a second queue stalls for four seconds when waiting on the first queue.

## Workaround

Use a single queue.
"""


def run_cli(argv):
    out = io.StringIO()
    err = io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = jmt.main(argv)
    return rc, out.getvalue(), err.getvalue()


class JmtTests(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        (self.tmp / "cards").mkdir()
        (self.tmp / "known-issues").mkdir()
        (self.tmp / "scripts").mkdir()
        shutil.copy2(REPO_ROOT / "scripts" / "build_index.py", self.tmp / "scripts" / "build_index.py")

        (self.tmp / "cards" / "alpha-card.md").write_text(SAMPLE_CARD_EMPTY_DP)
        (self.tmp / "cards" / "beta-card.md").write_text(SAMPLE_CARD_WITH_DP)
        (self.tmp / "cards" / "gamma-card.md").write_text(SAMPLE_CARD_NO_YAML_DP)
        (self.tmp / "cards" / "README.md").write_text(SAMPLE_README)

        (self.tmp / "known-issues" / "README.md").write_text("# Known issues\n")
        (self.tmp / "known-issues" / "REPORTING.md").write_text("# Reporting\n")
        (self.tmp / "known-issues" / "two-queue-stall.md").write_text(SAMPLE_ISSUE)

        # Build index.yaml in the temp repo
        import subprocess
        subprocess.run(
            [sys.executable, str(self.tmp / "scripts" / "build_index.py")],
            cwd=str(self.tmp),
            check=True,
            capture_output=True,
        )

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_query_filters_and_json(self):
        rc, out, _ = run_cli(["--root", str(self.tmp), "query", "--hardware", "m2", "--json"])
        self.assertEqual(rc, 0)
        data = json.loads(out)
        self.assertEqual([c["id"] for c in data], ["alpha-card", "beta-card"])
        self.assertEqual(data[0]["dp_count"], 0)
        self.assertEqual(data[1]["dp_count"], 1)

        # list alias + --has-dp
        rc, out, _ = run_cli(["--root", str(self.tmp), "list", "--has-dp", "--json"])
        self.assertEqual(rc, 0)
        self.assertEqual([c["id"] for c in json.loads(out)], ["beta-card"])

        # --no-dp + --match across detect/suited_for
        rc, out, _ = run_cli(["--root", str(self.tmp), "query", "--no-dp", "--match", "register", "--json"])
        self.assertEqual(rc, 0)
        self.assertEqual([c["id"] for c in json.loads(out)], ["alpha-card"])

        # --match across data_points
        rc, out, _ = run_cli(["--root", str(self.tmp), "query", "--match", "vertex-beside-fragment", "--json"])
        self.assertEqual(rc, 0)
        self.assertEqual([c["id"] for c in json.loads(out)], ["beta-card"])

        # --limit and text output
        rc, out, _ = run_cli(["--root", str(self.tmp), "query", "--limit", "1"])
        self.assertEqual(rc, 0)
        lines = out.strip().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertIn("alpha-card", lines[0])
        self.assertIn("cards/alpha-card.md", lines[1])

    def test_show_modes(self):
        rc, out, _ = run_cli(["--root", str(self.tmp), "show", "beta-card", "--detect-only", "--json"])
        self.assertEqual(rc, 0)
        payload = json.loads(out)
        self.assertEqual(payload["detect"]["tool"], "mst, stage-reader")
        self.assertIn("stage-reader", payload["how_to_tell"])

        rc, out, _ = run_cli(["--root", str(self.tmp), "show", "beta-card", "--dp-only", "--json"])
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(out)["dp_count"], 1)

        rc, out, _ = run_cli(["--root", str(self.tmp), "show", "alpha-card", "--frontmatter-only", "--json"])
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(out)["effort"], "shader-code")

        rc, out, _ = run_cli(["--root", str(self.tmp), "show", "beta-card"])
        self.assertEqual(rc, 0)
        self.assertIn("beta-card [measured | renderer-code | exact]", out)
        self.assertIn("data_points (1):", out)

    def test_issues_and_json(self):
        rc, out, _ = run_cli(["--root", str(self.tmp), "issues", "--match", "single queue", "--json"])
        self.assertEqual(rc, 0)
        items = json.loads(out)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["id"], "two-queue-stall")
        self.assertEqual(items[0]["kind"], "suspected OS bug")
        self.assertIn("four seconds", items[0]["summary"])

        rc, out, _ = run_cli(["--root", str(self.tmp), "issues", "--match", "nonexistent"])
        self.assertEqual(rc, 0)
        self.assertIn("No matching known issues", out)

    def test_stats_and_json(self):
        rc, out, _ = run_cli(["--root", str(self.tmp), "stats", "--json"])
        self.assertEqual(rc, 0)
        st = json.loads(out)
        self.assertEqual(st["cards"], 3)
        self.assertEqual(st["total_data_points"], 1)
        self.assertEqual(st["cards_with_zero_dp_count"], 2)
        self.assertEqual(st["cards_with_zero_dp"], ["alpha-card", "gamma-card"])
        self.assertEqual(st["by_status"], {"bench-only": 1, "measured": 1, "open": 1})

    def test_add_dp_flags_replaces_empty_and_rebuilds(self):
        base_args = [
            "--root", str(self.tmp), "add-dp", "alpha-card",
            "--renderer", "forward+",
            "--shaders", "translated",
            "--hardware", "M2-class Mac",
            "--resolution", "not stated",
            "--frame", "~18 ms, GPU-bound",
            "--bottleneck", "shader-bound,shader-register-pressure",
            "--change", "narrowed hot temp to half",
            "--result", "-0.30 ms p50; A/A +-0.04 ms; 12 pairs",
            "--exactness", "exact-with-proof",
            "--confidence", "measured",
            "--shape-note", "cut register spills from 64 to 0 bytes",
        ]
        # Dry run leaves file untouched
        rc, out, _ = run_cli(base_args + ["--dry-run"])
        self.assertEqual(rc, 0)
        self.assertIn("dry-run", out)
        self.assertIn("[]", (self.tmp / "cards" / "alpha-card.md").read_text())

        # Actual write replaces [] and rebuilds index.yaml
        rc, out, _ = run_cli(base_args)
        self.assertEqual(rc, 0)
        card_text = (self.tmp / "cards" / "alpha-card.md").read_text()
        self.assertNotIn("\n[]\n", card_text)
        self.assertIn("bottleneck: [shader-bound, shader-register-pressure]", card_text)

        # Verify index.yaml picked up the new data point
        rc, out, _ = run_cli(["--root", str(self.tmp), "query", "--match", "narrowed hot temp", "--json"])
        self.assertEqual(rc, 0)
        res = json.loads(out)
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0]["id"], "alpha-card")
        self.assertEqual(res[0]["dp_count"], 1)

    def test_add_dp_from_yaml_appends_and_creates_block(self):
        dp_file = self.tmp / "new_dp.yaml"
        dp_file.write_text(
            "- renderer: synthetic-bench\n"
            "  shaders: native\n"
            "  hardware: M2-class Mac\n"
            "  resolution: bench\n"
            "  frame: bench\n"
            "  bottleneck: [bandwidth]\n"
            "  change: dropped shader-write flag\n"
            '  result: "-12 % bandwidth; A/A +-0.5 %; 8 runs"\n'
            "  exactness: exact\n"
            "  confidence: bench-only\n"
            '  shape_note: "lossless compression engaged"\n'
        )
        # Append to card with existing dp
        rc, _, _ = run_cli(["--root", str(self.tmp), "add-dp", "beta-card", "--from-yaml", str(dp_file), "--no-rebuild"])
        self.assertEqual(rc, 0)
        info = jmt.parse_card_file(self.tmp / "cards" / "beta-card.md")
        self.assertEqual(len(info["data_points"]), 2)

        # Append to card with no yaml block yet
        rc, _, _ = run_cli(["--root", str(self.tmp), "add-dp", "gamma-card", "--from-yaml", str(dp_file), "--no-rebuild"])
        self.assertEqual(rc, 0)
        info = jmt.parse_card_file(self.tmp / "cards" / "gamma-card.md")
        self.assertEqual(len(info["data_points"]), 1)

    def test_add_dp_validation_rejects_bad_input(self):
        rc, _, err = run_cli([
            "--root", str(self.tmp), "add-dp", "alpha-card",
            "--renderer", "invalid-renderer",
            "--shaders", "native",
            "--hardware", "M2",
            "--resolution", "bench",
            "--frame", "bench",
            "--bottleneck", "bandwidth",
            "--change", "x",
            "--result", "y",
            "--exactness", "exact",
            "--confidence", "measured",
            "--shape-note", "z",
        ])
        self.assertEqual(rc, 1)
        self.assertIn("invalid renderer", err)

        # Missing required fields
        rc, _, err = run_cli(["--root", str(self.tmp), "add-dp", "alpha-card", "--renderer", "forward"])
        self.assertEqual(rc, 1)
        self.assertIn("missing required fields", err)

    def test_check_and_sync_readme(self):
        # Initially beta-card has status drift in SAMPLE_README (open vs measured)
        rc, out, _ = run_cli(["--root", str(self.tmp), "check", "--json"])
        self.assertEqual(rc, 1)
        report = json.loads(out)
        self.assertFalse(report["ok"])
        self.assertEqual(report["errors"], [])
        self.assertEqual(len(report["readme_drift"]), 1)
        self.assertIn("beta-card.status", report["readme_drift"][0])

        # sync-readme --dry-run shows diff without editing
        rc, diff_out, _ = run_cli(["--root", str(self.tmp), "sync-readme", "--dry-run"])
        self.assertEqual(rc, 0)
        self.assertIn("+| [beta-card](beta-card.md) | renderer-code | exact | measured |", diff_out)
        self.assertIn("| open |", (self.tmp / "cards" / "README.md").read_text())

        # sync-readme writes and makes check pass
        rc, _, _ = run_cli(["--root", str(self.tmp), "sync-readme"])
        self.assertEqual(rc, 0)
        rc, out, _ = run_cli(["--root", str(self.tmp), "check", "--json"])
        self.assertEqual(rc, 0)
        report = json.loads(out)
        self.assertTrue(report["ok"])
        self.assertEqual(len(report["warnings"]), 1)
        self.assertIn("gamma-card.md", report["warnings"][0])

    def test_prose_before_yaml_data_points(self):
        prose_card = """\
---
id: delta-card
title: Delta technique
renderer: [forward]
hardware: [m2]
bottleneck: [shader-bound]
effort: shader-code
exactness: exact
detect:
  tool: pairbench
  threshold: "descriptor loads in hot loop"
suited_for: ["fixed-slot textures"]
not_suited_for: ["bindless"]
status: open
links: [cards/README.md]
---

# Delta technique

## Data points

**Offline bench note:** explanatory prose preceding the fenced YAML block.

```yaml
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: bench
  frame: offline shader bench
  bottleneck: [shader-bound]
  change: direct slot binding
  result: "-3.0 % median; A/A +-0.2 %; 16 runs"
  exactness: exact
  confidence: bench-validated
  shape_note: "fixed-slot textures sampled in loop"
```

## Notes

```yaml
- unrelated: true
```
"""
        (self.tmp / "cards" / "delta-card.md").write_text(prose_card)
        readme = (self.tmp / "cards" / "README.md").read_text()
        (self.tmp / "cards" / "README.md").write_text(
            readme + "| [delta-card](delta-card.md) | shader-code | exact | open |\n"
        )

        # Rebuild index.yaml with updated build_index.py
        import subprocess
        shutil.copy2(REPO_ROOT / "scripts" / "build_index.py", self.tmp / "scripts" / "build_index.py")
        subprocess.run(
            [sys.executable, str(self.tmp / "scripts" / "build_index.py")],
            cwd=str(self.tmp),
            check=True,
            capture_output=True,
        )

        # build_index.py indexed the data point despite leading prose (and ignored ## Notes)
        rc, out, _ = run_cli(["--root", str(self.tmp), "query", "--match", "direct slot binding", "--json"])
        self.assertEqual(rc, 0)
        res = json.loads(out)
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0]["id"], "delta-card")
        self.assertEqual(res[0]["dp_count"], 1)

        # show --dp-only extracts the YAML block cleanly
        rc, out, _ = run_cli(["--root", str(self.tmp), "show", "delta-card", "--dp-only", "--json"])
        self.assertEqual(rc, 0)
        payload = json.loads(out)
        self.assertEqual(payload["dp_count"], 1)
        self.assertEqual(payload["data_points"][0]["change"], "direct slot binding")

        # add-dp appends inside the existing YAML block, preserves prose, and rebuilds index.yaml
        rc, _, _ = run_cli([
            "--root", str(self.tmp), "add-dp", "delta-card",
            "--renderer", "forward+",
            "--shaders", "translated",
            "--hardware", "M2-class Mac",
            "--resolution", "not stated",
            "--frame", "~19 ms, GPU-bound",
            "--bottleneck", "shader-bound",
            "--change", "second measurement",
            "--result", "-0.40 ms p50; A/A +-0.04 ms; 12 pairs",
            "--exactness", "exact",
            "--confidence", "measured",
            "--shape-note", "in-frame confirmation",
        ])
        self.assertEqual(rc, 0)
        updated_text = (self.tmp / "cards" / "delta-card.md").read_text()
        self.assertIn("**Offline bench note:** explanatory prose preceding the fenced YAML block.", updated_text)
        rc, out, _ = run_cli(["--root", str(self.tmp), "query", "--match", "second measurement", "--json"])
        self.assertEqual(rc, 0)
        res = json.loads(out)
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0]["dp_count"], 2)

        # check emits no warning for delta-card (still warns for gamma-card which has no yaml block)
        run_cli(["--root", str(self.tmp), "sync-readme"])
        rc, out, _ = run_cli(["--root", str(self.tmp), "check", "--json"])
        self.assertEqual(rc, 0)
        report = json.loads(out)
        self.assertTrue(report["ok"])
        self.assertFalse(any("delta-card" in w for w in report["warnings"]))
        self.assertTrue(any("gamma-card" in w for w in report["warnings"]))


if __name__ == "__main__":
    unittest.main()
