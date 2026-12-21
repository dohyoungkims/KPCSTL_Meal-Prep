"""Read the single roster tab during a Pages build and emit only validated public fields."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from urllib.parse import urlencode
from urllib.request import urlopen

SOURCE = "https://docs.google.com/spreadsheets/d/{}/gviz/tq?"
PUBLIC = "https://dohyoungkims.github.io/KPCSTL_Meal-Prep/schedule.json"
DEST = Path("site/schedule.json")


def fetch(url):
    with urlopen(url, timeout=20) as response:
        result = response.read(100001)
    if not result or len(result) > 100000:
        raise ValueError("Invalid data length")
    return result


def refresh():
    key = os.environ.get("MEAL_SHEET_ID", "")
    if not re.fullmatch(r"[a-zA-Z0-9_-]{20,120}", key):
        sys.exit("Configure the Google Sheet identifier in repository secrets.")
    query = urlencode({"tqx": "out:csv", "sheet": "데이터(편집)", "range": "A1:F53", "headers": 1})
    # Never put unfiltered rows, response bodies, or source URLs in a build log or artifact.
    with TemporaryDirectory() as directory:
        raw = Path(directory) / "input.csv"
        for attempt in range(3):
            try:
                raw.write_bytes(fetch(SOURCE.format(key) + query))
                break
            except Exception:
                if attempt == 2:
                    sys.exit("Roster unavailable. Keeping the last published calendar.")
                time.sleep(3)
        subprocess.run([sys.executable, "scripts/export_schedule.py", "--csv", str(raw),
                        "--output", str(DEST)], check=True)
    if os.environ.get("GITHUB_EVENT_NAME") == "schedule":
        try:
            if json.loads(fetch(PUBLIC)) == json.loads(DEST.read_bytes()):
                print("Published calendar is current.")
                return
        except Exception:
            pass
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as fields:
            print("publish=true", file=fields)
    print("Public schedule validated for publication.")


if __name__ == "__main__":
    refresh()
