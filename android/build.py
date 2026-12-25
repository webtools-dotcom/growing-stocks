"""Build android/rising.apk with the Android SDK's own tools (no Gradle). Needs Android Studio.

    python android/build.py

The signing key is made once in ~/.rising-android and must be kept: Android only installs an update over the old app
if both carry the same key."""
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from updater import VERSION  # noqa: E402

SDK = Path(os.environ.get("ANDROID_HOME") or Path(os.environ["LOCALAPPDATA"]) / "Android" / "Sdk")
JAVA = Path(os.environ.get("JAVA_HOME") or r"C:\Program Files\Android\Android Studio\jbr")
TOOLS = sorted((SDK / "build-tools").iterdir(), key=lambda p: [int(x) for x in re.findall(r"\d+", p.name)])[-1]
JAR = SDK / "platforms" / "android-35" / "android.jar"
KEYS = Path.home() / ".rising-android"


def run(tool, *args):
    subprocess.run([str(tool), *map(str, args)], check=True, env={**os.environ, "JAVA_HOME": str(JAVA), "PATH": f"{JAVA / 'bin'}{os.pathsep}{os.environ['PATH']}"})


def key():
    ks, pw = KEYS / "rising.jks", KEYS / "password.txt"
    if not ks.exists():
        KEYS.mkdir(exist_ok=True)
        pw.write_text(secrets.token_urlsafe(24))
        run(JAVA / "bin" / "keytool.exe", "-genkeypair", "-keystore", ks, "-storepass:file", pw, "-alias", "rising", "-keyalg", "RSA", "-keysize", "3072",
            "-validity", "20000", "-dname", "CN=Rising Stocks Terminal")
    return ks, pw


def main():
    major, minor, patch = (int(x) for x in VERSION.split("."))
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        (t / "assets").mkdir()
        for f in ("index.html", "mono.ttf", "mono-bold.ttf"):
            shutil.copy2(HERE / f, t / "assets")
        run(TOOLS / "aapt2.exe", "compile", "--dir", HERE / "res", "-o", t / "res.zip")
        run(TOOLS / "aapt2.exe", "link", "-o", t / "a.apk", "-I", JAR, "--manifest", HERE / "AndroidManifest.xml", "-A", t / "assets", "--min-sdk-version", 26,
            "--target-sdk-version", 34, "--version-code", major * 10000 + minor * 100 + patch, "--version-name", VERSION, t / "res.zip")
        run(JAVA / "bin" / "javac.exe", "--release", "17", "-nowarn", "-cp", JAR, "-d", t / "classes", HERE / "Main.java")
        run(TOOLS / "d8.bat", "--release", "--min-api", 26, "--lib", JAR, "--output", t, *(t / "classes").rglob("*.class"))
        import zipfile
        with zipfile.ZipFile(t / "a.apk", "a", zipfile.ZIP_DEFLATED) as z:
            z.write(t / "classes.dex", "classes.dex")
        run(TOOLS / "zipalign.exe", "-f", 4, t / "a.apk", t / "b.apk")
        ks, pw = key()
        run(TOOLS / "apksigner.bat", "sign", "--v4-signing-enabled", "false", "--ks", ks, "--ks-pass", f"file:{pw}", "--out", HERE / "rising.apk", t / "b.apk")
    run(TOOLS / "apksigner.bat", "verify", HERE / "rising.apk")
    print(f"{HERE / 'rising.apk'}: {(HERE / 'rising.apk').stat().st_size / 1e3:.0f} KB, version {VERSION}")


if __name__ == "__main__":
    main()
