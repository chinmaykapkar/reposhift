# RepoShift

**Can we upgrade the server without breaking the app on your phone?**

Imagine a mobile app that greets Ada by reading a field called `hello`. One developer renames it to `name` during an upgrade. The server still says **200 OK**, but the greeting disappears.

RepoShift saves what the old server actually returned. It upgrades a copy, asks the same question again and checks the answer. You get a patch you can review before changing your project.

## One request, three checks

```mermaid
flowchart LR
    A["GET /hello/Ada"] --> B["Flask<br/>Save the reply"]
    B --> C["FastAPI copy<br/>Compare the reply"]
    C --> D["Apply the patch<br/>Check again"]
    D --> E["Review the patch<br/>and regression test"]
```

| What the phone receives | Status | Reply | Decision |
| --- | --- | --- | --- |
| Original Flask app | 200 | `{"hello":"Ada"}` | Save this answer |
| Migrated FastAPI app | 200 | `{"hello":"Ada"}` | Matches |
| Fresh copy with the patch | 200 | `{"hello":"Ada"}` | Matches again |
| Simulated field rename | 200 | `{"name":"Ada"}` | Stop and review |

The first three rows were [verified in separate Docker runs](https://github.com/chinmaykapkar/reposhift/actions/runs/50660713597). The last row illustrates a deliberate failure in a unit test. The tool also compares media type, selected headers, array order and JSON value types.

## Demo

Run `uv run --locked python tools/build_demo.py`, open `dist/index.html` and select **Simulate a renamed field**. Expand the rewrite to see the real generated code. The page works offline. It illustrates the comparison without running a server.

[FILL IN: public GitHub Pages URL after publication approval]

[Contributor guide](AGENTS.md) | [Codex evidence pack](CODEX_EVIDENCE_PACK.md) | [Development log](EVIDENCE_PACK.md)

**Current scope.** The scanner can inspect local Python projects. Automated migration is limited to the reviewed single-file Flask greeting demo. A changing response blocks the flaky sample. Mixed methods, database access and blueprints require manual review. Passing one request does not establish that an entire app is equivalent.

## Quick start

Use Python 3.12 and uv (tested with 0.14.0). In a fresh checkout with uv available, run these commands from the repository root.

    uv sync --locked --python 3.12
    uv run --locked reposhift analyze fixtures/flask_demo
    uv run --locked pytest -q
    uv run --locked ruff check src tests fixtures tools sandbox
    uv run --locked ruff format --check src tests fixtures tools sandbox

On the original Windows workspace, keep installs and cache local. Place the official Windows x64 uv.exe in .local/bin and create .local/tmp if absent. Use the launcher in PowerShell.

    .\dev.cmd python install 3.12 --no-bin
    .\dev.cmd sync --locked
    .\dev.cmd run --locked reposhift analyze fixtures/flask_demo
    .\dev.cmd run --locked pytest -q

## Interpret the JSON

| Field | What to check |
| --- | --- |
| files | Imports, Flask app variables and literal GET handlers with line numbers |
| graph.dependencies | Each source file and the local modules it imports |
| graph.cycles | Groups of mutually dependent modules, including self-imports |
| graph.order | Dependencies first, empty if cycles exist |
| graph.external | Imports outside the local graph and Python standard library |
| readiness | Candidate or blocked, entry locations, supported GETs and skipped declarations |
| issues | Review reasons including dynamic registration, blueprints, sessions and database imports |

The example reports one GET route at /hello/<name>. Exit 0 means a static candidate. Exit 2 means inspection is blocked or incomplete. Resolve reported issues and rerun before planning changes.

## Scope and technology

Python AST and graphlib power analysis. Typer exposes the CLI, dataclasses define the report, and pytest and Ruff verify it. The analyzer assumes the selected directory is the import root. It includes nested imports conservatively. It cannot confirm third-party availability, runtime registration, conditional execution or arbitrary re-exports. Unknown external module names can include misspellings.

The rewrite engine edits only supported source spans. An unsupported declaration stops the run. Automatic repair is future work.

## Static report demo

    uv run --locked python tools/build_demo.py

Open dist/index.html locally. The builder writes two synthetic JSON reports and a self-contained comparison page. Relative links work under a project subdirectory. The demo never uploads a visitor's repository.

The [Pages workflow](.github/workflows/deploy.yml) verifies pushes to main. Artifact upload and deployment require public visibility. Keep the repository private until the owner approves launch. After approval, enable GitHub Actions under Settings > Pages > Build and deployment > Source. Run the workflow from main and use the deployment URL shown by GitHub.

## Characterize a reviewed Flask fixture

Use a Linux Docker engine with approved image storage. On the restricted Windows workspace, use the private Actions job for image preparation and execution unless Docker storage is also authorized. Never install the Flask requirements into the controller. The following commands are for a Docker-enabled development environment with the local launcher.

    docker build -t reposhift-flask:local sandbox
    $env:REPOSHIFT_IMAGE = docker image inspect reposhift-flask:local --format '{{.Id}}'
    .\dev.cmd run --locked pytest -q tests/integration
    .\dev.cmd run --locked reposhift characterize fixtures/flask_demo --image $env:REPOSHIFT_IMAGE --out runs/demo
    .\dev.cmd run --locked pytest -q runs/demo/test_characterization.py

Use an unused output directory for each run. The image ID must come from the reviewed Dockerfile build. The Python base is pinned by digest and pip verifies wheel hashes. Execution never pulls an image. The demo GET /hello/Ada must produce the same observations twice and pass a third fresh replay. Inspect baseline.json and report.md under runs/demo. Keep these files private and retain the same local image for replay.

The flask_flaky fixture changes a UUID on each request and must be blocked with exit 2. Only these two reviewed app.py files are eligible. An unavailable engine, drift, failed request or incomplete baseline cannot pass. A matching sample does not establish equivalence across all inputs.

## Run the migration

After preparing the Flask image above, build the separate FastAPI image on the same authorized Linux Docker engine. Use a new output directory each time.

    docker build -f sandbox/FastAPI.Dockerfile -t reposhift-fastapi:local sandbox
    $env:REPOSHIFT_TARGET_IMAGE = docker image inspect reposhift-fastapi:local --format '{{.Id}}'
    .\dev.cmd run --locked reposhift migrate fixtures/flask_demo --goal flask-to-fastapi --out runs/migration
    .\dev.cmd run --locked pytest -q runs/migration/tests
    .\dev.cmd run --locked pytest -q tests/e2e

Open runs/migration/report.md first. Check migration.patch against the fixture root. The controller already applied it with Git to a fresh copy in patched/ and replayed the saved request. Keep baseline.json, report.json, patched/ and tests/ together with the same image IDs and controller for replay. Nothing is applied to your checkout.

Exit 0 means both target comparisons passed. Exit 1 means a response differed. Check the expected and actual records in report.json. Exit 2 means the run was blocked or incomplete. A blocked baseline may stop before any output is created.
