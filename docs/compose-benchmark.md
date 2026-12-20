# Can RepoShift migrate a complete third-party app?

[Docker's Flask example](https://github.com/docker/awesome-compose/blob/2fee7d3e736cd8a6576bdbc8ac8b85508b5f5959/flask/app/app.py) fits on nine lines. Its only declared route serves a greeting. A straight rename would turn the HTML response into a JSON string and leave the Flask launcher behind.

[Verified run on a6f9f52](https://github.com/chinmaykapkar/reposhift/actions/runs/50668959924) used the [unchanged module](../fixtures/awesome_compose/README.md) in isolated Python 3.12 environments. It covered the whole app.py file. Upstream Compose packaging, dependency file conversion, other HTTP methods, error pages and production deployment remain outside this trial.

| Stage | Intervention or result |
| --- | --- |
| Intake | One manual source review and digest registration. Zero edits to the input. |
| Before extending RepoShift | Analysis accepted GET /. The original rewriter rejected the guarded startup block. |
| Maintainer engineering | Two rewrite rules for literal HTML and guarded host/port startup. One observer change to load as a module. One new direct target dependency, Uvicorn, plus transitive Click. |
| Automated migration | One file, six lines added and four removed. Zero edits to generated code or expectations. Zero repair attempts after extending the engine. |
| Verification | Two fresh Flask observations and a legacy replay. Staged and patch-applied FastAPI each matched 1/1. Zero skipped routes. Generated pytest passed. |
| Independent HTTP check | The patched script started under Uvicorn. An offline loopback request on port 8000 returned 200, text/html and the exact greeting bytes. |

The engine was adapted to this example. This is a repeatability result on a known input. No holdout success rate, human time savings or third-party adoption can be inferred.

## Independent developer trial

Status pending. No external participant has supplied results. An authorized developer unfamiliar with RepoShift can use a clean checkout, follow the [Docker setup](../README.md#run-the-docker-demo) through both image exports and run these commands from the root with a fresh output path.

    uv run --locked reposhift analyze fixtures/awesome_compose
    uv run --locked reposhift migrate fixtures/awesome_compose --goal flask-to-fastapi --out runs/compose
    uv run --locked pytest -q runs/compose/tests
    git diff --exit-code -- fixtures

Inspect runs/compose/migration.patch and report.json. Explain the response type and startup changes without coaching. The [CI benchmark step](../.github/workflows/deploy.yml) includes the additional isolated server check. Never run the subject on the host.

Record the following privately, including blocked attempts. Start timing at checkout and separate image preparation from hands-on time. Count each manual file edit, help request and command retry. Record completion without assistance only if the replay passes and the developer explains both changes before receiving help. Report actual reuse in another project separately.

    Commit and OS
    Setup minutes / hands-on minutes
    First blocked step and reason
    Retries / help requests / files manually edited
    Cases passed / skipped / generated test result
    Explanation of the two changes
    Would reuse / actually reused / reason

Share only consented aggregate results. Keep names, source, captures and raw logs private.
