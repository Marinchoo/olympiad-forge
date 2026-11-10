import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def root() -> Path:
    return ROOT


@pytest.fixture
def workdir(tmp_path, monkeypatch) -> Path:
    """A scratch project root that shares the real config, prompts and fixtures."""
    for name in ("forge.toml",):
        shutil.copy(ROOT / name, tmp_path / name)
    for name in ("config", "fixtures"):
        shutil.copytree(ROOT / name, tmp_path / name)
    monkeypatch.setenv("FORGE_ROOT", str(tmp_path))
    monkeypatch.delenv("FORGE_FAULT", raising=False)
    return tmp_path
