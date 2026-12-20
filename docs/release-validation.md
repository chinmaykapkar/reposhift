# How often did RepoShift ask for an unnecessary review?

**Once in 12 upgrade cases.** The sampled client tolerated a version-number change that the exact comparator reported. All 36 same-version comparisons matched. Those numbers answer different questions.

[Full private run](https://github.com/chinmaykapkar/reposhift/actions/runs/50668000569) | [Protocol fixed before execution](https://github.com/chinmaykapkar/reposhift/blob/a55255f/validation/README.md) | [Measurement code](../validation/measure.py)

## Two real version upgrades

We tested released application wheels through their in-process HTTP clients with fixed, synthetic inputs. All app versions and wheel hashes are in [reference.txt](../validation/reference.txt) and [candidate.txt](../validation/candidate.txt). No public endpoint received a request. No upstream application code was changed.

| Application | What ran | Exact matches after upgrade | Client-impact assessment |
| --- | --- | ---: | --- |
| [HTTPBin 0.10.3](https://pypi.org/project/httpbin/0.10.3/) to [0.10.4](https://pypi.org/project/httpbin/0.10.4/) | [Flask client](../validation/probe_httpbin.py) with query, echo, headers, user agent, origin and JSON sample | 6/6 | No alert |
| [Datasette 0.65.6](https://pypi.org/project/datasette/0.65.6/) to [0.65.7](https://pypi.org/project/datasette/0.65.7/) | [Async client](../validation/probe_datasette.py) with SQLite listing, filter, row, empty result, reverse order and version metadata | 5/6 | One expected metadata alert |

The product catalog still returned the same rows, prices, empty list and order. Datasette's version endpoint correctly announced the new release. A storefront that ignores that field still works. An exact comparison flags the changed field at `/body/datasette/version`. A client that displays the installed version may care. The tool cannot decide this for the owner.

## How we counted errors

| Question | Observed result | Denominator |
| --- | --- | --- |
| Does an unchanged app produce a spurious difference? | 0/36 | Six fixed cases per project, each replayed in three fresh reference processes. These are repeated measurements of 12 cases. |
| Did a compatible upgrade require review? | 1/12 (8.3%) | Twelve cases classified as compatible for this client before the run. One changed field in one of two upgrade suites. |
| Did a reported field change without an underlying difference? | 0 | The sole release alert matched the actual new version. |
| Did RepoShift catch controlled differences? | 2/2 | We modified copies of saved responses at `/body/args/qty` and `/body/0/price`. These were seeded controls, not upstream defects. |
| Could an unstable response become an approved baseline? | 0/1 | Two HTTPBin UUID responses disagreed. Freeze refused to create the baseline. This endpoint was a separate control. |

Treat the 8.3% as an observed review burden for this selection. It is not a prediction for other APIs. We did not find a naturally occurring breaking change. Two seeded differences cannot establish sensitivity to real regressions. The exact comparator deliberately has no automatic metadata exemption.

## What integration cost

Both integrations start from a small parameterized pytest probe authored for this study. The uninstrumented probe is produced by removing just the fixture argument and recording call. Existing assertions remain active.

| Work | HTTPBin | Datasette |
| --- | ---: | ---: |
| Nonblank lines of plain probe, including setup and cases | 22 | 23 |
| Function signature edits | 1 | 1 |
| New response recording calls | 1 | 1 |
| Edits to application files | 0 | 0 |
| Reference captures needed | 2 | 2 |
| Median ordinary six-case run | 469 ms | 900 ms |
| Median instrumented six-case run | 506 ms | 895 ms |
| Difference between medians | +37 ms | -5 ms |

Raw times in milliseconds for the first complete run, commit 7845e8c. HTTPBin plain [469, 503, 467], checked [506, 525, 489]. Datasette plain [900, 890, 940], checked [849, 914, 895]. Each invocation started a new interpreter and pytest process. Plain and checked invocations alternated order. The small negative difference is timing noise, not evidence of a speedup. Installation, image builds, baseline capture and human setup are excluded. We did not measure developer hours.

The larger setup cost was dependency compatibility. Two trial runs blocked on HTTPBin because Flasgger 0.9.5 imported imp. We pinned Flasgger 0.9.7.1 for both HTTPBin versions, built it without network as a non-root user and reran the full study. No blocked trial was counted as a pass, failure or false alarm. The partial Datasette run was excluded from the table.

## What you can reproduce

The [workflow](../.github/workflows/deploy.yml) job `validate-releases` builds a clean wheel, creates an image from the [validation files](../validation/README.md), and runs the measurements with one CPU, no network, no host mounts and a disposable filesystem. It checks the selected counts, expected metadata path, positive controls and UUID refusal. It logs only summary data and limited diagnostics. Reruns can differ in timing.

These are independent open-source applications tested by the RepoShift team. We did not run the full upstream test suites, test automatic source migration on either project, or obtain feedback from their maintainers. The measured product is the pytest capture and comparison workflow. For your own project, start with [the pytest guide](pytest-integration.md).
