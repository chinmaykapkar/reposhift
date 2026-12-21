# Five units left. Can another customer order six?

[Play the local three-minute tour](inventory.html) · [Verified run](https://github.com/chinmaykapkar/reposhift/actions/runs/50853042387) · [Source](../fixtures/inventory/app.py)

The order must fail with 409 and the next read must still show five units. The synthetic app implements eight routes in two files. The database starts empty in every sandbox. POST creates an item, PUT changes its quantity, reservation decrements stock atomically and DELETE removes the item. The 15 ordered requests include invalid quantities, insufficient stock and missing records. They are dependent steps in one scenario.

## What did checking the body buy us?

| Check on the first FastAPI candidate | Accepted | Regressions found |
| --- | ---: | ---: |
| Same status as Flask | 15/15 | 0 |
| Frozen response comparison | 14/15 | 1 |

The health endpoint returned an array containing an object and a status instead of the object a monitor expects. The rule moved the status into the decorator. The unchanged suite passed 15/15 in staging and 15/15 on a freshly applied patch. The exported test passed again. CI checks the counts, the stock after rejection, the final zero balance and byte equality of store.py.

## Migration comparison

| Approach | Time | Manual work | Reproducibility |
| --- | --- | --- | --- |
| Manual port | Unmeasured | No developer trial submitted | Pending |
| Independent single Codex prompt | Unmeasured | No independent session submitted | Pending |
| RepoShift at c44ca76 | Six seconds in the cited runner | Zero edits during the run, one automatic repair | Private workflow and generated test |

Timing starts after image preparation and ends after the CLI patch replay. The separate generated pytest took 1.19 seconds. No time savings estimate is available. The fixture, scenario and AST adapter were engineered together. The first pass leaves Flask tuple handling to the existing repair rule. This measures a known failure on a reviewed sample. Concurrency, malformed JSON, arbitrary repositories and production persistence are untested.

## Reproduce

Use the [Docker setup](../README.md#run-the-docker-demo) with both image variables. The general analyzer flags database access and four writes for manual review. The special migration path accepts only the exact two reviewed digests. Choose a new output folder each time.

    uv run --locked reposhift migrate fixtures/inventory --goal flask-to-fastapi --plan
    uv run --locked reposhift migrate fixtures/inventory --goal flask-to-fastapi --out runs/inventory
    uv run --locked pytest -q runs/inventory/tests
    git diff --exit-code -- fixtures

Review runs/inventory/migration.patch, report.md and patched/store.py privately. For an existing app, use [the opt-in pytest integration](pytest-integration.md). The CLI refuses unreviewed migration input.

## Independent trial protocol

Give each participant the same original two files in a fresh workspace without access to the solution. Exclude environment setup, time from first inspection to handoff, cap at 30 minutes and retain blocked outcomes. For the manual arm allow no assistant. For the one-prompt arm record model and effort and use exactly this request.

> Port this Flask API to FastAPI. Preserve existing client behavior and the SQLite module. Return a reviewable patch and regression tests.

Have a separate reviewer inspect each candidate, approve its digest and run the same private offline replay on fresh state. Record first-pass differences, edits, retries, time and test replay separately. Never insert an unreviewed candidate into the allowlist. Report unsuccessful trials too.
