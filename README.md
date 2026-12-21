# RepoShift

### Would you ship an upgrade that passes every status check and charges a customer $5 too much?

A cart reaches the $30 discount threshold. Yesterday it cost $29 after shipping. Today it costs $34. Every request still returns **200 OK**. The response still contains a number called `total`.

**RepoShift is an installable Python CLI for checking API behavior across upgrades.** Save two stable sets of replies from your existing tests. Check every proposed change against them. Get a case name, the field that changed and an exit code your CI job can enforce.

[Add to pytest](docs/pytest-integration.md) | [Use JSON files](docs/using-reposhift.md) | [Watch the migration](#watch-the-checkout-recover) | [Judge guide](docs/judge-guide.md) | [Verified build](https://github.com/chinmaykapkar/reposhift/actions/runs/50853042387)

## Can an upgrade pass every status check and break a client?

[Open the three-minute tour locally](docs/inventory.html) after cloning. [Read the benchmark](docs/inventory.md) or [inspect the CI run](https://github.com/chinmaykapkar/reposhift/actions/runs/50853042387).

**8 routes → 15 status matches → 1 broken JSON response → 1 repair → 15 verified matches.**

The inventory example reserves three of eight units, rejects a second reservation for six, and proves that five remain. Try the preview without starting Docker.

```sh
uv run --locked reposhift migrate fixtures/inventory --goal flask-to-fastapi --plan
```

## Already using pytest?

Keep the HTTP assertion you already have. Add the fixture and tell it which response to check.

```diff
-def test_team(client):
+def test_team(client, reposhift):
     reply = client.get("/plans/team")
     assert reply.status_code == 200
+    reposhift("team", reply)
```

After installing the wheel, run `reposhift init` in the project. It adds the [Codex skill](.agents/skills/reposhift/SKILL.md) and a local ignore rule for captures. Load the plugin explicitly with `-p reposhift.pytest_plugin` or register it in the root conftest.py. Save two trusted runs once. Then check responses in memory on each proposed change.

```sh
python -m pytest -p reposhift.pytest_plugin --reposhift-check .reposhift/approved.json
```

**What this catches.** Our [subscription example](examples/subscription/test_plans.py) moved from a Flask test client to a FastAPI test client. Identical behavior passed. When the team plan dropped from five seats to three, both HTTP assertions still passed. RepoShift identified `team /body/limits/seats value` and failed the comparison. This is a controlled example using real test clients.

[Install and capture your first baseline](docs/pytest-integration.md) | [See the verified run](https://github.com/chinmaykapkar/reposhift/actions/runs/50668000569)

In an initialized Codex project, try this prompt after creating the reference.

> $reposhift Check the candidate against .reposhift/approved.json. Explain changed fields and missing cases. Keep the baseline and existing assertions intact.

## Try the price regression in three commands

From this checkout with uv and Python 3.12. On Windows in the prepared workspace use `.\dev.cmd` in place of `uv`.

```sh
uv run --locked reposhift freeze examples/checkout/old-a.json examples/checkout/old-b.json --out runs/approved.json
uv run --locked reposhift check runs/approved.json examples/checkout/old-b.json
uv run --locked reposhift check runs/approved.json examples/checkout/new.json
```

The second command passes. The third intentionally exits 1. The baseline is write-once, so reuse it for later checks.

```text
DRIFT | 2/3 cases matched
discount-threshold  /body/total  value
```

The regular cart and shipping still match. The discount case needs a decision. **RepoShift flags the change and leaves the pricing policy to you.** This example uses synthetic JSON and requires no Docker or API key.

## Why use this if AI can write a smoke test?

It can. If you already know the bug, ask for a focused assertion and keep it. For an old service with sparse tests, the hard part is deciding what to check before you know what will break.

We [ran four checks](tools/compare_checks.py) against six seeded changes in the same three cases. Run `uv run --locked python tools/compare_checks.py` to reproduce the result.

| Check | Changes flagged | What it missed |
| --- | ---: | --- |
| HTTP 200 on every request | 1/6 | Five successful responses with changed data |
| HTTP 200 plus the discount total | 4/6 | Currency and shipping changes |
| Full response equality | 6/6 | None in this example |
| RepoShift | 6/6 | None in this example |

All accepted a control with reordered object keys. This small experiment compares assertions, not AI models. Good snapshot tests are a valid alternative. RepoShift packages the repeated work of confirming stable captures, checking for dropped cases, identifying fields and producing a consistent CI result. A difference can be intentional.

## What happened on two open-source upgrades?

We ran RepoShift against released HTTPBin and Datasette packages. All **36 unchanged comparisons** matched. Across 12 upgrade cases, the only alert was Datasette reporting its new version number. That was a real field change and an unnecessary review for our sample storefront.

| Upgrade | Exact matches | Review needed |
| --- | ---: | --- |
| HTTPBin 0.10.3 to 0.10.4 | 6/6 | None |
| Datasette 0.65.6 to 0.65.7 | 5/6 | One compatible metadata change |

Each parameterized test needed one fixture argument and one recording call. Writing the probes and resolving a legacy dependency took additional work. We tested the comparison workflow on these projects. The automatic source rewrite remains limited to reviewed examples.

[Read the measurements, controls and limitations](docs/release-validation.md) | [Inspect the hosted run](https://github.com/chinmaykapkar/reposhift/actions/runs/50668000569)

**Can it migrate someone else's code?** We tried [Docker's nine-line Flask app](fixtures/awesome_compose). The first rewrite failed at startup code. After two engine changes, RepoShift preserved the HTML greeting and started the patched FastAPI server on port 8000. [See the intervention counts and try the independent developer trial](docs/compose-benchmark.md).

## When should an upgrade fix itself?

**A changed price needs human judgment. A misplaced status code can be mechanically repaired.** Here is a second, real Docker example with the same $29 cart. During a Flask-to-FastAPI migration the quote is correct but the client loses access to it.

![A $29 receipt becomes unreadable after a framework upgrade. A verified repair restores the total.](docs/checkout.svg)

| What ships | What it can do today |
| --- | --- |
| **Python 3.12 wheel** | Run `freeze` and `check` on your own sanitized JSON captures from any framework. Run `analyze` on local Flask source. |
| **Optional pytest plugin and Codex skill** | Record existing JSON responses, compare against a trusted baseline and guide a review. |
| **Source checkout and Docker** | Characterize reviewed samples, migrate greeting and checkout, repair one proven tuple pattern, export a patch and rerun generated tests. |
| **Offline dashboard** | Walk through the checkout recovery and match a completed checkout report. The CLI performs execution. |


## Watch the checkout recover

Build a single offline HTML file with **no Docker or API key required** for the walkthrough.

    uv run --locked python tools/build_dashboard.py

Open **build/dashboard.html** in a browser and press **Play walkthrough**. Pause on step 4. The customer loses the total even though the server returns 200. Select shipping to see the unaffected request. Choose **Show repair**, then **Verify patch** and **View patch** to inspect the exact change.

![RepoShift dashboard showing the missing checkout total while shipping still passes](docs/dashboard.png)

The walkthrough illustrates a reviewed run. It does not execute a repository in your browser. After the [Docker demo](#run-the-docker-demo), choose **Open report** and select runs/checkout/report.json. The dashboard compares the completed checkout trace and code hashes with the example. Other scenarios and incomplete reports are rejected. This consistency check does not authenticate the report. File contents stay in your browser.

## The bug your smoke test misses

A customer buys two $15 notebooks. A $5 discount and $4 shipping make the final bill **$29**. The checkout screen reads `reply.total` to show the amount due.

One line of Python changes meaning across frameworks.

```python
return quote, 200
```

Flask sends the quote as JSON and uses 200 as the HTTP status. In the first FastAPI rewrite, both values land in a JSON list. The math is right. The server is healthy. **The checkout screen can no longer find the total.**

This happened in the [working example](fixtures/flask_checkout/app.py). You can inspect the [test that caught it](tests/e2e/test_migrate.py) and the [repair rule](src/reposhift/repair.py).

## What if your old API could write its own regression test?

RepoShift asks the original app what it does before editing a copy. That gives you a way to test the upgrade even if nobody wrote down the expected response.

| Step | What RepoShift does | What you learn |
| --- | --- | --- |
| **1 &middot; Record** | Calls checkout and shipping twice in fresh Flask containers. Saves the replies and replays them once. | Are the answers stable enough to trust? |
| **2 &middot; Migrate** | Rewrites a copy for FastAPI and sends both requests again. | Exactly which response changed? |
| **3 &middot; Repair** | Checks the old reply, the new reply and the handler code before applying a narrow fix. | Can this difference be explained without changing business logic? |
| **4 &middot; Verify** | Reruns both requests, applies the patch to a fresh copy and tests again. | Does the patch you will review actually work? |

### The fix you would review

```diff
-@app.get("/checkout/{cart_id}")
+@app.get("/checkout/{cart_id}", status_code=200)
 def checkout(cart_id: int):
     # Pricing, discount and shipping calculations stay the same.
-    return quote, 200
+    return quote
```

The repair moves the status code back into HTTP. It never hardcodes $29. If the total itself changes, this rule refuses to guess.

### The result, measured in Docker

| [Verified run](https://github.com/chinmaykapkar/reposhift/actions/runs/50661624576) | Checkout | Shipping | Matches |
| --- | --- | --- | --- |
| First FastAPI rewrite | List instead of object | Unchanged | **1/2** |
| After one automatic repair | $29 at `reply.total` | Unchanged | **2/2** |
| Fresh copy with exported patch | $29 at `reply.total` | Unchanged | **2/2** |

The comparison checks the full JSON response, status, media type and selected headers. The graphic abbreviates the receipt. The original code and expected answers stay untouched.

**You leave with** a reviewable [Git patch](#run-the-docker-demo), a pytest regression test and a report showing the failure and every retry. Nothing is applied to your checkout.

## Try it locally

### Explore without Docker

From a fresh clone with [uv](https://docs.astral.sh/uv/) available, run the following from the repository root.

```sh
uv sync --locked --python 3.12
uv run --locked reposhift analyze fixtures/flask_checkout
uv run --locked pytest -q tests/unit
```

Look for two GET routes and a `candidate` result. Try `fixtures/flask_blocked` next to see why a mixed GET/POST route needs review. Analysis reads Python source without importing the application.

**Prefer a smaller example?** Run `uv run --locked python tools/build_demo.py` and open `dist/index.html`. The offline greeting example lets you simulate a renamed field. The checkout demonstration below uses real containers.

## Run the Docker demo

Use an authorized Linux Docker engine. Build the two isolated images from the repository root. These commands use Bash. The controller does not need Flask, FastAPI or an API key.

```bash
docker build -t reposhift-flask:local sandbox
docker build -f sandbox/FastAPI.Dockerfile -t reposhift-fastapi:local sandbox
export REPOSHIFT_IMAGE=$(docker image inspect reposhift-flask:local --format '{{.Id}}')
export REPOSHIFT_TARGET_IMAGE=$(docker image inspect reposhift-fastapi:local --format '{{.Id}}')

uv run --locked reposhift migrate fixtures/flask_checkout --goal flask-to-fastapi --out runs/checkout
uv run --locked pytest -q runs/checkout/tests
```

Use a new output directory each time. Open `runs/checkout/report.md` first. Inspect `migration.patch` beside `staged/app.py` and `patched/app.py`. Keep the generated tests, baseline, report and patched folder together. Replay requires the same controller and image IDs.

<details>
<summary><b>Windows workspace setup and verification commands</b></summary>

Place the official Windows x64 uv.exe in `.local/bin` and create `.local/tmp`. Use the launcher to keep tools and caches within the workspace. On the restricted Windows workspace, use private Actions for Docker unless engine storage is authorized.

```powershell
.\dev.cmd python install 3.12 --no-bin
.\dev.cmd sync --locked
.\dev.cmd run --locked reposhift analyze fixtures/flask_checkout
.\dev.cmd run --locked pytest -q tests/unit
.\dev.cmd run --locked ruff check src tests fixtures tools sandbox
.\dev.cmd run --locked ruff format --check src tests fixtures tools sandbox
```

After building both images on an approved engine, use PowerShell to select the immutable IDs.

```powershell
$env:REPOSHIFT_IMAGE = docker image inspect reposhift-flask:local --format '{{.Id}}'
$env:REPOSHIFT_TARGET_IMAGE = docker image inspect reposhift-fastapi:local --format '{{.Id}}'
.\dev.cmd run --locked reposhift characterize fixtures/flask_demo --image $env:REPOSHIFT_IMAGE --out runs/demo
.\dev.cmd run --locked reposhift migrate fixtures/flask_checkout --goal flask-to-fastapi --out runs/checkout
.\dev.cmd run --locked pytest -q tests/integration tests/e2e runs/checkout/tests
```

</details>

## Where it stops

- **Static inspection** maps local imports, cycles and Flask routes. Dynamic registration, database access, sessions and blueprints need review.
- **Application execution** is restricted to reviewed fixtures including one two-module SQLite scenario. Greeting, checkout and the pinned Docker Awesome Compose Flask app migrate. An unstable UUID example stops before rewriting. Arbitrary production apps are outside the current demo.
- **Repair** is deterministic and handles one observed response pattern. Unknown changes, a repeated failure, lack of progress or three repairs stop the loop. A matching sample cannot prove every input works.
- **Migration exit codes** are `0` for verified patch replay, `1` for unresolved drift and `2` for an incomplete or blocked run. Keep raw run files private.

## Fork it and teach it one more rule

Have a framework quirk that broke your migration? Turn it into a small synthetic example.

1. Fork the repo and add a failing test beside [the repair tests](tests/unit/test_repair.py). Include a similar case where the engine must refuse the edit.
2. Implement the smallest safe change in [repair.py](src/reposhift/repair.py). Keep the saved response fixed.
3. Follow the [review and isolation guide](AGENTS.md) before enabling a new fixture. Show the failing comparison and the successful replay in your pull request.

If this catches a migration risk you recognize, **star RepoShift** and share the smallest example you wish your team had tested.

[Architecture and guardrails](AGENTS.md) &middot; [How Codex helped](CODEX_EVIDENCE_PACK.md) &middot; [Engineering log](EVIDENCE_PACK.md) &middot; [CI workflow](.github/workflows/deploy.yml)

## License and data

Original RepoShift code uses the [MIT license](LICENSE). The [Docker sample](fixtures/awesome_compose/README.md) retains its upstream CC0 terms. See [private data handling](SECURITY.md).
