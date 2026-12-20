import os
import uuid
from pathlib import Path

import pytest
from typer.testing import CliRunner

from reposhift.cli import app

IMAGE = os.getenv("REPOSHIFT_IMAGE")
pytestmark = pytest.mark.skipif(not IMAGE, reason="prepare the sandbox image first")


def test_flaky_is_blocked():
    out = Path("runs") / uuid.uuid4().hex
    result = CliRunner().invoke(
        app,
        ["characterize", "fixtures/flask_flaky", "--out", str(out), "--image", IMAGE],
    )
    assert result.exit_code == 2 and "unstable baseline" in result.output, result.output
    assert not out.exists()
