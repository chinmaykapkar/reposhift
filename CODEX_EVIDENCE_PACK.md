# RepoShift | Codex evidence pack

RepoShift is an installable Python CLI for checking API upgrades from JSON test captures. A bounded Docker workflow also migrates reviewed Flask examples, repairs a demonstrated mismatch and verifies the exported patch. See the [judge guide](docs/judge-guide.md). The [development log](EVIDENCE_PACK.md) records command outcomes and failures. Run git log --oneline --reverse to match milestones to source changes.

## 1. Lifecycle coverage and depth (30%)

| Stage | Codex contribution | Evidence |
| --- | --- | --- |
| Understand | Narrowed the legacy-upgrade problem to observable HTTP behavior and a tractable Flask subset | [Mission](AGENTS.md#mission-and-scope) |
| Plan | Defined boundaries, a frozen baseline contract and a four-week roadmap | 76dfc2b |
| Design | Separated typed inventory, graph resolution and Flask discovery | [Contracts](src/reposhift/contracts.py) |
| Build | Scaffolded a local Python environment, CLI and synthetic app | 92c81d8 |
| Test | Wrote initially failing cases for relative imports, cycles, aliases and mixed methods | [Tests](tests/unit/test_intelligence.py) |
| Debug | Reproduced a false candidate when the app could not reach a routes module. Added a graph traversal and regression test | df418ef |
| Refactor | Split the original one-file scanner into graph and route passes while retaining CLI compatibility | [Analysis](src/reposhift/analysis/) |
| Automate | Defined repeatable checks and static fixture report generation for Pages | [Workflow](.github/workflows/deploy.yml) |

Planning prompt excerpt from the owner: "Do NOT write application code yet. Execute Phase 1 (Planning & Foundation) right now". The first commit contains planning documents only.

Implementation prompt excerpt: "Demonstrate detecting a breaking change, repairing it and rerunning tests." The [engineering log](EVIDENCE_PACK.md) records failing collection, implemented rules and the successful retry.

## 2. Codex capability use and fit (25%)

Codex inspected source and Git state, wrote regression cases, ran local commands, interpreted failures and revised the implementation. AST inspection avoids importing subject code. A test includes a top-level exception to expose accidental execution. The runtime scanner uses deterministic Python. Phase 4 adds Docker checks in private CI. No runtime model calls are made.

The concrete migration trace appears in [the private run](https://github.com/chinmaykapkar/reposhift/actions/runs/50663739197). Checkout first matched 1/2 cases and then matched 2/2 twice after a single repair.

## 3. Model and reasoning discipline (20%)

Phase 13 used Codex (GPT-6, as identified in this session). No explicit effort selection was visible. Earlier model and effort settings could not be verified from workspace records. The following levels describe recommended allocation. They do not prove model switches.

### Original requests and implementation

These excerpts come from the owner conversation. The linked commits show outcomes. The mapping is retrospective.

| Stage | Owner prompt excerpt | Commit |
| --- | --- | --- |
| Plan | “Do NOT write application code yet. Execute Phase 1 (Planning & Foundation) right now” | [76dfc2b](https://github.com/chinmaykapkar/reposhift/commit/76dfc2b20c63f0a2baa5b0f617d842aaf90dc96c) |
| Build | “Set up the environment, scaffold the project, run the initial tests” | [92c81d8](https://github.com/chinmaykapkar/reposhift/commit/92c81d8681b604a9170985d73e6b9278e7a65d4e) |
| Analyze | “Implement dependency graph resolution, cycle detection, advanced Flask route discovery and migration readiness reporting.” | [df418ef](https://github.com/chinmaykapkar/reposhift/commit/df418eff66b7201034ea2142c27c05173bd57aa2) |
| Isolate | “Proceed with Phase 4 — Docker sandboxing and characterization testing.” | [afd11cf](https://github.com/chinmaykapkar/reposhift/commit/afd11cf0cec6e6b7e5260407c9ff46c19dd65a8b) |
| Test | “Verify migrated behavior against the frozen baseline” | [c7df2a0](https://github.com/chinmaykapkar/reposhift/commit/c7df2a001d3e089950808746a01e739a29cb15cd) |
| Repair | “Demonstrate detecting a breaking change, repairing it and rerunning tests.” | [f9dad4b](https://github.com/chinmaykapkar/reposhift/commit/f9dad4b6259827795afe34d0f234ae3c135f7a29) |
| Integrate | “Make RepoShift easy to integrate into existing projects and add a Codex skill.” | [d3caa09](https://github.com/chinmaykapkar/reposhift/commit/d3caa0925a1b8ac5135995542fe22e04d6a06df8) |
| Validate | “Test RepoShift against existing open-source projects, measure integration effort and false positives” | [a55255f](https://github.com/chinmaykapkar/reposhift/commit/a55255f3004c831386c09f392a7a7560293a2468) |
| Benchmark | “Migrate an existing open-source Flask app, measure manual intervention” | [a6f9f52](https://github.com/chinmaykapkar/reposhift/commit/a6f9f5285bfa02d8066d9242ba977b152bfbc3f6) |
| Demonstrate | “It should take judges through the problem, migration, breaking change, automatic repair and verified results in chronological order.” | [db0965a](https://github.com/chinmaykapkar/reposhift/commit/db0965a73ef5ed600730bd9c48fa88a5e9da092b) |

### Why the work required different levels of review

| Recommended effort | Decision and check |
| --- | --- |
| Low | Link the supplied prompts to the Git history. Verify each full SHA locally instead of retyping identifiers. |
| Medium | Separate a simulated receipt from an actual CLI run. [Judge brief](docs/judge-guide.md) links the replay to the original workflow and names both steps. |
| High | A wrapped response could hide a price change. The [paired test](tests/unit/test_checkout_decision.py) varies only the amount. It verifies the repair, refusal, exported artifacts and unchanged baseline. |
| High | A failed HTTPBin import was a runtime problem. [Diagnostics](https://github.com/chinmaykapkar/reposhift/commit/7e0023d) identified the removed imp module. [Pinning compatible Flasgger](https://github.com/chinmaykapkar/reposhift/commit/7845e8c) let [both comparisons run](https://github.com/chinmaykapkar/reposhift/actions/runs/50668000569) without changing the expected results. |

## 4. Working result and craft (15%)

A fresh local clone of df418ef installed from uv.lock, passed 13 tests and returned candidate for the bundled Flask demo. Six new tests originally failed. A later regression produced 12 passes and one failure before the reachability fix. Reproduce with the [README commands](README.md#try-the-price-regression-in-three-commands). The local audit checked tracked paths and common secret patterns. It is not a guarantee against every possible secret format.

[Release history](https://github.com/chinmaykapkar/reposhift/commits/main/) · [Verified migration](https://github.com/chinmaykapkar/reposhift/actions/runs/50853861206) · [Live demo](https://chinmaykapkar.github.io/reposhift/)

## 5. Problem and originality (10%)

A route decorator in a source file does not prove the running app imports that file. RepoShift pairs route discovery with dependency reachability so reviewers can see this gap before estimating a migration. The result is an inspectable shortlist of blockers. The reviewed greeting route now also passes a FastAPI comparison after fresh patch application.

The controlled Phase 8 comparison below provides a measured example. External adoption has not been measured.

## Phase 4 evidence | Docker and characterization

The [runner](src/reposhift/runner.py) isolates one digest-checked fixture at a time. The [harness](src/reposhift/harness.py) compares JSON types, array order, selected headers and status. Two matching observations must pass a fresh replay. A changing UUID exercises rejection. The generated pytest uses the same frozen baseline.

Local verification passed 22 unit tests. The Windows Docker daemon was unavailable, so hosted integration evidence is recorded separately. Recommended High for isolation and oracle design and Medium for CLI wiring.



[Verified Docker run at afd11cf](https://github.com/chinmaykapkar/reposhift/actions/runs/50659973155) passed 22 unit tests, one unstable-response integration test and one generated replay test. The stable case was GET /hello/Ada. The first two responses agreed, the frozen baseline passed a third observation and the generated pytest exercised a fourth fresh container. This verifies characterization of the reviewed Flask fixture only.

## Phase 5 | What changed for Ada?

The phone reads hello from the response. A rename to name would leave HTTP status 200 unchanged while breaking that lookup. The [walkthrough](README.md#watch-the-checkout-recover) shows the real match and a simulated mismatch side by side.

- Codex added failing rewrite tests before implementation, isolated the target dependencies and checked a fresh Git patch against the same saved observations. The original fixture remained unchanged.
- [Private verification of c7df2a0](https://github.com/chinmaykapkar/reposhift/actions/runs/50660713597) passed 30 unit tests, flaky-response rejection, generated Flask replay, end-to-end migration and generated FastAPI replay. Both image builds and the demo build passed. No Pages deployment occurred.
- The drift regression uses a simulated renamed field and verifies exit 1 without altering the baseline. The real container run verifies the matching greeting. Neither result establishes arbitrary application support.
- Recommended High for preserving input and baseline integrity and Medium for demo and test wiring.

## Phase 6 | The missing checkout total

[See the product walkthrough](README.md) and [verified private Docker run](https://github.com/chinmaykapkar/reposhift/actions/runs/50661624576) at f9dad4b.

| Judging criterion | What to inspect |
| --- | --- |
| Lifecycle | The [fixture](fixtures/flask_checkout/app.py), initially failing unit test collection, [implementation](src/reposhift/repair.py), [negative tests](tests/unit/test_repair.py) and automated replay illustrate the development loop. |
| Codex fit | Codex identified a concrete framework mismatch, implemented source-span edits and inspected hosted results. The runtime uses a deterministic rule and requires no model access. |
| Reasoning discipline | Recommended High for safe repair selection and termination. Medium for CLI history and the README narrative.  |
| Craft | The hosted checks passed 38 unit tests, one flaky integration test, two end-to-end migrations and three generated regression tests. The full patch replay retained both responses. |
| Originality | Checkout and shipping both return HTTP 200. Only checkout loses the named total because a Flask status tuple becomes a JSON list. The engine verifies the inner object and status before editing how the response is returned. |

The first FastAPI run matched 1 of 2 cases. A single rule moved the status to the decorator. The second run and the fresh Git patch each matched 2 of 2 cases. Changing a price is outside this rule. The test does not claim that all checkout inputs or applications are covered.

## Phase 7 | A walkthrough for judges

[Start with the dashboard](README.md#watch-the-checkout-recover). The receipt makes the failure visible without reading a traceback. Step 4 puts the missing total next to the unchanged shipping request. Steps 5 and 6 show the single repair and clean patch replay. The offline guide is separate from Docker execution.

Codex implemented the offline build, wrote the [patch test](tests/unit/test_dashboard.py), then used [browser checks](tools/check_dashboard.py) to reproduce and fix field-order sensitivity. Five viewport widths passed locally. The [private workflow](.github/workflows/deploy.yml) also checks the real report and downloaded patch against the container run. The only screenshot in this section's walkthrough is synthetic. Raw run outputs stay private.

Recommended Medium for interface design and High for report consistency and isolation.

The [initial hosted browser attempt](https://github.com/chinmaykapkar/reposhift/actions/runs/50662759685) surfaced a runner compatibility issue after the Docker tests passed. The build job now specifies Ubuntu 24.04 for the pinned Playwright browser. The browser checks remain mandatory.

## Phase 8 | Would a single prompt be enough?

The owner asked whether a small AI-written smoke test already solved the problem. The review exposed a real adoption gap. Prior runtime execution depended on digest-approved examples. We kept that boundary and added a reusable data-only path in e73ebe3. It needs two legacy captures and one candidate export from the team's tests. It cannot infer requests from missing tests.

| Criterion | Evidence |
| --- | --- |
| Lifecycle | Retrospective, red tests, CLI implementation, diagnostic integration, clean installation and [automated verification](https://github.com/chinmaykapkar/reposhift/actions/runs/50663739197). |
| Codex fit | Codex inspected product boundaries, implemented the commands, ran the [seeded experiment](tools/compare_checks.py), tested a clean Windows install, and verified Linux and Docker checks. |
| Reasoning discipline | Recommended High for handling untrusted captures and refusal semantics. Medium for packaging. Low for checklist edits. Actual model and effort are not observable in this record. |
| Craft | 58 unit tests and 6 integration, end-to-end and generated tests passed. Browser and wheel checks passed separately. |
| Originality | Two decisions on the same cart. Flag a changed discount for human review. Repair a known status tuple only if the underlying quote is unchanged. |

Six seeded changes and one reordered-key control produced 1/6 detections for status, 4/6 for status plus a price assertion, 6/6 for equality and 6/6 for RepoShift. All accepted the control. No language model was benchmarked. These results demonstrate a repeatable process and do not establish broader detection superiority.

## Phase 9 | Can an existing test catch a lost entitlement?

[Integration guide](docs/pytest-integration.md) | [Project skill](.agents/skills/reposhift/SKILL.md) | [Private CI evidence](https://github.com/chinmaykapkar/reposhift/actions/runs/50665647231)

- Lifecycle and Codex fit. Codex turned the manual JSON exporter into an explicit fixture and project-local setup command. The first tests exposed missing onboarding. Later regressions caught false success with collection-only and hidden-terminal skips. Both now block.
- Differentiation. A real Flask test client supplied the original synthetic subscription cases. An equivalent FastAPI version passed. A candidate with reduced team seats still returned 200. Ordinary status checks passed, while RepoShift failed and reported the precise field. Existing assertions stayed in place.
- Craft. A fresh Linux wheel installation reproduced the checked-in skill. All 68 controller tests, six separate integration and replay cases, the subscription exercise and browser checks passed. Candidate comparison uses memory. The portable skill workflow was exercised manually. No automatic session discovery or independent user adoption is claimed.
- Recommended High for preventing false passes and protecting baselines. Medium for onboarding and instructions.

## Phase 10 | Does the tool cause unnecessary reviews?

[Measured results and effort](docs/release-validation.md) | [Predeclared criteria](https://github.com/chinmaykapkar/reposhift/blob/a55255f/validation/README.md) | [First complete run](https://github.com/chinmaykapkar/reposhift/actions/runs/50668000569)

- Lifecycle. Codex selected two independent releases per application, pinned the wheels, built a disposable offline test harness, diagnosed two blocked trials and fixed the shared dependency without changing application code or expected outcomes.
- Fit and craft. The installed pytest adapter worked with synchronous HTTPBin and asynchronous Datasette clients. Each authored parameterized probe needed a fixture argument and one recording call. The setup still required writing 22 and 23 nonblank lines of plain probe code and resolving legacy dependencies.
- Evidence. All 36 unchanged case comparisons matched. HTTPBin matched all six upgrade cases. The only alert among 12 compatible upgrade cases was the Datasette version field. The client tolerates that change, making it one unnecessary review. Two deliberately modified captures were detected. HTTPBin UUID instability blocked baseline approval.
- Limits. This is third-party software tested by us, not independent endorsement, migration coverage or production defect-rate evidence. Recommended High for trial design and classification.

## Phase 11 | Complete open-source application module

[Benchmark and trial](docs/compose-benchmark.md) | [Private Actions run](https://github.com/chinmaykapkar/reposhift/actions/runs/50668959924)

Recommended High for AST and runtime behavior, Medium for test automation, Low for logging.  Static inspection accepted Docker's Flask module. A failing startup regression drove two engine changes, module-mode observation and one direct runtime addition. Local pytest passed 72 with three Docker skips. CI ran reposhift migrate fixtures/awesome_compose --goal flask-to-fastapi --out runs/compose and pytest -q runs/compose/tests. All declared GETs matched (1/1), patch +6/-4, zero manual source or generated edits, zero repairs. Isolated HTTP launch passed on port 8000. This measures a known example after engineering intervention. Independent developer adoption remains unmeasured.

## Phase 12 | Stateful migration and release review

[CI at c44ca76](https://github.com/chinmaykapkar/reposhift/actions/runs/50853042387) ran reposhift migrate fixtures/inventory --goal flask-to-fastapi --out runs/inventory in six seconds with images ready. The health response broke despite matching status. One tuple repair took 14/15 to 15/15. Fresh patch replay matched 15/15 and pytest -q runs/inventory/tests passed. No input edits during migration. The two-module adapter and scenario were authored for this example. Human, one-prompt and outside adoption timings remain unavailable.

[Comparison protocol](docs/inventory.md) and [offline walkthrough](docs/inventory.html). Recommended High for engine and oracle changes, Medium for CI and browser tests, Low for documentation. . Added private data guidance, ignore rules, pinned Actions and MIT terms for original code. Pattern checks are limited and cannot certify absence of sensitive data.

## Release evidence

The owner asked Codex to “Demonstrate detecting a breaking change, repairing it and rerunning tests.” See [the repair rule](src/reposhift/repair.py), [the end-to-end test](tests/e2e/test_migrate.py) and [the inventory replay](docs/inventory.md). Recommended effort describes task complexity. Historical model and effort selections were not recorded in the repository.

## Interactive submission demo
[Play the five-step walkthrough](https://chinmaykapkar.github.io/reposhift/). Codex built the illustrated receipt, translated the checkout failure into a step-by-step explanation and added [browser checks](tools/check_pages.py) before deployment. The static page simulates the sequence. The workflow separately executes the migration and verifies the patch in Docker.
