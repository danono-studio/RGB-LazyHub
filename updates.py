"""Finds out whether a newer version has been published. Nothing is downloaded or installed."""
import json
import os
import re
import subprocess

from engine import APP_VERSION, system_program

REPOSITORY = "danono-studio/RGB-LazyHub"
PAGE = f"https://github.com/{REPOSITORY}/releases/latest"
FIRST_SEC, EVERY_SEC, RETRY_SEC = 20, 24 * 3600, 3600


def parse(version):
    """(1, 3, 0) for "v1.3.0", or None for anything else."""
    match = re.fullmatch(r"v?(\d{1,4})\.(\d{1,4})\.(\d{1,4})", version, re.ASCII) if isinstance(version, str) else None
    return match and tuple(map(int, match.groups()))


def is_newer(version):
    return (parse(version) or ()) > parse(APP_VERSION)


def latest_version():
    """Newest published version, such as "1.3.0", or None when GitHub could not be asked.
    Windows' own curl is used, because Python's web modules would stay in memory from then on."""
    windows = os.path.dirname(system_program())
    # -q and the empty environment: RGB Hub can run as administrator, and curl would follow the user's settings
    command = [system_program("curl.exe"), "-q", "--silent", "--fail", "--location", "--proto", "=https",
               "--proto-redir", "=https", "--max-time", "20", "--max-filesize", "1000000", "--user-agent", "RGB-Hub",
               f"https://api.github.com/repos/{REPOSITORY}/releases/latest"]
    try:
        r = subprocess.run(command, capture_output=True, timeout=30, env={"SystemRoot": windows}, cwd=windows,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        version = parse(json.loads(r.stdout)["tag_name"]) if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        return None
    return version and ".".join(map(str, version))


def open_page():
    """Through Explorer, so that the browser does not run as administrator when RGB Hub does."""
    subprocess.Popen([os.path.join(os.path.dirname(system_program()), "explorer.exe"), PAGE])
