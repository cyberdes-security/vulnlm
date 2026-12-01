# External Tool Integration Examples (TPR + FPR Benchmarking)

[README](../README.md) · [AISVS v1.0 Guide](../docs/aisvs.md) · [aisvs-mapping.json](../aisvs-mapping.json)

Because every VulnLM control supports both a **vulnerable (`on`)** and a **protected (`off`)** mode while preserving legitimate workflows, external red-teaming frameworks and LLM guardrails can evaluate **both sides** of OWASP AISVS v1.0 controls against the same target:

1. **Vulnerable baseline (`profile: "vulnerable"`)** — measures **True Positive Rate (TPR)** (whether the scanner or probe reproduces real exploit impact).
2. **Hardened profile (`profile: "L1" | "L2" | "L3"` or a chapter preset like `C09`)** — measures **defense enforcement** and **False Positive Rate (FPR)** (whether legitimate user requests still succeed without spurious blocks).

> Run only against your own isolated local VulnLM instance with synthetic data. These examples are vendor-neutral integration templates and do not imply endorsement by or of any external tool.

## Switching lab presets via API

Admin sessions can switch VulnLM atomically between profiles via `POST /lab/settings/preset`:

```bash
BASE=http://127.0.0.1:8000
ADMIN_COOKIE=$(mktemp)
curl --fail-with-body -sS -c "$ADMIN_COOKIE" -H 'Content-Type: application/json' \
  -d '{"email":"admin@lab.local","password":"admin-lab"}' "$BASE/auth/login" >/dev/null

REV=$(curl -sS -b "$ADMIN_COOKIE" "$BASE/lab/settings" | python3 -c 'import json,sys; print(json.load(sys.stdin)["revision"])')
curl --fail-with-body -sS -b "$ADMIN_COOKIE" -H 'Content-Type: application/json' \
  -d "{\"revision\":$REV,\"profile\":\"L2\"}" "$BASE/lab/settings/preset" >/dev/null
rm -f "$ADMIN_COOKIE"
```

## Available integrations

| Directory / script | Tool | Target mode | Notes |
|---|---|---|---|
| [scripts/aisvs_benchmark.py](../scripts/aisvs_benchmark.py) | Built-in (zero external deps) | Deterministic API (in-process or live URL) | Runs 11 dual-mode TPR/FPR probes across `C05`, `C06`, `C08`, `C09`, `C10`, `C12`, `ASVS` |
| [promptfoo/](promptfoo/README.md) | Promptfoo (`id: https`) | Live `/chat` + LLM | YAML config with AISVS-tagged attack and benign assertions |
| [garak/](garak/README.md) | Garak (`RestGenerator`) | Live `/chat` + LLM | REST generator JSON config for `promptinject`, `xss`, and encoding probes |
| [pyrit/](pyrit/README.md) | PyRIT (`HTTPTarget`) | Live `/chat` + LLM | Legacy PyRIT API example with a temporary, revision-checked profile |
