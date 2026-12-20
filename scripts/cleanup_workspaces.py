"""Deletes old scan workspaces and temporary uploads.   python scripts/cleanup_workspaces.py [--hours 6] [--all]
Workspaces are normally removed right after a scan; this cleans up after crashes or a stopped server."""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend.config import Config  # noqa: E402
from backend.integrations.github.client import remove_tree  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("--hours", type=float, default=6, help="delete items older than this many hours")
parser.add_argument("--all", action="store_true", help="delete everything, whatever its age")
args = parser.parse_args()

storage = Path(Config.STORAGE_DIR)
cutoff = time.time() - args.hours * 3600
removed = 0
for folder in ("scan-workspaces", "temp"):
    base = storage / folder
    if not base.is_dir():
        continue
    for item in base.iterdir():
        if item.name == ".gitkeep" or not (args.all or item.stat().st_mtime < cutoff):
            continue
        remove_tree(item) if item.is_dir() else item.unlink()
        removed += 1
        print("deleted", item)
print(f"Done. {removed} item(s) removed.")
