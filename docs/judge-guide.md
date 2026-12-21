# RepoShift | Judge brief

**Can a migration tool tell a broken response from a changed business decision?** RepoShift checks a candidate against responses captured before an upgrade. The Python CLI works with JSON or pytest. Only reviewed examples can use automatic migration.

## Three minutes to verify the claim

| Time | What to open | What to look for |
| --- | --- | --- |
| 0:00–1:00 | [Play the checkout demo](https://chinmaykapkar.github.io/reposhift/) | A simulated receipt loses its $29 total despite HTTP 200. Shipping still works. |
| 1:00–1:30 | [Checkout CLI replay](checkout-cli.gif) | The real Docker run matches 1/2, repairs the wrapper, then matches 2/2 twice. |
| 1:30–2:00 | [Inventory CLI replay](inventory-cli.gif) | A separate SQLite example tests eight routes. Only the health response fails. The fresh patch matches 15/15. |
| 2:00–2:30 | [Local CLI recording](compare-cli.gif) | The price comparison detects a changed total and exits 1. [Try it yourself](../README.md#try-the-price-regression-in-three-commands). |
| 2:30–3:00 | [Prompt and decision evidence](../CODEX_EVIDENCE_PACK.md#3-model-and-reasoning-discipline-20) | Follow the original requests to commits and inspect the engineering trade-offs. |

## Check the source

The [hosted run](https://github.com/chinmaykapkar/reposhift/actions/runs/50858487480) at db0965a contains **Detect checkout regression, repair and replay** and **Prove inventory migration**. The two migration GIFs render selected commands and output from those logs. The third records a separate Windows CLI run. Playback pauses were adjusted for readability. No raw response files are included.

[Pair the two failure modes](../tests/unit/test_checkout_decision.py). A pipeline test supplies the same array wrapper twice. With $29 it permits one repair. With $34 it refuses to export a patch. The test substitutes responses for Docker and checks that the baseline bytes stay fixed.

**Limits.** A full equality check also caught all six seeded changes. RepoShift adds baseline checks, missing-case detection and patch replay. The [release study](release-validation.md) exercised HTTPBin and Datasette comparison only. Independent adoption and human time savings remain unmeasured.

[Implementation](../src/reposhift/verification.py) · [Engineering log](../EVIDENCE_PACK.md) · [Latest CI](https://github.com/chinmaykapkar/reposhift/actions/workflows/deploy.yml)
