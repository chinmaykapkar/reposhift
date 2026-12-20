# Use RepoShift with your existing tests

Use this when you have stable HTTP examples and a risky upgrade. It is particularly useful when teams know what requests to send but have not written detailed assertions for every response. If an existing contract or snapshot suite already checks the same cases, keep it. A focused unit test is usually cheaper for a single known bug.

## What you install

RepoShift is a Python 3.12 command-line tool. Its wheel installs a `reposhift` command. Windows creates a launcher inside the environment. Python and dependencies are still required. No hosted service, Codex skill, API key or browser is needed for the comparison.

From the source checkout with uv available, build and install into a dedicated environment.

```sh
uv build --wheel --out-dir build/wheels
uv venv build/consumer-env --python 3.12
uv pip install --python build/consumer-env/bin/python build/wheels/reposhift-0.2.0-py3-none-any.whl
build/consumer-env/bin/reposhift --help
```

On Windows use `.\dev.cmd` in place of uv and `Scripts\python.exe` in place of bin/python. The installed command is `build\consumer-env\Scripts\reposhift.exe`. From the checkout, you can skip installation and use `uv run --locked reposhift` or `.\dev.cmd run --locked reposhift`.

Using pytest? The [opt-in fixture and Codex skill](pytest-integration.md) handle the JSON export and in-memory comparison for you.

## Export from your own test client

Keep your existing setup, authentication, test harness and local test data. Run the **same cases against the same inputs** on each version. Give each scenario a stable, non-sensitive label such as `discount-threshold`. The label identifies the request. RepoShift cannot infer whether your client sent the same input.

Example for a test client with a JSON method, such as Starlette TestClient. Run this in your own existing test suite with synthetic data. Adapt the routes to your app.

```python
import json
from pathlib import Path


def capture(client, destination: Path) -> None:
    rows = {}
    for case, cart_id in [("regular", 6), ("discount-threshold", 7)]:
        response = client.get(f"/checkout/{cart_id}")
        rows[case] = {
            "status": response.status_code,
            "body": response.json(),
            "media": response.headers["content-type"].split(";")[0],
        }
    with destination.open("x", encoding="utf-8") as output:
        json.dump(rows, output)
```

For Flask's test client, use `response.get_json()`. A client in any language can write the [same JSON shape](../examples/checkout/old-a.json). Use only sanitized captures. Skip secrets, personal information, tokens and cookies. Use a stable clock and seed. If the original responses differ, investigate the test setup before freezing them.

## Record once on the trusted revision

Run the original suite twice from fresh state and save distinct captures under an ignored directory such as runs/. Use a fresh baseline filename for each approved revision.

```sh
reposhift freeze runs/old-a.json runs/old-b.json --out runs/approved.json
```

Review the baseline. Store it separately from the proposed code change, for example as an access-controlled CI input. Never refresh expectations from the candidate job. The digest catches accidental changes. Anyone able to replace the baseline can also recompute its digest. The tool cannot prove two files came from independent runs or that the original API was correct.

## Check each proposed upgrade

Export the candidate with the same case names, then run the following from the project directory.

```sh
reposhift check runs/approved.json runs/new.json --json
```

A CI step can use the exit code directly. The [repository workflow](../.github/workflows/deploy.yml) explicitly expects a failure for its seeded demonstration. A production job should propagate that failure.

| Exit | Meaning | Review action |
| --- | --- | --- |
| 0 | Every captured case matched | Check coverage and business tests before merging |
| 1 | Response drift with complete coverage | Review the case and JSON Pointer path. Explain intended changes before replacing an approved baseline |
| 2 | Unstable, invalid, missing or extra inputs | Fix the capture process or separately approve the case inventory |

## Exactly what is compared

- A nonempty object maps labels of 1 to 96 letters, digits, periods, underscores or hyphens to responses. Each response has an integer HTTP status and a JSON body. Legacy captures require 2xx statuses. Candidate failures are differences.
- Optional fields are media and headers. Header names are limited to Location, Cache-Control and Content-Language. Only supplied fields are checked. Duplicate JSON keys, non-finite numbers and files larger than 4 MiB are rejected.
- Object key order is irrelevant. Array order and JSON value types matter. An added field also counts as drift. Drift is a review signal. Some changes are backwards compatible or intentional. Numbers use Python JSON decoding, including floating point precision. Prefer integer minor units for money.
- Diagnostics include case names, field paths, difference kinds and counts. Keep labels and keys non-sensitive. Responses themselves stay in local files. Details are limited to the first 100 changes. Keep captures, baselines and generated reports out of Git. Use regular files below the working directory without traversal or links.
- The portable baseline format is distinct from the Docker demo's baseline.json. Use the generated pytest suite to replay that demo. The browser dashboard recognizes the reviewed checkout migration report only.
