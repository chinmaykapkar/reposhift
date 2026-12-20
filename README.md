# RepoShift

**Find Flask migration blockers before rewriting a single file.**

A Flask app can look straightforward until a route is registered in a different module, an import closes a cycle, or a handler accepts methods the migration cannot preserve. RepoShift inventories Python source without importing the app. It gives a maintainer a dependency order and a list of decisions to resolve before moving to FastAPI.

[Live demo URL placeholder](#demo) ? [Contributor guide](AGENTS.md) ? [Codex evidence pack](CODEX_EVIDENCE_PACK.md) ? [Development log](EVIDENCE_PACK.md)

## Demo

[FILL IN: public GitHub Pages URL after publication approval]

The static demo compares two bundled synthetic projects. Run the CLI locally to inspect your own source. No API key, Flask installation or backend is required for analysis.

## Quick start

Use Python 3.12 and uv (tested with 0.14.0). In a fresh checkout with uv available, run these commands from the repository root.

    uv sync --locked --python 3.12
    uv run --locked reposhift analyze fixtures/flask_demo
    uv run --locked pytest -q
    uv run --locked ruff check src tests fixtures
    uv run --locked ruff format --check src tests fixtures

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

This submission implements the repository intelligence stage. Characterization tests against running Flask apps, automated FastAPI rewrites, repair loops and verified patches remain future work. The test suite validates the scanner itself.

## Static report demo

    uv run --locked python tools/build_demo.py

Open dist/index.html locally. The builder writes two synthetic JSON reports and a self-contained comparison page. Relative links work under a project subdirectory. The demo never uploads a visitor's repository.

The [Pages workflow](.github/workflows/deploy.yml) verifies pushes to main. Artifact upload and deployment require public visibility. Keep the repository private until the owner approves launch. After approval, enable GitHub Actions under Settings > Pages > Build and deployment > Source. Run the workflow from main and use the deployment URL shown by GitHub.
