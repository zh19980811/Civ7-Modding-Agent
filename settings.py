import os
import re
from pathlib import Path

game_name = "Sid Meier's Civilization VII"
home = Path(
    os.getenv("CIV7_HOME", str(Path.home() / "AppData/Local/Firaxis Games" / game_name))
)
saves = Path(
    os.getenv(
        "CIV7_SAVES",
        str(Path.home() / "Documents/My Games" / game_name / "Saves/Single"),
    )
)


def steam_exe():
    if os.getenv("CIV7_STEAM"):
        return Path(os.environ["CIV7_STEAM"])
    if os.name == "nt":
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
                return Path(winreg.QueryValueEx(k, "SteamExe")[0])
        except OSError:
            pass
    return (
        Path(os.getenv("ProgramFiles(x86)", "C:/Program Files (x86)"))
        / "Steam/steam.exe"
    )


steam = steam_exe()
enabled = os.name == "nt" and os.getenv("CIV7_ENABLE_LIVE") == "1"


def validate(age, types, babel):
    if age not in ("AGE_ANTIQUITY", "AGE_EXPLORATION", "AGE_MODERN"):
        raise ValueError("Unknown age")
    if not 1 <= len(types) <= 32 or not all(
        re.fullmatch(r"WONDER_[A-Z0-9_]{1,100}", x) for x in types
    ):
        raise ValueError("Use 1 to 32 WONDER_* IDs")
    if babel and (age != "AGE_ANTIQUITY" or types != ["WONDER_ZH_BABEL"]):
        raise ValueError("Babel requires Antiquity and WONDER_ZH_BABEL only")
    if (
        not enabled
        or steam.name.lower() != "steam.exe"
        or not steam.is_absolute()
        or not saves.is_absolute()
        or saves.name.lower() != "single"
    ):
        raise RuntimeError("Check live mode and paths")


workshop_write = os.name == "nt" and os.getenv("CIV7_ENABLE_WORKSHOP_WRITE") == "1"


def uploader_dir():
    """Locate the installed Civ VII development tools, including other Steam libraries."""
    override = os.getenv("CIV7_UPLOADER_DIR")
    if override:
        candidates = [Path(override)]
    else:
        roots = [steam.parent]
        vdf = steam.parent / "steamapps/libraryfolders.vdf"
        if vdf.is_file():
            paths = re.findall(
                r'"path"\s+"([^"]+)"',
                vdf.read_text(encoding="utf-8-sig", errors="replace"),
                re.IGNORECASE,
            )
            roots.extend(Path(p.replace("\\\\", "\\")) for p in paths)
        candidates = [
            p
            / "steamapps/common"
            / (game_name + " Development Tools")
            / "SteamWorkshopUploader/Win64"
            for p in roots
        ]
    return next(
        (
            p
            for p in candidates
            if p.is_absolute() and (p / "steam_api64.dll").is_file()
        ),
        None,
    )
