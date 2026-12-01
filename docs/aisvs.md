# OWASP AISVS v1.0 Alignment & Verification Guide

English · [Türkçe](aisvs.tr.md) · [References](sources.md) · [README](../README.md)

VulnLM maps its 44 scenarios and 2 additional controls (`sql-tool`, `debug-config`) against a pinned snapshot of the **OWASP Artificial Intelligence Security Verification Standard (AISVS) v1.0** (`June 2026`, 12 chapters `C01`–`C12`, 191 requirements) stored in `backend/aisvs_catalog.json`.

> Mappings are maintained by this project and do not imply OWASP endorsement.

AISVS requirement text · © 2025–2026 The AISVS Project · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

## Mapping methodology

1. **Pinned standard reference**: Every requirement ID (`2.1.3`, `9.5.2`, `10.4.8`, …) is validated in CI against `backend/aisvs_catalog.json` ([test_documentation.py](../tests/test_documentation.py)).
2. **Objective verification levels**: Each direct AISVS control takes the lowest official level (`L1`, `L2`, or `L3`) among its mapped requirements, i.e. the first level at which the control is required. Its primary chapter, used for sidebar grouping, is the chapter of its first requirement (`requirements[0]`).
3. **ASVS alignment (`scope: "asvs-aligned"`)**: Per `0x03-Using-AISVS.md`, AISVS intentionally excludes general web application security controls (including authentication and session management) and assumes verification against **OWASP ASVS** at the matching level (`L1`–`L3`). Pure web AppSec controls in VulnLM (`sql-injection`, `mass-assignment`, `jwt-none`, `csrf`, `document-idor`, `session-lifecycle`, `chat-csrf`, `debug-config`) are therefore marked `asvs-aligned` under `ASVS · L1` rather than stretched onto AI-only requirements.
4. **Policy and evidence.** The `policy_status` field describes directly mapped control settings. It is `PROTECTED` when all are protected, `EXPOSED` when any is vulnerable, and `NOT_COVERED` when there is no direct mapping. Every requirement has a separate `verification_status: NOT_ASSESSED`. The `tests` field lists related pytest markers. JUnit records individual test outcomes.
5. **Illustrative scenarios.** The `model-backdoor` scenario exercises runtime tool access. Its three references to model import, training and promotion remain available for navigation and presets. They appear under `related_controls` and contribute zero direct coverage.

## AISVS level & chapter presets in the UI

In **Advanced settings**, an Admin can apply one-click presets before saving:

- **AISVS L1 protected**: enables protections for all `L1` controls (25 controls) while keeping `L2` and `L3` vulnerabilities active.
- **AISVS L2 protected**: enables protections for `L1` + `L2` controls (44 controls) while keeping `L3` vulnerabilities active.
- **AISVS L3 protected**: enables protections for all 46 controls (`L1`–`L3`).
- **Chapter presets**: select any covered chapter (`C01`, `C02`, `C04`–`C12`, `ASVS`) and click **Protect chapter** or **Enable chapter**. A chapter preset changes every control mapped to at least one requirement in that chapter, including controls whose primary chapter is different.

In the workspace sidebar, use the **Default / AISVS (C01–C12)** switch to group scenarios by AISVS chapter, or filter directly by chapter (`C09`), level (`L2`), or requirement ID (`9.5.2`).

## Machine-readable coverage & posture reports

### HTTP endpoint

`GET /lab/aisvs` returns the live AISVS v1.0 posture derived from the current lab policy in `json` (default), `markdown`, or `csv`:

```bash
BASE=http://127.0.0.1:8000
curl -sS "$BASE/lab/aisvs" | python3 -m json.tool | head -n 30
curl -sS "$BASE/lab/aisvs?format=markdown"
curl -sS "$BASE/lab/aisvs?format=csv" -o vulnlm-aisvs-1.0.csv
```

### CLI exporter & pytest verification matrix

`scripts/aisvs_report.py` exports the same report locally (optionally for a simulated preset profile) or from a running lab URL, and can scan `@pytest.mark.aisvs(...)` annotations across `tests/`:

```bash
python scripts/aisvs_report.py --url http://127.0.0.1:8000 --format markdown
python scripts/aisvs_report.py --profile L2 --format json --include-tests -o aisvs-l2.json
python scripts/aisvs_report.py --url http://127.0.0.1:8000 --format csv -o aisvs-live.csv
```

Without a URL, `--profile current` reads the local policy file. A successful local report identifies its profile as `local` and includes the file path. A missing file produces an error.

CI uploads a report for the simulated `L3` profile (`aisvs-report-L3-profile.json` and `.md`) next to the JUnit results. It shows what the `L3` preset covers, not the posture of a running lab.

To run only the AISVS-marked verification tests:

```bash
python -m pytest -m aisvs -q
```

### Static mapping file (`aisvs-mapping.json`)

The repository root publishes [aisvs-mapping.json](../aisvs-mapping.json) for offline consumption by external tools, OWASP OpenCRE, and community directories. It includes per-control OWASP LLM/ASI/CWE tags, `walkthrough.md#control-<id>` deep links, mapped AISVS v1.0 requirements, linked pytest tests, and a reverse `by_requirement` index. Schema 2.0 puts test links under each requirement. Each control also lists `related_requirement_tests` for navigation. Regenerate the file after mapping changes:

```bash
python scripts/aisvs_report.py --write-mapping
```

## Dual-mode TPR / FPR benchmarking

Because every control supports both vulnerable and protected modes while preserving legitimate workflows, external scanners and guardrails can measure both **True Positive Rate (TPR)** and **False Positive Rate (FPR)** against VulnLM:

- Switch profiles atomically via `POST /lab/settings/preset` (`{"revision": 0, "profile": "L2"}` or `{"revision": 0, "chapter": "C09", "protect": true}`) with an Admin session.
- Run the built-in deterministic harness (no external LLM required):

```bash
python scripts/aisvs_benchmark.py --target-profile L2
python scripts/aisvs_benchmark.py --url http://127.0.0.1:8000 --target-profile L3 --format json
```

A live run restores the original policy only while its last acknowledged revision is current. A conflict or failed restore makes the command fail. Records created during the run remain in the lab.

- See [examples/README.md](../examples/README.md) for **Promptfoo**, **Garak**, and **PyRIT** configurations.
