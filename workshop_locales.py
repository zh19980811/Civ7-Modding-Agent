import hashlib
import json
import msvcrt
import re
import sys
import time
from pathlib import Path

if not __debug__:
    raise RuntimeError("Checks required")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import settings

base = Path.home() / "AppData/Local/Civ7-Modding-Agent"
base.mkdir(parents=True, exist_ok=True)
p = json.load(sys.stdin.buffer)
if p["apply"] and not settings.workshop_write:
    raise PermissionError("Workshop writes disabled")
item = p["item_id"]
assert 0 < item < 2**64 - 1
langs = ("schinese", "english")
target = p["target"]
if target:
    assert set(target) == set(langs)
    for lang in langs:
        for field, limit in [("title", 128), ("description", 7999)]:
            value = target[lang][field]
            assert (
                value.strip() and "\0" not in value and len(value.encode()) <= limit
            ), field
            if lang == "schinese":
                assert re.search("[\u4e00-\u9fff]", value), field
            else:
                assert re.search("[A-Za-z]{2,}", value) and not re.search(
                    "[\u4e00-\u9fff]{9,}", value
                ), field
        assert "\n" not in target[lang]["title"]
lock = (base / "steam-locales.lock").open("a+b")
lock.seek(0)
msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)

from steam_locale_api import B, I, P, S, U, api, c, call, owner, struct, utils, wait

assert api("ISteamUtils_GetAppID", c.c_uint, P)(utils) == 3688890


# SteamUGC v020, Win64 SteamUGCDetails_t. Require matching item,
# developer tools, consumer game and owner before reading text or updating.
def read(lang):
    q = call("CreateQueryUGCDetailsRequest", U, [P, I], (U * 1)(item), 1)
    assert q and q != 2**64 - 1
    try:
        assert call("SetLanguage", B, [U, S], q, lang.encode())
        assert call("SetReturnLongDescription", B, [U, B], q, True)
        res = wait(call("SendQueryUGCRequest", U, [U], q), 3401, 280)
        assert struct.unpack_from("<Qii", res) == (q, 1, 1), "Query failed"
        buf = c.create_string_buffer(12000)
        assert call("GetQueryUGCResult", B, [U, I, P], q, 0, buf)
        d = buf.raw
        assert (
            struct.unpack_from("<Qiiii", d) == (item, 1, 0, 3688890, 1295660)
            and struct.unpack_from("<Q", d, 8160)[0] == owner
        ), "Wrong owner, game or SDK"

        def field(a, b):
            return d[a:b].split(b"\0")[0].decode().replace("\r\n", "\n")

        return {"title": field(24, 153), "description": field(153, 8153)}, {
            "revision": struct.unpack_from("<I", d, 8172)[0],
            "visibility": struct.unpack_from("<i", d, 8180)[0],
            "sizes": struct.unpack_from("<ii", d, 9492),
        }
    finally:
        call("ReleaseQueryUGCRequest", B, [U], q)


def snapshot():
    a, meta = read("schinese")
    b, m = read("english")
    assert meta == m, "Inconsistent Steam revisions. Preview again."
    return {"schinese": a, "english": b}, meta


before, meta = snapshot()
changed = [l for l in langs if target and before[l] != target[l]]
out = {
    "item_id": item,
    "before": before,
    "meta": meta,
    "target": target,
    "changed": changed,
}
digest = hashlib.sha256(json.dumps(out, sort_keys=True).encode()).hexdigest()
out["preview_sha256"] = digest
if p["apply"]:
    assert target and p["confirm_item_id"] == item and p["preview_sha256"] == digest, (
        "Preview mismatch"
    )
    backups = base / "locales-backups"
    backups.mkdir(exist_ok=True)
    path = backups / f"{item}-{time.time_ns()}.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf8")
    print("Backup", path.name, flush=True)
    out["backup"] = str(path)
    for lang in changed:
        current, now = read(lang)
        assert (
            current == before[lang]
            and now["sizes"] == meta["sizes"]
            and now["visibility"] == meta["visibility"]
        ), "Unexpected change"
        h = call("StartItemUpdate", U, [I, U], 1295660, item)
        assert h and h != 2**64 - 1
        for key, val in [
            ("UpdateLanguage", lang),
            ("Title", target[lang]["title"]),
            ("Description", target[lang]["description"]),
        ]:
            assert call("SetItem" + key, B, [U, S], h, val.encode()), key
        res = wait(call("SubmitItemUpdate", U, [U, S], h, None), 3404, 16)
        assert struct.unpack("<i?3xQ", res) == (1, False, item), repr(res)
        print("Submitted", lang, flush=True)
        for delay in (3, 5, 10, 15):
            time.sleep(delay)
            if read(lang)[0] == target[lang]:
                break
        else:
            raise ValueError("Readback mismatch " + lang)
    out["after"], out["final_meta"] = snapshot()
    assert out["after"] == target and all(
        out["final_meta"][k] == meta[k] for k in ["visibility", "sizes"]
    ), "Final verification failed"
    out["verified"] = True
print("LANG_RESULT " + json.dumps(out))
