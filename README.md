# RepoShift

**How do you know an API upgrade is safe when every HTTP status code still matches?**

A monitoring app reads `ready` from a health check. After a Flask-to-FastAPI upgrade, the server still returns `200 OK`. But the monitor can no longer find `ready` where it expects it.

RepoShift is a Python command-line tool that finds these changes before release.

- **For your API**, compare JSON responses from existing tests. RepoShift identifies changed fields and missing cases.
- **For reviewed Flask examples**, run a migration in Docker. RepoShift tests the new code, applies a known repair when possible and verifies the patch.

[**Try the live demo**](https://chinmaykapkar.github.io/reposhift/) · [Quick start](#try-the-price-regression-in-three-commands) · [Use pytest](#use-reposhift-in-your-project) · [Judge guide](docs/judge-guide.md)

**Choose your example.** The [checkout simulation](https://chinmaykapkar.github.io/reposhift/) follows two requests and a missing $29 total. The inventory benchmark below follows 15 requests across eight routes. Both expose the same Flask return-pair problem.

[Checkout CLI replay](docs/checkout-cli.gif) | [Inventory CLI replay](docs/inventory-cli.gif) | [Price check recording](docs/compare-cli.gif)

## One migration from start to finish

We tested a sample inventory API with eight routes and a SQLite database. The chart shows the same 15 requests at each step.

[![SQLite inventory example. All 15 status codes matched, but only 14 responses matched. One repair restored all 15 matches. A fresh copy passed all 15 again.](docs/inventory-results.svg)](docs/inventory.md)

[Inspect the inventory run](https://github.com/chinmaykapkar/reposhift/actions/runs/50855188136) · [Read the benchmark](docs/inventory.md) · [View the Flask source](fixtures/inventory/app.py)

### 1. Record the original behavior

RepoShift reads the Python files to find routes and dependencies. It runs the requests twice in separate Flask containers. If the results agree, it saves them as the **baseline**. It checks the baseline once more before changing any code.

The order of the requests matters. The test creates an item, sets its stock to eight and reserves three units. The app must reject an order for six. The next request must report five units.

### 2. Test the FastAPI copy

RepoShift changes a copy of the source. It repeats the requests and compares the status, media type, selected headers and response body.

**All 15 status codes matched. Only 14 responses matched.** The health check returned an array instead of an object.

| `GET /health` | Status | Response body |
| --- | --- | --- |
| Flask baseline | 200 | `{"ready": true}` |
| FastAPI copy | 200 | `[{"ready": true}, 200]` |

### 3. Repair the response

Flask reads the second value in a return pair as the HTTP status. FastAPI included both values in the body. RepoShift checked the source and the failed response before moving the status to the route declaration.

<details>
<summary><strong>Inspect the two-line repair</strong></summary>

```diff
-@app.get("/health")
+@app.get("/health", status_code=200)
 def health():
-    return {"ready": True}, 200
+    return {"ready": True}
```

</details>

### 4. Verify the patch

The repaired endpoint returned `{"ready": true}`. All 15 responses matched. RepoShift then applied the patch to a fresh copy and repeated the tests. **All 15 matched again.**

The run produces a Git patch, pytest tests and reports. [Reproduce the run](docs/inventory.md#reproduce). The original source and the baseline stay unchanged. The result covers the tested requests only.

## Results on open-source projects

| Project | Test | Result |
| --- | --- | --- |
| [Docker Awesome Compose](docs/compose-benchmark.md) | Migrate a nine-line Flask app | The only route matched. The patched server started on port 8000. |
| [HTTPBin](docs/release-validation.md) | Compare 0.10.3 with 0.10.4 | **6/6** responses matched. |
| [Datasette](docs/release-validation.md) | Compare 0.65.6 with 0.65.7 | **5/6** matched. The version number changed. |

**36/36 unchanged responses matched.** We repeated 12 cases three times. The sample client ignored the Datasette version number, so that change was harmless.

## Try the price regression in three commands

This example needs no Docker installation. It shows when RepoShift stops for your decision.

**Should a customer pay $29 or $34?** An upgrade removed a $5 discount. Both responses still return `200 OK`. RepoShift flags the change. You decide which price is correct.

Install Python 3.12 and uv. Clone this repository and open its directory. Use a new baseline filename for each trial.

```sh
git clone https://github.com/chinmaykapkar/reposhift.git
cd reposhift
```

```sh
uv run --locked reposhift freeze examples/checkout/old-a.json examples/checkout/old-b.json --out runs/approved.json
uv run --locked reposhift check runs/approved.json examples/checkout/old-b.json
uv run --locked reposhift check runs/approved.json examples/checkout/new.json
```

```text
MATCHED | 3/3 cases matched
DRIFT | 2/3 cases matched
discount-threshold  /body/total  value
```

The last command returns exit code `1` because the total changed. Exit code `0` means all cases matched. Exit code `2` means the comparison was blocked.

## Use RepoShift in your project

Add the [optional pytest plugin](docs/pytest-integration.md) to a trusted test suite. Keep your existing assertions. The fixture reads the response your test already received.

<details>
<summary><strong>See the pytest integration</strong></summary>

```diff
-def test_plan(client, plan):
+def test_plan(client, plan, reposhift):
     response = client.get(f"/plans/{plan}")
     assert response.status_code == 200
+    reposhift(plan, response)
```

[Install the CLI](docs/using-reposhift.md) · [See the complete test](examples/subscription/test_plans.py) · [Use the Codex skill](.agents/skills/reposhift/SKILL.md)

</details>

Use synthetic data. The plugin saves response bodies without redaction. Keep captures private.

## Run the Docker demo

[Build the Flask and FastAPI images](docs/setup.md#run-the-docker-demo). Set both image variables. Choose a new output directory.

```sh
uv run --locked reposhift migrate fixtures/inventory --goal flask-to-fastapi --out runs/inventory
uv run --locked pytest -q runs/inventory/tests
```

Open `runs/inventory/report.md` to review the results. Inspect `runs/inventory/migration.patch` to see the edits. This example uses a dedicated adapter for the reviewed SQLite code.

## Watch the checkout recover

The local dashboard shows a second migration. The checkout total disappears, but the shipping response still matches. Step through the repair to see how the total returns.

[![Checkout dashboard. The checkout total is missing while the shipping response still matches.](docs/dashboard.png)](docs/setup.md#open-the-checkout-dashboard)

[Open the local dashboard](docs/setup.md#open-the-checkout-dashboard) to download the example patch. Select **Play tour** in the [browser demo](https://chinmaykapkar.github.io/reposhift/) to follow the five steps from the original receipt to the verified patch. The browser illustrates a tested run. GitHub Actions runs the migration.

## How we built RepoShift with Codex

Codex helped map dependencies, write failing tests, debug the repair rule and automate patch verification in GitHub Actions. The CLI uses deterministic rules and needs no model API key.

[Codex evidence](CODEX_EVIDENCE_PACK.md) · [Engineering log](EVIDENCE_PACK.md) · [Agent guide](AGENTS.md) · [CI results](https://github.com/chinmaykapkar/reposhift/actions/workflows/deploy.yml)

[Security](SECURITY.md) · [MIT license](LICENSE) · [Docker sample license](fixtures/awesome_compose/README.md)
