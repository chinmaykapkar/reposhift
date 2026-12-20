# RepoShift

### Upgrade a Flask API without losing the behavior your users depend on.

[See the repair run](https://github.com/chinmaykapkar/reposhift/actions/runs/50661624576) &nbsp; &middot; &nbsp; [Watch the walkthrough](#watch-the-checkout-recover) &nbsp; &middot; &nbsp; [Build a rule](#fork-it-and-teach-it-one-more-rule) &nbsp; &middot; &nbsp; [Codex evidence](CODEX_EVIDENCE_PACK.md)

Your team wants to move an old checkout service to FastAPI. The developer who wrote it has left. The only test checks whether the server returns **200 OK**.

Would you ship the upgrade?

![Two notebooks cost $29 after discount and shipping. A FastAPI rewrite hides the total in a list. RepoShift restores the object the checkout expects.](docs/checkout.svg)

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
- **Execution** is restricted to reviewed single-file fixtures. Greeting and checkout migrate. An unstable UUID example stops before rewriting. Arbitrary production apps are outside the current demo.
- **Repair** is deterministic and handles one observed response pattern. Unknown changes, a repeated failure, lack of progress or three repairs stop the loop. A matching sample cannot prove every input works.
- **Migration exit codes** are `0` for verified patch replay, `1` for unresolved drift and `2` for an incomplete or blocked run. Keep raw run files private.

## Fork it and teach it one more rule

Have a framework quirk that broke your migration? Turn it into a small synthetic example.

1. Fork the repo and add a failing test beside [the repair tests](tests/unit/test_repair.py). Include a similar case where the engine must refuse the edit.
2. Implement the smallest safe change in [repair.py](src/reposhift/repair.py). Keep the saved response fixed.
3. Follow the [review and isolation guide](AGENTS.md) before enabling a new fixture. Show the failing comparison and the successful replay in your pull request.

If this catches a migration risk you recognize, **star RepoShift** and share the smallest example you wish your team had tested.

[Architecture and guardrails](AGENTS.md) &middot; [How Codex helped](CODEX_EVIDENCE_PACK.md) &middot; [Engineering log](EVIDENCE_PACK.md) &middot; [CI workflow](.github/workflows/deploy.yml)
