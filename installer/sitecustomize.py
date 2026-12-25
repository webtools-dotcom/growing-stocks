"""For the installed app's private Python only: ignore packages from any other Python on this computer."""
import os
import site
import sys

os.environ["PYTHONNOUSERSITE"] = "1"  # for the processes the app starts
sys.path[:] = [p for p in sys.path if p != site.getusersitepackages()]
