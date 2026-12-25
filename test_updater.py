"""Self-check for the one-click app update, on throwaway copies with a pretend GitHub. Run: python test_updater.py"""
import http.server
import json
import os
import shutil
import subprocess
import tempfile
import threading
import zipfile
from functools import partial
from pathlib import Path

import updater as u

T = Path(tempfile.mkdtemp())
SITE, SRC = T / "site", T / "src"
SITE.mkdir(), SRC.mkdir()


def git(*a, cwd=SRC):
    r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def release(tag, app, extra=None):
    for f, text in {"app.py": app, "launch.pyw": "", "updater.py": "", "requirements.txt": "requests\n", **(extra or {})}.items():
        (SRC / f).write_text(text)
    git("add", "-A"), git("commit", "-qm", tag), git("tag", tag)
    with zipfile.ZipFile(SITE / f"{tag}.zip", "w") as z:
        for f in git("ls-files").splitlines():
            z.write(SRC / f, f"app-{tag}/{f}")
        z.writestr(f"app-{tag}/data/trades.csv", "a release must never overwrite this")


git("init", "-q", "-b", "main")
release("v1.0.0", "one")
release("v1.1.0", "two", {"new.py": "added"})
release("v1.2.0", "BROKEN")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(SITE)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_port}"
u.GIT, u.ZIP, u.API, u.VERSION = str(SRC), base + "/{tag}.zip", base + "/latest", "1.0.0"


def check(tag):  # stands in for loading the whole app
    if (u.HERE / "app.py").read_text() == "BROKEN":
        raise u.UpdateError("doesn't start")


u._check = check


def install(kind):
    """A v1.0.0 copy with a user's data in it."""
    here = T / f"{kind}-{len(list(T.iterdir()))}"
    if kind == "git":
        git("clone", "-q", "-b", "v1.0.0", str(SRC), str(here), cwd=T)
    else:
        with zipfile.ZipFile(SITE / "v1.0.0.zip") as z:
            z.extractall(here)
        inner = here / "app-v1.0.0"
        for p in inner.iterdir():
            shutil.move(p, here / p.name)
    (here / "data").mkdir(exist_ok=True)
    (here / "data" / "trades.csv").write_text("my trades")
    (here / ".env").write_text("my key")
    u.HERE, u.DATA = here, here / "data"
    u.WORK, u.BACKUPS, u.RESULT = u.DATA / "app_update", u.DATA / "backups", u.DATA / "app_update.json"
    return here


def refused(tag, words):
    try:
        u.prepare(tag)
    except u.UpdateError as e:
        assert words in str(e), e
        assert (u.HERE / "data" / "trades.csv").read_text() == "my trades"
    else:
        raise AssertionError(f"should have refused: {words}")


for kind in ("zip", "git"):
    for tag, app, ok in (("v1.1.0", "two", True), ("v1.2.0", "one", False)):
        here = install(kind)
        (here / "__pycache__").mkdir()
        (here / "__pycache__" / "app.old.pyc").write_text("compiled from the version before")
        job = u.prepare(tag)
        assert (here / "app.py").read_text() == "one", "prepare must not change the app"
        res = u.apply(job)
        assert res["ok"] == ok and (here / "app.py").read_text() == app, (kind, tag, res)
        assert not (here / "__pycache__").exists(), "python could load the old version from it"
        assert (here / "data" / "trades.csv").read_text() == "my trades" and (here / ".env").read_text() == "my key"
        assert (Path(job["backup"]) / "data" / "trades.csv").read_text() == "my trades"
        if kind == "git":
            assert git("status", "--porcelain", "--untracked-files=no", cwd=here) == ""

    # packages that can't be installed: the old code is never touched
    here = install(kind)
    job = {**u.prepare("v1.1.0"), "requirements": "this-package-does-not-exist-rising==9.9.9\n"}
    res = u.apply(job)
    assert not res["ok"] and "packages" in res["error"] and (here / "app.py").read_text() == "one", res
    refused("v9.9.9", "couldn't")
    refused("v1.1.0; rm", "unexpected")

here = install("git")
(here / "app.py").write_text("edited by me")
refused("v1.1.0", "changed some")
assert (here / "app.py").read_text() == "edited by me"
git("commit", "-qam", "mine", cwd=here)
refused("v1.1.0", "own commits")

# when the button appears
for tag, have, want in (("v1.10.0", "1.9.0", True), ("v1.1.0", "1.1.0", False), ("v1.0.0", "1.1.0", False), ("nightly", "1.0.0", False)):
    (SITE / "latest").write_text(json.dumps(dict(tag_name=tag, body="notes")))
    u.VERSION = have
    assert bool(u.latest()) == want, (tag, have)
srv.shutdown(), srv.server_close()
assert u.latest() is None  # offline
os.chdir(Path(__file__).parent)
shutil.rmtree(T, ignore_errors=True)
print("app update ok")
