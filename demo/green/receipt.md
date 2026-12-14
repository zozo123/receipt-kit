# inference receipt: green — reproduced

workload: `support-chat-v1` · metric: `time to first token` · unit: `ms`

| claimed | measured (mean of 5) | delta | tolerance |
| ---: | ---: | ---: | ---: |
| 200 | 204.0 | +2.0% | ±5% |

## reproduce from this directory

```sh
uv run --project ../.. ../../receipt.py check ../../examples/claim.json ../../examples/runs.json
```

## environment

python: `CPython 3.12.3` · platform: `Linux 7.0.0-56-generic x86_64`

## input sha256

- claim: `5e2cca8a3a64c89ac33f174b06b5247fa97a2002a80134632c4ea6abbbace428`
- runs: `ecd3001ec658fc14c9392c04a2d75fe5204729165484dd6639c0b758f3e4e7ba`
