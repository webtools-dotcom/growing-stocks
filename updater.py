"""One-click app update: "a new version is out" -> back up -> install -> reopen, or put the old version back.

The app calls latest() and prepare() while it is still running, so most problems show up before anything is touched.
start() then hands over to a separate process (this file, run as a script), because Windows can't replace packages
the running app is using. That process stops the app, updates, checks the new version loads, and reopens it.
data/ and .env are never part of an update.

Releasing: set VERSION to the new number, commit, then publish a GitHub release tagged v<VERSION>.
"""
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import requests

from safeio import read_json, save_json

VERSION = "1.3.0"
REPO = "webtools-dotcom/growing-stocks"
API = f"https://api.github.com/repos/{REPO}/releases/latest"  # published releases only: never a draft or pre-release
GIT = f"https://github.com/{REPO}.git"
ZIP = f"https://github.com/{REPO}/archive/refs/tags/{{tag}}.zip"

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
WORK, BACKUPS, RESULT = DATA / "app_update", DATA / "backups", DATA / "app_update.json"
# what can't be downloaded again; an update doesn't touch data/, so this copy is only a safety net
PERSONAL = ["trades.csv", "notes.csv", "watchlist.txt", "portfolio_ignore.txt", "positions.csv", "plan.json", "monthly_picks.csv",
            "settings.json", "rising_history.csv", "thesis"]
KEEP = {"data", ".env", ".git", ".venv"}  # never overwritten by a downloaded version
QUIET = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class UpdateError(Exception):
    """A reason the update can't go ahead, in words for the user."""


def number(v):
    """'v1.10.0' -> (1, 10, 0); None for anything that isn't a plain version."""
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", str(v or "").strip())
    return tuple(map(int, m.groups())) if m else None


def latest():
    """-> dict(tag, notes) when a newer version is published, else None (also when offline)."""
    try:
        r = requests.get(API, timeout=4, headers={"Accept": "application/vnd.github+json"})
        r.raise_for_status()
        j = r.json()
        new = number(j.get("tag_name"))
    except (requests.RequestException, ValueError, AttributeError):
        return None
    return dict(tag=j["tag_name"].strip(), notes=j.get("body") or "") if new and new > number(VERSION) else None


def _run(*cmd, timeout=120):
    return subprocess.run(cmd, cwd=HERE, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
                          creationflags=QUIET, stdin=subprocess.DEVNULL, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})


def git(*a, **kw):
    return _run("git", *a, **kw)


def _tail(r):
    return ((r.stderr or "") + (r.stdout or "")).strip()[-300:]


def prepare(tag):
    """Get the new version and back up, without changing the app. -> the job for start(). Raises UpdateError."""
    if not number(tag):
        raise UpdateError(f"unexpected version name: {tag}")
    try:
        job = _prepare_git(tag) if (HERE / ".git").exists() else _prepare_zip(tag)
        job["backup"] = str(_backup(tag))
        return job
    except (OSError, requests.RequestException, zipfile.BadZipFile, subprocess.TimeoutExpired) as e:
        raise UpdateError(f"couldn't get the new version: {str(e)[:200]}") from e


def _prepare_git(tag):
    if not shutil.which("git"):
        raise UpdateError("this copy was installed with git, but git isn't on this computer's PATH")
    changed = git("status", "--porcelain", "--untracked-files=no")
    if changed.returncode:
        raise UpdateError(f"git can't read this folder: {_tail(changed)}")
    if changed.stdout.strip():
        raise UpdateError("you have changed some of the app's own files, and updating could overwrite your changes. "
                          "commit or undo them first: " + ", ".join(ln[3:] for ln in changed.stdout.splitlines()[:5]))
    r = git("fetch", GIT, f"refs/tags/{tag}:refs/tags/{tag}")
    if r.returncode:
        raise UpdateError(f"couldn't download {tag}: {_tail(r)}")
    if git("merge-base", "--is-ancestor", "HEAD", tag).returncode:
        raise UpdateError(f"this copy has its own commits that aren't in {tag}, so it has to be merged by hand with git")
    return dict(tag=tag, kind="git", old=git("rev-parse", "HEAD").stdout.strip(),
                requirements=git("show", f"{tag}:requirements.txt").stdout)


def _prepare_zip(tag):
    shutil.rmtree(WORK, ignore_errors=True)
    WORK.mkdir(parents=True)
    with requests.get(ZIP.format(tag=tag), stream=True, timeout=30) as r:
        r.raise_for_status()
        with open(WORK / "new.zip", "wb") as f:
            for part in r.iter_content(1 << 16):
                f.write(part)
    with zipfile.ZipFile(WORK / "new.zip") as z:
        if z.testzip():
            raise UpdateError("the download was damaged. try again")
        z.extractall(WORK / "new")
    root = next((p for p in (WORK / "new").iterdir() if p.is_dir()), None)
    if not root or not all((root / f).exists() for f in ("app.py", "launch.pyw", "updater.py", "requirements.txt")):
        raise UpdateError("the download doesn't look like this app")
    return dict(tag=tag, kind="zip", root=str(root), requirements=(root / "requirements.txt").read_text(encoding="utf-8"))


def _backup(tag):
    to = BACKUPS / f"before-{tag}-{time.strftime('%Y%m%d-%H%M%S')}"
    to.mkdir(parents=True)
    for name in PERSONAL:
        src = DATA / name
        if src.is_dir():
            shutil.copytree(src, to / "data" / name)
        elif src.exists():
            (to / "data").mkdir(exist_ok=True)
            shutil.copy2(src, to / "data" / name)
    return to


def start(job, port):
    """Hand over to the separate process that stops this app, updates it and opens it again on the same port."""
    WORK.mkdir(parents=True, exist_ok=True)
    save_json(WORK / "job.json", {**job, "port": port, "pid": os.getpid()})
    RESULT.unlink(missing_ok=True)
    with open(WORK / "update.log", "w", encoding="utf-8") as log:
        subprocess.Popen([sys.executable, str(HERE / "updater.py")], cwd=HERE, stdout=log, stderr=subprocess.STDOUT,
                         stdin=subprocess.DEVNULL, env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"},
                         **(dict(creationflags=QUIET) if os.name == "nt" else dict(start_new_session=True)))


def _files(root):
    for p in Path(root).rglob("*"):
        rel = p.relative_to(root)
        if p.is_file() and rel.parts[0] not in KEEP:
            yield p, rel


def _copy(root, to):
    for p, rel in _files(root):
        dst = Path(to) / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_name(dst.name + ".new")
        shutil.copy2(p, tmp)
        os.replace(tmp, dst)


def _forget_compiled():
    """Python reuses its compiled copy of a file when size and time (in seconds) match, so it could load the old version."""
    shutil.rmtree(HERE / "__pycache__", ignore_errors=True)


def _swap(job):
    """Put the new code in place."""
    if job["kind"] == "git":
        r = git("merge", "--ff-only", job["tag"])
        if r.returncode:
            raise UpdateError(_tail(r))
        return
    for p, rel in _files(job["root"]):  # keep the old code: _undo() needs it
        if (HERE / rel).exists():
            dst = Path(job["backup"]) / "code" / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(HERE / rel, dst)
    _copy(job["root"], HERE)


def _undo(job):
    if job["kind"] == "git":
        r = git("reset", "--keep", job["old"])  # --keep: never throws away a file edited in the meantime
        if r.returncode:
            raise UpdateError(_tail(r))
    elif (Path(job["backup"]) / "code").exists():
        _copy(Path(job["backup"]) / "code", HERE)


def _check(tag):
    """Does the new version load on this computer?"""
    r = _run(sys.executable, "-c", "import ast, pathlib; ast.parse(pathlib.Path('app.py').read_text(encoding='utf-8')); "
             "import streamlit, viz, rising, portfolio, monthly, breakouts, longterm, insights, brief, updater; print(updater.VERSION)", timeout=600)
    if r.returncode:
        raise UpdateError(f"the new version doesn't start here: {(_tail(r).splitlines() or ['no reason given'])[-1]}")
    if number(r.stdout.split()[-1]) != number(tag):
        raise UpdateError(f"{tag} says it is version {r.stdout.split()[-1]}")


def apply(job):
    """-> dict(ok, tag, error). The old version is back in place whenever ok is False."""
    swapped = False
    try:
        if job["requirements"].split() != (HERE / "requirements.txt").read_text(encoding="utf-8").split():
            print("installing packages")
            WORK.mkdir(parents=True, exist_ok=True)
            want = WORK / "requirements.txt"
            want.write_text(job["requirements"], encoding="utf-8")
            r = _run(sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "-r", str(want), timeout=1800)
            if r.returncode:
                raise UpdateError(f"couldn't install the packages it needs: {_tail(r)}")
        print("putting the new version in place")
        swapped = True
        _swap(job)
        _forget_compiled()
        _check(job["tag"])
        return dict(ok=True, tag=job["tag"], error="")
    except Exception as e:  # whatever went wrong, the user must get a working app back
        print("failed:", e)
        err = str(e)[:400]
        if swapped:
            try:
                _undo(job)
                _forget_compiled()
            except Exception as e2:
                err += f" · the old version couldn't be put back by itself ({str(e2)[:150]}); your data is safe in {job['backup']}"
        return dict(ok=False, tag=job["tag"], error=err)


def main():
    job = read_json(WORK / "job.json")
    if not job:
        sys.exit("run from the app: click the update button")
    time.sleep(3)  # let the page show its "updating" message first
    try:
        os.kill(job["pid"], signal.SIGTERM)
    except OSError:
        pass  # already closed
    time.sleep(2)
    try:
        res = apply(job)
        save_json(RESULT, res)
        print(res)
    finally:
        subprocess.Popen([sys.executable, str(HERE / "launch.pyw"), "--port", str(job["port"])], cwd=HERE,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         **(dict(creationflags=QUIET) if os.name == "nt" else dict(start_new_session=True)))


if __name__ == "__main__":
    main()
