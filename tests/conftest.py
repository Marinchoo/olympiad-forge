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
    # Tests never download the 42 MB OEIS files; OEIS behaviour is tested with a small local copy.
    toml = (tmp_path / "forge.toml").read_text().replace("auto_download = true", "auto_download = false")
    (tmp_path / "forge.toml").write_text(toml)
    for name in ("config", "fixtures"):
        shutil.copytree(ROOT / name, tmp_path / name)
    monkeypatch.setenv("FORGE_ROOT", str(tmp_path))
    monkeypatch.setenv("FORGE_PROFILE", "none")      # tests pin their own settings; the pilot profile is tested apart
    monkeypatch.delenv("FORGE_FAULT", raising=False)
    return tmp_path


def replay_response(transcript_dir: Path, req, override=None):
    """Build a provider response from a transcript file the way the replay provider does,
    optionally with a modified output (tests that script one step and replay the rest)."""
    import json

    from forge.llm.base import LLMResponse
    data = json.loads((Path(transcript_dir) / f"{req.meta['step']}.json").read_text())
    output = override if override is not None else data["output"]
    text = output["text"] if req.schema is None else json.dumps(output)
    return LLMResponse(text=text, usage={"input_tokens": 300, "output_tokens": 300}, evidence=data.get("evidence", {}))
