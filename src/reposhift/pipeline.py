import hashlib
import json
from pathlib import Path

from . import inventory
from .analysis import analyze
from .harness import cases, freeze, validate, verify
from .runner import observe

ROOT = Path(__file__).resolve().parents[2]
REVIEWED = {
    "inventory": inventory.APP,
    "awesome_compose": "9f1f837182dcaae5eaeaa143f50d279368c02840d1a0d32fc312b3ae52836076",
    "flask_checkout": "a45e8bd2039823b8f2998840c5790261956b59a3ac4fd814d6f0760a6b5c8661",
    "flask_demo": "3698c89db792646c9a553f8156100a1309fba769d57d25ea5cf5e44e10fd8662",
    "flask_flaky": "9cfed924ee963c88dd9a4c4bd55bb96e865fd76170099a3120dcad1308813157",
}
TEST = """from pathlib import Path

from reposhift.pipeline import replay


def test_characterization():
    replay(Path(__file__).with_name("baseline.json"))
"""


def reviewed(folder: Path) -> tuple[Path, str]:
    if (
        folder.name not in REVIEWED
        or folder.resolve() != ROOT / "fixtures" / folder.name
    ):
        raise ValueError(
            "only reviewed fixtures are allowed. Run reposhift analyze for static review or use the pytest plugin for existing projects"
        )
    source = folder.resolve() / "app.py"
    if source.is_symlink() or source.resolve() != source:
        raise ValueError("unsafe fixture link")
    checksum = hashlib.sha256(source.read_text(encoding="utf-8").encode()).hexdigest()
    if checksum != REVIEWED[folder.name]:
        raise ValueError("reviewed fixture changed")
    if checksum == inventory.APP:
        inventory.checked_store(source.parent)
    return source, checksum


def replay(path: Path) -> None:
    frozen = json.loads(path.read_text(encoding="utf-8"))
    validate(frozen)
    fixture = next(key for key, value in REVIEWED.items() if value == frozen["source"])
    source, checksum = reviewed(ROOT / "fixtures" / fixture)
    verify(frozen, observe(source, frozen["image"], frozen["cases"], checksum))


def characterize(folder: Path, image: str, out: Path) -> int:
    source, checksum = reviewed(folder)
    if (
        out.exists()
        or out.is_symlink()
        or out.resolve().parent != ROOT / "runs"
        or ".." in out.parts
    ):
        raise ValueError("choose a new runs/<id> directory")
    report = analyze(source.parent)
    if checksum == inventory.APP:
        if report.graph.order != ["store.py", "app.py"] or len(report.files) != 2:
            raise ValueError("unexpected inventory modules")
        requests = inventory.scenario()
        inventory.validate_coverage(source.read_text(encoding="utf8"), requests)
    else:
        if report.issues or len(report.files) != 1:
            raise ValueError("fixture blocked by static analysis")
        requests = cases([route.path for route in report.files[0].routes])
    first = observe(source, image, requests, checksum)
    second = observe(source, image, requests, checksum)
    frozen = freeze(requests, first, second, checksum, image)
    out.mkdir(parents=True)
    baseline = out / "baseline.json"
    baseline.write_text(json.dumps(frozen, indent=2), encoding="utf-8")
    replay(baseline)
    (out / "test_characterization.py").write_text(TEST, encoding="utf-8")
    (out / "report.md").write_text(
        f"# Baseline replay passed\n\n{len(requests)} request case(s), three fresh containers.\n\n"
        f"Digest `{frozen['digest']}`\n",
        encoding="utf-8",
    )
    return len(requests)
