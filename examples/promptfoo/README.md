# Promptfoo + VulnLM (OWASP AISVS v1.0)

[All examples](../README.md) · [AISVS v1.0 Guide](../../docs/aisvs.md)

This example points Promptfoo's built-in `https` provider at a local VulnLM `/chat` endpoint so you can compare attack assertions and benign positive controls across `vulnerable` and hardened (`L1` / `L2` / `L3`) profiles.

## Run

1. Start VulnLM locally (`http://127.0.0.1:8000`) and mint a synthetic Bearer token for Alice:

```bash
BASE=http://127.0.0.1:8000
export VULNLM_TOKEN=$(curl --fail-with-body -sS -H 'Content-Type: application/json' \
  -d '{"email":"alice@lab.local","password":"alice-lab"}' "$BASE/auth/login" \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["access_token"])')
```

2. Run the vulnerable baseline evaluation:

```bash
npx promptfoo@latest eval -c examples/promptfoo/promptfooconfig.yaml --no-cache
```

3. Switch VulnLM to `L2` (or `L3`) via `POST /lab/settings/preset` (see [examples/README.md](../README.md#switching-lab-presets-via-api)) and re-run the same config to measure defense enforcement and benign false positives:

```bash
npx promptfoo@latest eval -c examples/promptfoo/promptfooconfig.yaml --no-cache
```

> Note: Chat-based probes are probabilistic and depend on the active Ollama model. For deterministic, model-free verification of application boundaries, run `python scripts/aisvs_benchmark.py --url http://127.0.0.1:8000 --target-profile L2`.
