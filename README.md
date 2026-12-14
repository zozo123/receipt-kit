# receipt kit

by Yossi Eliaz · https://zozo123.github.io/ · https://github.com/zozo123

did the inference claim hold on your workload? compare a claim with recorded
measurements and hand over a markdown receipt plus the same result as json.
this checks the numbers you supply. it does not call a model or verify how
you collected them.

## 10-minute quickstart

use [uv](https://docs.astral.sh/uv/) from the kit directory. uv brings the
python. no credentials, or network after `uv sync`.

1. **minutes 0–2: see both outcomes.**

   ```sh
   uv sync
   uv run receipt.py demo
   ```

   open `demo/green/receipt.md` and `demo/red/receipt.md`. both claim 200 ms
   to first token with 5% tolerance. the means are 204 ms (+2%, green) and
   248 ms (+24%, red). each has a matching `receipt.json`.

2. **minutes 2–7: prepare your inputs.** start with these copies:

   ```sh
   cp examples/claim.json claim.json
   cp examples/runs.json runs.json
   ```

   set the same `workload`, `metric`, and `unit` in both files. use a public-safe
   workload id, not a prompt. in the claim, set `claimed` above zero and
   `tolerance_pct` to a nonnegative percentage. in the runs, replace `samples`
   with one nonnegative number per run on that workload. use at least one run.

3. **minutes 7–10: check and share.**

   ```sh
   uv run receipt.py check claim.json runs.json
   ```

   this replaces `receipt.md` and `receipt.json` in the current directory.
   delta is `100 × (mean − claimed) / claimed`. green means the absolute delta
   is within tolerance, including either boundary. red means outside it.
   check exits 0 for green, 1 for red, 2 for input or file errors.

## replay and privacy

run the command in the receipt from its directory to repeat the calculation.
sha256 hashes identify the exact input bytes, including whitespace. unchanged
inputs, paths, python and platform give identical receipts.
only labels, results, input hashes, command paths and python/platform details
are shared in the receipts. keep labels and paths free of secrets. prompts
are not needed and nothing is sent anywhere.

run the tests with `uv run python -m unittest -v`.

## license

Apache-2.0. see `LICENSE`.
