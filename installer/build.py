"""Run from the repository root with Python 3.11+ on Windows x64."""

import hashlib
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

root = Path.cwd()
build = root / "build"
dist = root / "dist"
build.mkdir(exist_ok=True)
dist.mkdir(exist_ok=True)


def download(name, url):
    dest = build / name
    if not dest.exists():
        urllib.request.urlretrieve(url, dest)
    return dest


py = download(
    "python.zip",
    "https://www.python.org/ftp/python/3.13.12/python-3.13.12-embed-amd64.zip",
)
if (
    hashlib.sha256(py.read_bytes()).hexdigest()
    != "76f238f606250c87c6beac75dccd35ee99070a13490555936abb6cb64ecce3d0"
):
    raise ValueError("Python archive mismatch")
node = Path(shutil.which("node.exe"))
v = subprocess.check_output([node, "--version"], text=True).strip()
lic = download(
    "NODE-LICENSE", "https://raw.githubusercontent.com/nodejs/node/" + v + "/LICENSE"
)
if not (build / "deps/mcp").exists():
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--target",
            "build/deps",
            "--python-version",
            "3.13",
            "--only-binary=:all:",
            "--no-compile",
            "mcp==1.30.0",
            "tomlkit==0.15.3",
        ],
        check=True,
    )
with zipfile.ZipFile(
    build / "app.zip", "w", compression=zipfile.ZIP_DEFLATED, compresslevel=4
) as z:
    with zipfile.ZipFile(py) as src:
        for k in src.namelist():
            if k.endswith("._pth"):
                z.writestr(
                    k,
                    "python313.zip\n.\ndeps\ndeps/win32\ndeps/win32/lib\ndeps/pywin32_system32\n",
                )
            else:
                z.writestr(k, src.read(k))
    for file in (build / "deps").rglob("*"):
        rel = file.relative_to(build / "deps")
        if (
            file.is_file()
            and rel.parts[0] != "bin"
            and "__pycache__" not in rel.parts
            and file.suffix not in (".pyc", ".exe", ".chm")
        ):
            z.write(file, "deps/" + rel.as_posix())
    for k in [
        "server.py",
        "steam_locale_api.py",
        "workshop_locales.py",
        "WORKSHOP.md",
        "run.py",
        "settings.py",
        "restore_auto.py",
        "search_index.py",
        "babel.js",
        "shell.js",
        "game.js",
        "scan.cjs",
        "README.md",
        "installer/configure.py",
        "installer/probe.py",
    ]:
        z.write(k, Path(k).name)
    for k in ["LICENSE", "dist/acorn.js", "package.json"]:
        z.write("node_modules/acorn/" + k)
    z.write(node, "node.exe")
    z.write(lic, "NODE-LICENSE")
if "--pack" in sys.argv:
    sys.exit()
csc = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
exe = dist / "Civ7-Modding-Agent-Setup-x64.exe"
subprocess.run(
    [
        str(csc),
        "/nologo",
        "/target:winexe",
        "/platform:x64",
        "/optimize+",
        "/r:System.IO.Compression.dll",
        "/r:System.IO.Compression.FileSystem.dll",
        "/resource:" + str(build / "app.zip") + ",payload",
        "/codepage:65001",
        "/out:" + str(exe),
        str(root / "installer" / "Setup.cs"),
    ],
    check=True,
)
sha = hashlib.sha256(exe.read_bytes()).hexdigest()
(dist / "SHA256SUMS.txt").write_text(sha + "  " + exe.name + "\n")
print(sha, exe.stat().st_size)
