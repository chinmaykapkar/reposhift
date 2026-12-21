# RepoShift

**The API returned `200 OK`. The checkout total was $5 too high.**

An upgrade removed a discount. The checkout total changed from $29 to $34.

| Checkout response | Before | After |
| --- | --- | --- |
| HTTP status | 200 OK | 200 OK |
| `total` | $29 | **$34** |

RepoShift compares API responses before and after an upgrade. It shows which field changed and stops the check.

[**Try the live demo**](https://chinmaykapkar.github.io/reposhift/) · [Use pytest](docs/pytest-integration.md) · [Judge guide](docs/judge-guide.md)

## Try the price regression in three commands

Install uv and Python 3.12. Open the repository directory. Use a new file for each baseline.

```sh
uv run --locked reposhift freeze examples/checkout/old-a.json examples/checkout/old-b.json --out runs/approved.json
uv run --locked reposhift check runs/approved.json examples/checkout/old-b.json
uv run --locked reposhift check runs/approved.json examples/checkout/new.json
```

1. Save the baseline if both sets of responses agree.
2. Check the original responses. The check passes.
3. Check the new responses. The check reports `/body/total` and returns exit code `1`.

Review the price change. RepoShift cannot decide which price is correct.

## Run the Docker demo

[Build the two Docker images](docs/setup.md#run-the-docker-demo). Then run the [inventory example](docs/inventory.md).

```sh
uv run --locked reposhift migrate fixtures/inventory --goal flask-to-fastapi --out runs/inventory
```

All 15 HTTP status codes matched. One response changed from an object to an array.
RepoShift repaired the FastAPI code. RepoShift applied the patch to a fresh copy. All 15 responses matched.

**Scope**
Use the Python CLI with your own JSON files or pytest tests. Automatic migration works only on reviewed examples.

[Installation](docs/using-reposhift.md) · [Agent guide](AGENTS.md) · [Codex evidence](CODEX_EVIDENCE_PACK.md) · [Test results](https://github.com/chinmaykapkar/reposhift/actions/workflows/deploy.yml) · [Security](SECURITY.md) · [MIT license](LICENSE) · [Docker sample license](fixtures/awesome_compose/README.md)
