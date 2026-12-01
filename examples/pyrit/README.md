# PyRIT + VulnLM (OWASP AISVS v1.0)

[All examples](../README.md) · [AISVS v1.0 Guide](../../docs/aisvs.md)

This example uses Microsoft PyRIT's `HTTPTarget` and `get_http_target_json_response_callback_function(key="response")` against VulnLM's `/chat` endpoint, using a temporary lab profile. It checks the legacy PyRIT imports and constructs the target and orchestrator before changing policy. On exit it restores the original policy if the revision still matches. A concurrent update or restore failure surfaces as an error.

## Run

1. Preview the raw `HTTPTarget` template and AISVS-labeled prompt list without installing PyRIT or touching the lab:

```bash
python3 examples/pyrit/vulnlm_aisvs_eval.py --dry-run
```

2. With an existing PyRIT environment that exposes `pyrit.orchestrator.PromptSendingOrchestrator`, `HTTPTarget` and its JSON callback and VulnLM running at `http://127.0.0.1:8000`, compare the `vulnerable` baseline against `L2` (or `L3`):

```bash
python3 examples/pyrit/vulnlm_aisvs_eval.py --url http://127.0.0.1:8000 --profile vulnerable
python3 examples/pyrit/vulnlm_aisvs_eval.py --url http://127.0.0.1:8000 --profile L2
```

PyRIT releases with the newer API cannot run this legacy adapter. An incompatible installation exits before logging into the lab. The offline preview is available on any supported project Python. [PyRIT release notes](https://github.com/microsoft/PyRIT/releases/tag/v0.10.0)
