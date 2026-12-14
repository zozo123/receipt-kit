"""Generate a local inference receipt from a claim and measured samples."""

import argparse
import hashlib
import json
import math
import os
import platform
import shlex
import sys
from fractions import Fraction
from pathlib import Path


def read_input(path):
    raw = path.read_bytes()
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("each input must be a JSON object")
    return data, hashlib.sha256(raw).hexdigest()


def number(value, name):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be a finite nonnegative number")
    # Keep decimal boundaries exact through averaging and comparison.
    return Fraction(str(value))


def compare(claim, runs):
    labels = {}
    for key in ("workload", "metric", "unit"):
        value = claim.get(key)
        if (not isinstance(value, str) or not value.strip()
                or not value.isprintable() or "`" in value):
            raise ValueError(f"{key} must be a nonempty plain-text label without backticks")
        if runs.get(key) != value:
            raise ValueError(f"{key} must match in both inputs")
        labels[key] = value

    claimed = number(claim.get("claimed"), "claimed")
    if not claimed:
        raise ValueError("claimed must be greater than zero")
    tolerance = number(claim.get("tolerance_pct"), "tolerance_pct")
    samples = runs.get("samples")
    if not isinstance(samples, list) or not samples:
        raise ValueError("samples must be a nonempty array")
    measured = sum(number(x, "sample") for x in samples) / len(samples)
    delta = 100 * (measured - claimed) / claimed
    reproduced = abs(delta) <= tolerance
    return {
        **labels,
        "verdict": "green" if reproduced else "red",
        "reproduced": reproduced,
        "claimed": claim["claimed"],
        "measured": float(measured),
        "delta_pct": float(delta),
        "tolerance_pct": claim["tolerance_pct"],
        "aggregation": "mean",
        "sample_count": len(samples),
    }


def markdown(r):
    result = "reproduced" if r["reproduced"] else "not reproduced"
    return f"""# inference receipt: {r['verdict']} — {result}

workload: `{r['workload']}` · metric: `{r['metric']}` · unit: `{r['unit']}`

| claimed | measured (mean of {r['sample_count']}) | delta | tolerance |
| ---: | ---: | ---: | ---: |
| {r['claimed']} | {r['measured']} | {r['delta_pct']:+}% | ±{r['tolerance_pct']}% |

## reproduce from this directory

```sh
{r['reproduce_command']}
```

## environment

python: `{r['environment']['python']}` · platform: `{r['environment']['platform']}`

## input sha256

- claim: `{r['sha256']['claim']}`
- runs: `{r['sha256']['runs']}`
"""


def relative_path(path, out):
    name = os.path.relpath(path, out)
    if not name.isprintable():
        raise ValueError("use printable file paths for the reproduce command")
    return "./" + name if name.startswith("-") else name


def check(claim_path, runs_path, out=Path(".")):
    inputs = {claim_path.resolve(), runs_path.resolve()}
    for name in ("receipt.json", "receipt.md"):
        if (out / name).resolve() in inputs:
            raise ValueError("an output would overwrite an input")

    claim, claim_hash = read_input(claim_path)
    runs, runs_hash = read_input(runs_path)
    receipt = compare(claim, runs)
    receipt["reproduce_command"] = shlex.join([
        "uv", "run", "--project", relative_path(Path(__file__).parent, out),
        relative_path(__file__, out), "check",
        relative_path(claim_path, out), relative_path(runs_path, out),
    ])
    receipt["environment"] = {
        "python": f"{platform.python_implementation()} {platform.python_version()}",
        "platform": f"{platform.system()} {platform.release()} {platform.machine()}",
    }
    receipt["sha256"] = {"claim": claim_hash, "runs": runs_hash}

    encoded = json.dumps(receipt, indent=2, allow_nan=False)
    out.mkdir(parents=True, exist_ok=True)
    (out / "receipt.json").write_text(encoded + "\n", encoding="utf-8")
    (out / "receipt.md").write_text(markdown(receipt), encoding="utf-8")
    print(f"{receipt['verdict']}: {out / 'receipt.md'} + {out / 'receipt.json'}")
    return receipt["reproduced"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    check_cmd = commands.add_parser("check", help="write a receipt in the current directory")
    check_cmd.add_argument("claim", type=Path)
    check_cmd.add_argument("runs", type=Path)
    commands.add_parser("demo", help="write green and red receipts under demo/")
    args = parser.parse_args()
    try:
        if args.command == "check":
            return 0 if check(args.claim, args.runs) else 1
        examples = Path(__file__).resolve().with_name("examples")
        for color, name in (("green", "runs.json"), ("red", "runs-red.json")):
            check(examples / "claim.json", examples / name, Path("demo") / color)
        return 0
    except (OSError, ValueError, OverflowError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.exit(main())
