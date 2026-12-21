# RepoShift

**All 15 HTTP status codes matched. One response still had the wrong format.**

RepoShift checks what your API sends to clients after an upgrade. Use the Python CLI to find changed fields. On reviewed Flask examples, RepoShift can also repair FastAPI code and verify the patch.

[**Try the live demo**](https://chinmaykapkar.github.io/reposhift/) · [Run a local check](#try-the-price-regression-in-three-commands) · [Use pytest](docs/pytest-integration.md) · [Judge guide](docs/judge-guide.md)

[![SQLite inventory example. All 15 status codes matched, but only 14 responses matched. One repair restored all 15 matches. A fresh copy passed all 15 again.](docs/inventory-results.svg)](docs/inventory.md)

[Inspect the inventory run](https://github.com/chinmaykapkar/reposhift/actions/runs/50855188136) · [Read the benchmark](docs/inventory.md) · [View the Flask source](fixtures/inventory/app.py)

## What did the status check miss?

A monitor expects `GET /health` to return an object. The first FastAPI version returned an array.

| Version | Status | Response body |
| --- | --- | --- |
| Flask | 200 | `{"ready": true}` |
| FastAPI | 200 | `[{"ready": true}, 200]` |
| Repaired | 200 | `{"ready": true}` |

<details>
<summary><strong>See the two-line repair</strong></summary>

Flask treats the second value in a return pair as the HTTP status. FastAPI included both values in the response body. RepoShift checked the source and the response before it applied this [repair rule](src/reposhift/repair.py).

```diff
-@app.get("/health")
+@app.get("/health", status_code=200)
 def health():
-    return {"ready": True}, 200
+    return {"ready": True}
```

</details>

**The same run checked a stock limit.** The app reserved three of eight units. It then rejected an order for six. The next request confirmed that **five units remained**.

## Results on open-source projects

| Project | Test | Result |
| --- | --- | --- |
| [Docker Awesome Compose](docs/compose-benchmark.md) | Migrate a nine-line Flask app | The only route matched. The patched server started on port 8000. |
| [HTTPBin](docs/release-validation.md) | Compare 0.10.3 with 0.10.4 | **6/6** responses matched. |
| [Datasette](docs/release-validation.md) | Compare 0.65.6 with 0.65.7 | **5/6** matched. The version number changed. |

**36/36 unchanged responses matched.** We repeated 12 cases three times. The sample client ignored the Datasette version number, so that change was harmless.

## What happens during a migration?

| Step | What RepoShift checks |
| --- | --- |
| **1 · Inspect** | Read the Python source without running it. Find imports, routes and operations that need review. |
| **2 · Record** | Run the same requests twice in fresh Flask containers. Save a baseline only if the results agree. |
| **3 · Compare** | Change a copy of the code. Compare status, media type, selected headers and response content. |
| **4 · Repair** | Apply a rule only when the source and the observed change match. Run all requests again. |
| **5 · Verify** | Apply the patch to a fresh copy. Repeat the checks against the original baseline. |

A successful run gives you a **Git patch**, **pytest tests** and **Markdown and JSON reports**. The original app stays unchanged.

## Watch the checkout recover

[![Checkout dashboard. The checkout total is missing while the shipping response still matches.](docs/dashboard.png)](docs/setup.md#open-the-checkout-dashboard)

[Open the local dashboard](docs/setup.md#open-the-checkout-dashboard) to step through the repair and download the example patch. The [browser demo](https://chinmaykapkar.github.io/reposhift/) uses a smaller greeting example. Select **Simulate a renamed field** to see the failure.

## Try the price regression in three commands

**Should a customer pay $29 or $34?** An upgrade removed a $5 discount. Both responses still return `200 OK`. RepoShift flags the change. You decide which price is correct.

Install Python 3.12 and uv. Open the cloned repository. Use a new baseline filename for each trial.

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

Use synthetic data. The plugin saves response bodies without redaction. Keep captures private.

</details>

## Run the Docker demo

[Build the Flask and FastAPI images](docs/setup.md#run-the-docker-demo). Set both image variables. Choose a new output directory.

```sh
uv run --locked reposhift migrate fixtures/inventory --goal flask-to-fastapi --out runs/inventory
uv run --locked pytest -q runs/inventory/tests
```

You can compare your own JSON captures or pytest responses. Automatic migration runs only on reviewed examples. The inventory example uses a dedicated adapter. Passing these requests does not prove that every API behavior is unchanged.

## How we built RepoShift with Codex

Codex helped map dependencies, write failing tests, debug the repair rule and automate patch verification in GitHub Actions. The CLI uses deterministic rules and needs no model API key.

[Codex evidence](CODEX_EVIDENCE_PACK.md) · [Engineering log](EVIDENCE_PACK.md) · [Agent guide](AGENTS.md) · [CI results](https://github.com/chinmaykapkar/reposhift/actions/workflows/deploy.yml)

[Security](SECURITY.md) · [MIT license](LICENSE) · [Docker sample license](fixtures/awesome_compose/README.md)
