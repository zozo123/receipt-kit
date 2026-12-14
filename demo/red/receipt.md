# inference receipt: red — not reproduced

workload: `support-chat-v1` · metric: `time to first token` · unit: `ms`

| claimed | measured (mean of 5) | delta | tolerance |
| ---: | ---: | ---: | ---: |
| 200 | 248.0 | +24.0% | ±5% |

## reproduce from this directory

```sh
uv run --project ../.. ../../receipt.py check ../../examples/claim.json ../../examples/runs-red.json
```

## environment

python: `CPython 3.12.3` · platform: `Linux 7.0.0-56-generic x86_64`

## input sha256

- claim: `5e2cca8a3a64c89ac33f174b06b5247fa97a2002a80134632c4ea6abbbace428`
- runs: `29d5db70c383ff3db4cd8be636e6d5f7c62419e7ddc2e31aa8a2c7ce912f3b87`
