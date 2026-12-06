"""Submit and resume one prepared Atlas draft. Reads the key from the Mac keychain or environment."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


BASE = "https://api.atlas.worldlabs.ai/api/v2"


def configured_key():
    value = os.environ.get("WLT_API_KEY")
    if value:
        return value
    lookup = subprocess.run(["security", "find-generic-password", "-s", "worldlabs-atlas", "-w"],
                            capture_output=True, text=True)
    return lookup.stdout.strip() if lookup.returncode == 0 else ""


def api(path, headers, body=None):
    try:
        with urlopen(Request(BASE + path, headers=headers, data=body), timeout=90) as response:
            return json.load(response)
    except HTTPError as error:
        raise SystemExit(f"Atlas returned HTTP {error.code} for {path}; the request and credential were not printed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("draft", type=Path)
    args = parser.parse_args()
    raw = args.draft.read_bytes()
    draft = json.loads(raw)
    if draft.get("refine") is not False or not 2 <= len(draft.get("posedFrames", [])) <= 32:
        parser.error("Only a 2–32 frame draft request is supported")
    key = configured_key()
    if not key:
        parser.error("Configure WLT_API_KEY or the worldlabs-atlas macOS Keychain item")
    state = args.draft.with_suffix(".operation.json")
    digest = hashlib.sha256(raw).hexdigest()
    headers = {"WLT-Api-Key": key, "Content-Type": "application/json"}
    if state.exists():
        saved = json.loads(state.read_text())
        if saved["digest"] != digest:
            parser.error("The saved operation belongs to different inputs")
        op = saved["id"]
    else:
        response = api("/tasks:posedImages2Splats", {**headers, "Idempotency-Key": digest}, raw)
        op = response["id"]
        state.write_text(json.dumps({"id": op, "digest": digest}))
    if not re.fullmatch(r"op_[A-Za-z0-9]+", op):
        parser.error("Invalid Atlas operation identifier")
    for _ in range(90):
        result = api(f"/operations/{op}", headers)
        if result.get("done"):
            break
        time.sleep(2)
    else:
        raise SystemExit(f"Still running: {op}. Rerun this command to resume the same operation.")
    if result.get("error"):
        raise SystemExit(f"Atlas draft failed: {op}")
    url = result["response"]["draftSplat"]["url"]
    if urlsplit(url).scheme != "https":
        raise SystemExit("Unexpected non-HTTPS result URL")
    destination = args.draft.with_name("Atlas-draft.spz")
    temp = destination.with_suffix(".partial")
    with urlopen(url, timeout=90) as response, temp.open("wb") as target:
        while chunk := response.read(1024 * 1024):
            target.write(chunk)
    temp.replace(destination)
    print(f"Downloaded {destination.name} (operation {op})")


if __name__ == "__main__":
    main()
