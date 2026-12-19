import json
from pathlib import Path

d = Path(__file__).resolve().parent
if not (d / "index.json").is_file():
    raise RuntimeError("Build the local JS index first. See README.")
data = json.loads((d / "index.json").read_text(encoding="utf8"))


def search(query, area="all", kind="all", limit=12, offset=0):
    words = query.casefold().split()
    if not words or not 1 <= limit <= 60 or offset < 0:
        raise ValueError("Use a keyword and limit 1..60")
    hits = []
    for k, t, i, l, x in data["rows"]:
        f = data["files"][i]
        if area not in ("all", f["area"]) or kind not in ("all", t):
            continue
        hay = (k + " " + x + " " + f["path"]).casefold()
        if all(w in hay for w in words):
            score = (
                0
                if k.casefold() == query.casefold()
                else 1
                if words[0] in k.casefold()
                else 2
            )
            hits.append((score, f["path"], l, k, t, x, i))
    hits.sort()
    return dict(
        total=len(hits),
        offset=offset,
        root=data["meta"]["root"],
        scope="Static source references only",
        matches=[
            dict(
                symbol=k,
                kind=t,
                file=p,
                line=l,
                example=x,
                area=data["files"][i]["area"],
                source=data["files"][i]["ts"],
            )
            for _, p, l, k, t, x, i in hits[offset : offset + limit]
        ],
    )


def context(file, line, radius=5):
    if (
        not file.endswith(".js")
        or file not in {f["path"] for f in data["files"]}
        or not 0 <= radius <= 20
    ):
        raise ValueError("Choose an indexed file and radius 0..20")
    root = Path(data["meta"]["root"]).resolve()
    p = (root / file).resolve()
    if not p.is_relative_to(root):
        raise ValueError(file)
    lines = p.read_text(encoding="utf-8-sig").splitlines()
    if not 1 <= line <= len(lines):
        raise ValueError(line)
    return dict(
        file=file,
        line=line,
        lines=[
            f"{i}  {lines[i - 1][:450]}"
            for i in range(max(1, line - radius), min(len(lines), line + radius) + 1)
        ],
    )
