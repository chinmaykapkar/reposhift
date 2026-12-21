# RepoShift | Three-minute judge guide

**The question**

Can an upgrade tool tell when to change code and when to stop?

### 0:00 to 0:45 | Show an upgrade it must refuse

Run the [three commands in the README](../README.md#try-the-price-regression-in-three-commands). The fixture files represent three test scenarios. A missing discount changes the total from 29 to 34. HTTP status and JSON shape stay the same. Show the exact case and field, then explain why the tool must never guess whether the discount is intentional.

### 0:45 to 1:45 | Show an upgrade it can repair

Open the offline dashboard. Press **Play walkthrough**. Pause at step 4 and switch between checkout and shipping. The quote is present but trapped inside a list. Show the repair and download the patch. No model or server is running in the page.

### 1:45 to 2:30 | Show the proof

Open the [private Actions log](https://github.com/chinmaykapkar/reposhift/actions/runs/50665647231). Expand **Detect checkout regression, repair and replay**. The real Flask and FastAPI samples went from one of two matches to two of two after a single repair. The fresh Git patch matched again. The browser job checks that the download is byte-identical to that patch.

### 2:30 to 3:00 | Answer the difficult questions

| Question | Honest answer |
| --- | --- |
| Could a prompt write these tests? | Yes. A full comparison script caught the same six seeded changes. RepoShift supplies the reusable CLI, baseline checks, missing-case detection and separate patch replay. |
| What would make this unnecessary? | A team that already does stable snapshots and controlled migration replay may have little reason to adopt it. |
| Can I use it on my own project? | Add a recording call to a trusted pytest suite or bring sanitized JSON from your test client. See [the integration guide](pytest-integration.md). The comparison works across frameworks. Arbitrary source migration is outside the reviewed fixture scope. |
| What if the original behavior is wrong? | The baseline preserves observations. Product owners still decide correctness. |
| How is Codex involved? | Codex assisted design, implementation, debugging, packaging, tests and verification. The runtime is deterministic. No live model is necessary. |
| What is left to validate? | External adoption and broader error rates. [Two released projects](release-validation.md) showed 0/36 unchanged alerts and one compatible metadata alert across 12 upgrade cases. The sample is small. |

## Before public submission

- Keep the repository and any local package private until the owner approves publication.
- Confirm actual model and effort settings using session records if available. Never infer them from recommendations.
- Review public-facing evidence and current challenge requirements. After owner approval, verify repository access and the final links as a signed-out visitor. Pages currently serves the smaller sample demo only when enabled. The full checkout walkthrough stays offline.
- Keep raw customer captures, Docker reports, local authentication and environment files out of submissions.

## Three-minute inventory walkthrough

Open [the local tour](inventory.html), press Play and follow the stock balance. At 01:30 compare the health response shapes. At 02:30 show the fresh patch replay. [Evidence and limitations](inventory.md).
