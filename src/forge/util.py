"""Small shared helpers: time, hashing, atomic file writes, fault injection for recovery tests."""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Iterable, Iterator


def now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def today() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d")


def month_key(ts: str | None = None) -> str:
    return (ts or now_iso())[:7]


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def short_hash(*parts: Any, n: int = 12) -> str:
    blob = json.dumps(parts, sort_keys=True, ensure_ascii=False, default=str)
    return sha256_text(blob)[:n]


def atomic_write_text(path: Path, text: str) -> None:
    """Write via a temp file and rename so a killed process never leaves a half-written file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def write_json(path: Path, obj: Any) -> None:
    atomic_write_text(Path(path), json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=True) + "\n")


def read_json(path: Path, default: Any = None) -> Any:
    path = Path(path)
    if not path.exists():
        return default
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def append_jsonl(path: Path, obj: Any) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(obj, ensure_ascii=False, sort_keys=True) + "\n"
    with path.open("a", encoding="utf-8") as fh:
        fh.write(line)
        fh.flush()
        os.fsync(fh.fileno())


def read_jsonl(path: Path) -> Iterator[dict]:
    path = Path(path)
    if not path.exists():
        return
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                # A torn final line from a killed writer is ignored; every record is self-contained.
                continue


def write_jsonl(path: Path, rows: Iterable[dict]) -> None:
    atomic_write_text(
        Path(path), "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows)
    )


class InjectedFault(SystemExit):
    """Raised by fault points during recovery tests."""


def fault_point(name: str) -> None:
    """Die abruptly when FORGE_FAULT names this point.

    Recovery tests set FORGE_FAULT=<name>[:<n>] to kill the process the n-th time the point is
    reached (default first). os._exit skips every cleanup handler, like a killed worker.
    """
    spec = os.environ.get("FORGE_FAULT", "")
    if not spec:
        return
    target, _, nth = spec.partition(":")
    if target != name:
        return
    counter_file = os.environ.get("FORGE_FAULT_COUNTER")
    count = 1
    if counter_file:
        p = Path(counter_file)
        count = int(p.read_text() or "0") + 1 if p.exists() else 1
        p.write_text(str(count))
    if count >= int(nth or "1"):
        os._exit(137)
