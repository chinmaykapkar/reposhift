# Add RepoShift to a pytest project

Keep your existing client, test setup and assertions. RepoShift inspects responses your tests already obtained. It makes no additional HTTP requests. Probe stable synthetic JSON only. The example below uses a subscription service where a 200 response can silently cut a team plan from five seats to three.

## 1. Install the tool into your test environment

Use Python 3.12 and an existing pytest installation. From the RepoShift source directory, build the wheel with `uv build --wheel --out-dir build/phase9` or use the supplied private wheel. Place it in the consumer project's local vendor directory. In the consumer's activated test environment run the following.

```sh
python -m pip install vendor/reposhift-0.2.0-py3-none-any.whl
reposhift init --dry-run
reposhift init
```

The wheel is a local distribution. No public package release is assumed. Use your normal project lock process to pin the wheel and dependencies. The CLI and pytest must use the same environment.

The initializer writes two files, relative to the current directory.

| File | Purpose |
| --- | --- |
| `.agents/skills/reposhift/SKILL.md` | Repository-scoped Codex instructions for comparing API behavior |
| `.reposhift/.gitignore` | Ignores local captures in this directory |

Re-running init preserves identical files and stops on conflicts. It leaves global settings, test configuration and application files alone. Check `git check-ignore .reposhift/old-a.json` before capturing. Previously tracked files remain tracked.

## 2. Keep the assertion. Add a recording call.

Use the fixture in a trusted test. Supply a different short label for every parameterized example.

```python
def test_team_plan(client, reposhift):
    reply = client.get("/plans/team")
    assert reply.status_code == 200
    reposhift("team", reply)
```

Load the fixture explicitly with `-p reposhift.pytest_plugin` as shown below. If this test also runs through ordinary pytest commands, register `pytest_plugins = ["reposhift.pytest_plugin"]` in the root conftest.py, merging with any existing list. Use one registration method consistently. With the plugin loaded and neither option present, the recording call does nothing. No global pytest entry point is installed.

Supported clients expose status_code, headers and a byte body via get_data() or content. The integration records status, JSON body and media type, dropping media parameters. It ignores cookies, request details and other headers. It does **not** filter the body. Keep credentials and personal data out of fixtures, labels and JSON keys. A private capture still contains full JSON responses.

## 3. Establish a trusted reference

On the original version run the same selected tests twice with fresh state. Replace tests/test_plans.py with your test selection.

```sh
python -m pytest -p reposhift.pytest_plugin tests/test_plans.py --reposhift-out .reposhift/old-a.json
python -m pytest -p reposhift.pytest_plugin tests/test_plans.py --reposhift-out .reposhift/old-b.json
reposhift freeze .reposhift/old-a.json .reposhift/old-b.json --out .reposhift/approved.json
```

Each output needs a new file name. Review the result and keep the approved baseline in protected storage separate from the proposed code. Restore it as a regular file under the working directory before the candidate job. Never regenerate it on the candidate.

## 4. Add one candidate check to CI

```sh
python -m pytest -p reposhift.pytest_plugin tests/test_plans.py --reposhift-check .reposhift/approved.json
```

Keep the exit code. A changed seat count produces this diagnostic even when the existing HTTP status assertion passes.

```text
RepoShift | drift 0/1
RepoShift | team /body/limits/seats value
```

The one-case example above illustrates the output. The [container exercise](../examples/subscription/test_plans.py) checks both solo and team plans, so one of its two cases still matches. The candidate stays in memory. This command never writes a replacement baseline.

| Result | Meaning |
| --- | --- |
| 0 | Selected tests and all recorded cases passed |
| 1 | Test failure or a changed response. Check the pytest log for the distinction |
| 2 | Blocked comparison, interrupted pytest, missing or extra cases |
| Other nonzero | Incomplete run or pytest usage error. Never treat it as a pass |

Use a serial selection. Failed tests, skipped cases, duplicated labels, missing responses, collection-only mode and parallel workers cannot establish an approved run. Choose labels that describe the input, not just the endpoint. Use stable clocks and synthetic values. Identical files alone cannot prove independent runs or that all important cases were covered. For non-pytest projects use [JSON comparison](using-reposhift.md).

## 5. Ask Codex to review an upgrade

Open the initialized repository in Codex. Follow the [official repository skill instructions](https://developers.openai.com/codex/skills/). If the skill is absent from an existing session, reopen the project and check skill availability. Try this prompt with your own trusted test paths.

> $reposhift Compare tests/test_plans.py with .reposhift/approved.json. Keep the original assertions. Explain which client behavior changed and flag missing cases. Do not update the baseline or expose response values.

The skill guides the agent. The installed CLI and pytest plugin compute the comparison. Neither needs a model or network connection for that check. Codex session data policies still apply when using an assistant.

## Evidence and boundaries

The [workflow](../.github/workflows/deploy.yml) builds the wheel and tests it in a locked, offline consumer container with Flask and FastAPI test clients. The [exercise script](../examples/subscription/run.sh) accepts an equivalent implementation and expects a precisely identified failure for a three-seat regression. Only this controlled test expects an intentional failure. A real candidate CI step must propagate the failure.

The new integration is exercised against real frameworks in a synthetic consumer. It has not been validated by independent teams or tested against arbitrary production services.
