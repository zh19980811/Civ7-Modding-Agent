import ctypes as c
import os
import struct
import time
from pathlib import Path

import settings

if not __debug__:
    raise RuntimeError("Checks required")
os.environ.setdefault("WINDIR", os.environ["SYSTEMROOT"])
os.environ.setdefault(
    "COMSPEC", str(Path(os.environ["SYSTEMROOT"]) / "System32/cmd.exe")
)
os.environ.setdefault("ProgramFiles", os.environ["SYSTEMDRIVE"] + "/Program Files")
os.environ.setdefault(
    "ProgramFiles(x86)", os.environ["SYSTEMDRIVE"] + "/Program Files (x86)"
)
directory = settings.uploader_dir()
if not directory or struct.calcsize("P") != 8:
    raise RuntimeError(
        "Install Civilization VII Development Tools and use 64-bit Python. Check CIV7_UPLOADER_DIR."
    )
os.chdir(directory)
dll = c.CDLL(str(Path.cwd() / "steam_api64.dll"))
U, I, P, B, S = c.c_uint64, c.c_int, c.c_void_p, c.c_bool, c.c_char_p


def api(name, ret, *types):
    f = getattr(dll, "SteamAPI_" + name)
    f.restype = ret
    f.argtypes = types
    return f


err = c.create_string_buffer(1024)
assert api("InitFlat", I, P)(err) == 0, err.value
import atexit

atexit.register(api("Shutdown", None))
ugc = api("SteamUGC_v020", P)()
utils = api("SteamUtils_v010", P)()
user = api("SteamUser_v023", P)()
owner = api("ISteamUser_GetSteamID", U, P)(user)
assert api("ISteamUser_BLoggedOn", B, P)(user)


def call(n, t, types, *args):
    return api("ISteamUGC_" + n, t, P, *types)(ugc, *args)


def wait(h, cb, size):
    assert h
    fail = B()
    for i in range(1800):
        api("RunCallbacks", None)()
        if api("ISteamUtils_IsAPICallCompleted", B, P, U, P)(utils, h, c.byref(fail)):
            break
        time.sleep(0.2)
    else:
        raise TimeoutError(h)
    buf = c.create_string_buffer(size)
    assert (
        not fail.value
        and api("ISteamUtils_GetAPICallResult", B, P, U, P, I, I, P)(
            utils, h, buf, size, cb, c.byref(fail)
        )
        and not fail.value
    )
    return buf.raw
