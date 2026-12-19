import json
import secrets
import shutil
import subprocess
import sys
import time
from pathlib import Path

base = Path(__file__).resolve().parent
sys.path.insert(0, str(base))
from settings import home, saves, steam, validate

probe = home / "Mods" / "a-wonder-qa-temporary"


def running():
    return "Civ7_Win64" in subprocess.check_output(
        ["tasklist.exe", "/FI", "IMAGENAME eq Civ7_Win64*", "/NH"],
        creationflags=subprocess.CREATE_NO_WINDOW,
    ).decode(errors="replace")


def run(age, types, babel=False):
    validate(age, types, babel)
    if (
        age not in ["AGE_ANTIQUITY", "AGE_EXPLORATION", "AGE_MODERN"]
        or running()
        or probe.exists()
    ):
        raise RuntimeError("Game running or probe exists, no changes made")
    token = "C7QA" + secrets.token_hex(5)
    seed = secrets.randbelow(900000000) + 10000000
    folder = base / "runs" / token
    folder.mkdir(parents=True)
    if (
        not steam.is_file()
        or not (home / "Mods").is_dir()
        or not (saves / "auto").is_dir()
    ):
        raise FileNotFoundError(saves)
    if saves.resolve() != saves or any(f.resolve() != f for f in saves.rglob("*")):
        raise RuntimeError("Save links unsupported")
    for name in ("auto", "quick"):
        if (saves / name).is_dir():
            shutil.copytree(saves / name, folder / name)
            for f in (saves / name).rglob("*"):
                if (
                    f.is_file()
                    and (folder / f.relative_to(saves)).read_bytes() != f.read_bytes()
                ):
                    raise RuntimeError("Backup mismatch")
    info = {
        "token": token,
        "seed": seed,
        "age": age,
        "types": types,
        "babel": babel,
        "time": time.time(),
    }
    (folder / "run.json").write_text(json.dumps(info))
    print(info, flush=True)
    files = {
        "probe.modinfo": """<Mod id="a-wonder-qa-temporary" version="1" xmlns="ModInfo">
    <Properties><Name>Wonder QA temporary</Name><Description>One test only</Description><Authors>Local</Authors><AffectsSavedGames>0</AffectsSavedGames></Properties>
    <ActionCriteria><Criteria id="always"><AlwaysMet/></Criteria></ActionCriteria>
    <ActionGroups>"""
        + "".join(
            f'<ActionGroup id="qa-{scope}" scope="{scope}" criteria="always"><Properties><LoadOrder>-900</LoadOrder></Properties><Actions><UIScripts><Item>{scope}.js</Item></UIScripts></Actions></ActionGroup>'
            for scope in ("shell", "game")
        )
        + "</ActionGroups></Mod>"
    }
    for name in ("shell.js", "game.js"):
        files[name] = (
            (base / name)
            .read_text(encoding="utf-8-sig")
            .replace("__RUN__", token)
            .replace("__SEED__", str(seed))
            .replace("__AGE__", age)
            .replace("__EXPIRE__", str(int(time.time() + 120) * 1000))
        )
    files["game.js"] = files["game.js"].replace("__TYPES__", json.dumps(types))
    if babel:
        files["game.js"] = (
            (base / "babel.js")
            .read_text(encoding="utf-8-sig")
            .replace("__RUN__", token)
            .replace("__SEED__", str(seed))
            .replace("__EXPIRE__", str(int(time.time() + 120) * 1000))
        )
        files["probe.modinfo"] = files["probe.modinfo"].replace(
            "</ActionGroups>",
            """<ActionGroup id="qa-fast" scope="game" criteria="always"><Properties><LoadOrder>9900</LoadOrder></Properties><Actions><UpdateDatabase><Item>test.sql</Item></UpdateDatabase></Actions></ActionGroup></ActionGroups>""",
        )
        files["test.sql"] = (
            "UPDATE Constructibles SET Cost=1, RequiresUnlock=0 WHERE ConstructibleType='WONDER_ZH_BABEL'; DELETE FROM ProgressionTreeNodeUnlocks WHERE TargetType='WONDER_ZH_BABEL';"
        )
    probe.mkdir()
    try:
        for name, value in files.items():
            (probe / name).write_bytes(value.encode())
        if running():
            raise RuntimeError("Game started during backup")
        subprocess.Popen([str(steam), "-applaunch", "1295660"])
        seen = set()
        for i in range(125):
            time.sleep(2)
            for log in ("UI", "Modding", "Startup", "Database"):
                f = home / "Logs" / (log + ".log")
                if not f.exists() or f.stat().st_mtime < info["time"]:
                    continue
                text = f.read_text(encoding="utf8", errors="replace")
                (folder / f.name).write_text(text, encoding="utf8")
                for line in text.splitlines():
                    if (
                        any(
                            x in line
                            for x in (
                                token,
                                "Start Age:",
                                "FinalShutdown end",
                                "AppStateMainMenu::Begin",
                                "[gameplay]: Passed",
                                "qa-shell",
                                "qa-game",
                            )
                        )
                        and line not in seen
                    ):
                        print(line[:480], flush=True)
                        seen.add(line)
            if any("FinalShutdown end" in l for l in seen) or (
                i > 20 and not running()
            ):
                break
            if i > 60 and not any("Start Age:" in l for l in seen):
                break
    finally:
        for name, value in files.items():
            f = probe / name
            if f.exists() and f.read_bytes() == value.encode():
                f.unlink()
        probe.rmdir()
    if any(token + " CHECKED" in l or token + " READY" in l for l in seen):
        (folder / "verified").touch()
    if any(token + " EXIT" in l for l in seen) and any(
        "FinalShutdown end" in l for l in seen
    ):
        for _ in range(15):
            if not running():
                break
            time.sleep(1)
        from restore_auto import restore

        if not restore(folder, folder):
            raise RuntimeError("Check auto backup in " + str(folder))
        (folder / "restored").touch()
    print("Probe removed", token, flush=True)


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[3:], sys.argv[2] == "babel")
