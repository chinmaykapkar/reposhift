# Local setup

Install uv. Open the repository root. Run `uv sync --locked --python 3.12`.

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

Place the official Windows x64 uv.exe in `.local/bin` and create `.local/tmp`. Use the launcher to keep tools and caches within the workspace. On the restricted Windows workspace, use GitHub Actions for Docker unless engine storage is authorized.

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

## Open the checkout dashboard

Run `uv run --locked python tools/build_dashboard.py`. Open `build/dashboard.html`. Select **Play walkthrough**.
Use **Open report** to compare the checkout example with `runs/checkout/report.json`. Keep this file private.
