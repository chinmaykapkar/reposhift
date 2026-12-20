# Independent release comparison protocol

This test uses released HTTPBin and Datasette wheels in an offline, disposable container. RepoShift never imports either project on the host. The probes are our own small tests of existing APIs, not upstream test suites. No upstream application files change. This measures integration with open-source software, not third-party adoption.

## Expectations fixed before execution

| Application | Reference | Candidate | Expected behavior for the sampled client |
| --- | --- | --- | --- |
| [HTTPBin](https://pypi.org/project/httpbin/0.10.3/) | 0.10.3 | [0.10.4](https://pypi.org/project/httpbin/0.10.4/) | All six stable JSON responses should be identical. A separate UUID response must be unstable. |
| [Datasette](https://pypi.org/project/datasette/0.65.6/) | 0.65.6 | [0.65.7](https://pypi.org/project/datasette/0.65.7/) | Five query responses should match. Only /body/datasette/version in the metadata response should change. The sample client tolerates a version bump. |

- Freeze two independent reference captures per project. Confirm the installed project version in every request. Three fresh same-version pytest invocations per app provide 36 case comparisons. Count alerts on these unchanged cases as repeatability false positives. Stop and report blocked comparisons separately.
- Check six cases per candidate. Count an alert on a predeclared compatible change as review noise, even though the exact JSON comparator correctly reports the difference. Do not remove noisy fields. Classify unexpected changes before calling them defects.
- Run a separate UUID instability check and a positive control by changing one field in each of two disposable capture copies. Never edit an approved baseline or present seeded controls as upstream bugs.
- Alternate plain and instrumented test runs. Compare three median whole-suite wall times per mode per project, including interpreter and pytest startup. Generate plain tests by removing only the fixture parameter and recording line. Measure setup, case count and edits separately. Timings exclude wheel installation, image build and legacy baseline setup. They are not estimates of developer hours.
- Hold shared dependencies fixed, including Flask 2.2.5 and Werkzeug 2.3.8 for the legacy extension. The images use pinned SHA-256 hashes and install both release pairs in distinct import directories. The probes use fixed synthetic inputs, no network, no host mounts, no credentials, no uploaded reports. The same runtime environment is reused across subprocesses.

See reference.txt, candidate.txt and requirements.txt for exact wheel and dependency pins. The CI job provides the reproduction commands. Run only on an authorized Docker engine.

## Compatibility note

Both HTTPBin versions use the same Flasgger 0.9.7.1. Its older 0.9.5 wheel imported imp, blocking collection on Python 3.12. Build the pinned source release as an unprivileged user offline. To regenerate the shared dependency file, use the command below. The excluded application wheels are pinned in reference.txt and candidate.txt. The excluded Flasgger distribution is pinned in Dockerfile.

    uv pip compile validation/requirements.in --no-emit-package httpbin --no-emit-package datasette --no-emit-package flasgger --python-version 3.12 --python-platform x86_64-unknown-linux-gnu --only-binary :all: --generate-hashes --no-header -o validation/requirements.txt
