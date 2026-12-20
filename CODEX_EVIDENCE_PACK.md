# RepoShift | Codex evidence pack

Submission scope covers static Flask migration assessment and isolated characterization of reviewed samples. The [development log](EVIDENCE_PACK.md) records command outcomes and failures. Run git log --oneline --reverse to match milestones to source changes.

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

[FILL IN: original planning prompt and Codex session link or screenshot]

[FILL IN: implementation prompt, failing-test transcript and follow-up debugging prompt]

## 2. Codex capability use and fit (25%)

Codex inspected source and Git state, wrote regression cases, ran local commands, interpreted failures and revised the implementation. AST inspection avoids importing subject code. A test includes a top-level exception to expose accidental execution. The runtime scanner uses deterministic Python. Phase 4 adds Docker checks in private CI. No runtime model calls are made.

[FILL IN: session excerpt showing the change from failing tests to verified behavior]

## 3. Model and reasoning discipline (20%)

Recommendations below are planning guidance. Record only actual choices supported by the session UI or export.

| Work | Recommended effort and reason | Actual session evidence |
| --- | --- | --- |
| Bootstrap and formatting | Low for mechanical edits | [FILL IN: model, reasoning effort, prompt] |
| CLI and test wiring | Medium for interface and fixture decisions | [FILL IN: model, reasoning effort, prompt] |
| Import graph and reachability | High for ambiguous bindings and cycle membership | [FILL IN: model, reasoning effort, prompt] |

## 4. Working result and craft (15%)

A fresh local clone of df418ef installed from uv.lock, passed 13 tests and returned candidate for the bundled Flask demo. Six new tests originally failed. A later regression produced 12 passes and one failure before the reachability fix. Reproduce with the [README commands](README.md#quick-start). The local audit checked tracked paths and common secret patterns. It is not a guarantee against every possible secret format.

[FILL IN: final public commit URL, successful Actions run and demo link after publication]

## 5. Problem and originality (10%)

A route decorator in a source file does not prove the running app imports that file. RepoShift pairs route discovery with dependency reachability so reviewers can see this gap before estimating a migration. The result is an inspectable shortlist of blockers. Comparisons against a migrated FastAPI app remain future work.

[FILL IN: maintainer feedback or a measured example, if available]

## Phase 4 evidence | Docker and characterization

The [runner](src/reposhift/runner.py) isolates one digest-checked fixture at a time. The [harness](src/reposhift/harness.py) compares JSON types, array order, selected headers and status. Two matching observations must pass a fresh replay. A changing UUID exercises rejection. The generated pytest uses the same frozen baseline.

Local verification passed 22 unit tests. The Windows Docker daemon was unavailable, so hosted integration evidence is recorded separately. Recommended High for isolation and oracle design and Medium for CLI wiring.

[FILL IN: Phase 4 session prompt, actual model and effort from session history]

[Verified Docker run at afd11cf](https://github.com/chinmaykapkar/reposhift/actions/runs/50659973155) passed 22 unit tests, one unstable-response integration test and one generated replay test. The stable case was GET /hello/Ada. The first two responses agreed, the frozen baseline passed a third observation and the generated pytest exercised a fourth fresh container. This verifies characterization of the reviewed Flask fixture only.
