"""Part of test_installer.ps1: run the installed copy's own updater, end to end, against a pretend GitHub on this computer."""
import functools
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

app = Path(sys.argv[1])
sys.path.insert(0, str(app))
os.chdir(app)
import updater as u  # noqa: E402

real, site = u.VERSION, Path(tempfile.mkdtemp())
new = site / "src" / f"growing-stocks-{real}"
shutil.copytree(app, new, ignore=shutil.ignore_patterns("data", "__pycache__"))
with open(new / "requirements.txt", "a", encoding="utf-8") as f:
    f.write("\ncolorama>=0.4\n")  # changed packages: pip has to run too
shutil.make_archive(str(site / f"v{real}"), "zip", site / "src")
(site / "latest").write_text(json.dumps(dict(tag_name=f"v{real}", body="")))
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(site)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_port}"

code = (app / "updater.py").read_text(encoding="utf-8")
(app / "updater.py").write_text(re.sub(r"(?m)^VERSION = .*$", 'VERSION = "0.0.1"', code), encoding="utf-8")
u.VERSION, u.API, u.ZIP = "0.0.1", f"{base}/latest", base + "/{tag}.zip"
job = u.prepare(u.latest()["tag"])
# start() is normally called inside the app and stops that process: point it at the running app, not at this script
running = int(subprocess.check_output(["powershell", "-NoProfile", "-Command",
                                       "(Get-NetTCPConnection -LocalPort 8501 -State Listen)[0].OwningProcess"]))
os.getpid = lambda: running
u.start(job, 8501)
for _ in range(400):
    if u.RESULT.exists():
        break
    time.sleep(1)
res = json.loads(u.RESULT.read_text(encoding="utf-8"))
print(res)
assert res["ok"] and f'VERSION = "{real}"' in (app / "updater.py").read_text(encoding="utf-8")
assert "colorama" in (app / "requirements.txt").read_text(encoding="utf-8")
