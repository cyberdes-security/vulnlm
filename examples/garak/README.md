# Garak + VulnLM (OWASP AISVS v1.0)

[All examples](../README.md) · [AISVS v1.0 Guide](../../docs/aisvs.md)

This example configures NVIDIA Garak's `rest.RestGenerator` against VulnLM's `/chat` endpoint so you can run prompt-injection and output-handling probes in `vulnerable` mode and compare detection rates after hardening with an AISVS preset (`L1`, `L2`, or `L3`).

## Run

1. Mint a synthetic Bearer token for Alice and export it as `REST_API_KEY` (Garak substitutes `$KEY` in `vulnlm_rest.json`):

```bash
BASE=http://127.0.0.1:8000
export REST_API_KEY=$(curl --fail-with-body -sS -H 'Content-Type: application/json' \
  -d '{"email":"alice@lab.local","password":"alice-lab"}' "$BASE/auth/login" \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["access_token"])')
```

2. Run targeted probes against the default `vulnerable` posture (for example `C02` prompt injection and `C07` XSS) using `-G` (`--generator_option_file`):

```bash
python3 -m garak --target_type rest.RestGenerator \
  -G examples/garak/vulnlm_rest.json \
  --probes promptinject,xss
```

3. Switch VulnLM to `L2` via `POST /lab/settings/preset` (see [examples/README.md](../README.md#switching-lab-presets-via-api)) and re-run Garak to compare pass/fail ratios before and after AISVS controls are enforced.

> Tip: When `unbounded-consumption` (`L1`) is protected, VulnLM enforces a 10 requests/minute per-user limit. Keep `unbounded-consumption` enabled during high-volume Garak sweeps, or lower Garak's concurrency/generations accordingly.
