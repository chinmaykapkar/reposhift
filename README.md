# RepoShift

Phase 2 provides a static Flask inventory for a future Flask-to-FastAPI migration. It does not execute applications or rewrite files.

## Windows quick start

From D:\Codex in PowerShell, use the provisioned local tools.

    .\dev.cmd sync --locked
    .\dev.cmd run --locked reposhift analyze fixtures/flask_demo
    .\dev.cmd run --locked pytest -q
    .\dev.cmd run --locked ruff check src tests fixtures
    .\dev.cmd run --locked ruff format --check src tests fixtures

For a fresh checkout, create .local\tmp and .local\bin first. Place uv.exe from the official uv 0.14.0 Windows x64 distribution in .local\bin. Run the following before syncing.

    .\dev.cmd python install 3.12 --no-bin

The launcher sets project-local Python, cache, virtual environment and temporary directories for each invocation. It runs from the repository root. Keep analysis inputs within the authorized workspace.

## Reading the inventory

The demo should report app.py, the flask import, entry app and GET /hello/<name>. Exit 2 means the command encountered a problem such as a parse error, ambiguous entry point or no supported route. Exit 0 only describes the declarations found.

The scanner recognizes direct module-level Flask assignments and literal @app.get or @app.route declarations with default or explicit GET methods. It omits nested imports, factories and indirect registrations. Dynamic behavior and blueprint coverage require manual review. Treat this as an inventory, never as proof of migration readiness.

The controller has no Flask or FastAPI dependency. Future container images will supply those runtimes. The dashboard and optional OpenAI-assisted repairs with deterministic fallback are planned after the local workflow.
