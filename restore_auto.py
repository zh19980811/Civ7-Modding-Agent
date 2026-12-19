import hashlib
import json
import shutil
from pathlib import Path


def restore(original, latest):
    from run import running
    from settings import saves

    dest = saves / "auto"
    src = original / "auto"

    def hashes(p):
        return {
            str(f.relative_to(p)): hashlib.sha256(f.read_bytes()).hexdigest()
            for f in p.rglob("*")
            if f.is_file()
        }

    if not src.is_dir() or not dest.is_dir() or running():
        return False
    if dest.resolve() != dest or any(p.resolve() != p for p in dest.rglob("*")):
        return False
    before = hashes(src)
    now = hashes(dest)
    if now == before:
        return True
    meta = json.loads((latest / "run.json").read_text())
    if not before or not (latest / "verified").exists():
        return False
    import re

    if not any(
        meta["time"] <= f.stat().st_mtime <= (latest / "verified").stat().st_mtime + 3
        for f in dest.glob("AutoSave_*.Civ7Save")
    ):
        return False
    for k, v in now.items():
        if before.get(k) == v:
            continue
        if not re.fullmatch(
            r"(?:prev/)?AutoSave_[0-9_]+[.]Civ7Save", Path(k).as_posix()
        ):
            return False
        if (
            v not in before.values()
            and not meta["time"]
            <= (dest / k).stat().st_mtime
            <= (latest / "verified").stat().st_mtime + 3
        ):
            return False
    if (
        dest.is_symlink()
        or dest.resolve() != dest
        or any(p.resolve() != p for p in dest.rglob("*"))
    ):
        return False
    archive = saves.parent.parent / "Civ7WonderQA" / latest.name
    archive.mkdir(parents=True, exist_ok=False)
    tmp = archive / "restore"
    shutil.copytree(src, tmp)
    if hashes(tmp) != before or hashes(dest) != now or running():
        return False
    dest.rename(archive / "test-auto")
    try:
        tmp.rename(dest)
    except Exception:
        (archive / "test-auto").rename(dest)
        raise
    return hashes(dest) == before and hashes(archive / "test-auto") == now
