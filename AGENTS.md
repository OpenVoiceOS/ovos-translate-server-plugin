# AGENTS.md

This repository holds the OVOS client plugins for [ovos-translate-server](https://github.com/OpenVoiceOS/ovos-translate-server). One plugin translates text and one detects its language.

## Map

| Path | Content |
| :--- | :--- |
| `ovos_translate_server_plugin/__init__.py` | All the code: both classes, the server lists, failover and errors |
| `ovos_translate_server_plugin/version.py` | Version block that the release workflows write |
| `pyproject.toml` | Metadata, dependencies and the two entry points |
| `test/test_plugin.py` | Calls, server lists |
| `test/test_timeout_failover.py` | `timeout` key, failover on a timeout or a 5xx reply |
| `test/test_client_errors.py` | 400 and 422 errors, failover on 404 |
| `test/test_reply_shapes.py` | Plain-text and JSON replies, the URL of the translation request |
| `docs/` | User documentation and `check_examples.py` |

## Setup, test and lint

```bash
uv venv
uv pip install --python .venv/bin/python --prerelease=allow -e . pytest
.venv/bin/pytest test/
uvx ruff@0.15.22 check .
python3 docs/check_examples.py
```

- `.github/workflows/build-tests.yml` builds the package, installs it and runs `pytest test/`.
- `.github/workflows/coverage.yml` runs the tests with coverage of `ovos_translate_server_plugin`.
- `.github/workflows/lint.yml` runs `ruff check` and `actionlint`. Only an `actionlint` finding fails the job.
- The shared workflows of `OpenVoiceOS/gh-automations` set the tool versions.
- `docs/check_examples.py` compares the docs with the source. No workflow runs it.

## Rules

- Do not edit `version.py`. `release_workflow.yml` and `publish_stable.yml` write it. `repo-health.yml` checks it.
- Keep both `opm.*` entry points discoverable. `opm-check.yml` checks them.
- A dependency must pass the license check of `license_check.yml`.
- A 400 or 422 reply raises the server error and no other server gets the request (`test_client_errors.py`).
- A 404 reply, a 5xx reply and a timeout go to the next server (`test_client_errors.py`, `test_timeout_failover.py`).
- The body of a failed detection reply is never the source language (`test_client_errors.py`).
- A plain-text reply stays as it is, also when it looks like JSON (`test_reply_shapes.py`).
- The tests patch `requests.get`. Keep the requests on `requests.get`, or change the tests.
