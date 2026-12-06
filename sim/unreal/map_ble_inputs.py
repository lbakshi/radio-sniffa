"""Export the BLE input slots from an Unreal input-channel recording."""

import argparse
import json
from pathlib import Path
import re
import sys


PROTO = Path(__file__).resolve().parents[2] / "pherom-prototype"
sys.path.insert(0, str(PROTO))
from live_circuit import LiveEncoder


CHANNELS = ("target", "other1", "other2")
SAMPLE = re.compile(r"ROOM_BLE_INPUT t=([\d.]+) target=(-[\d.]+) other1=(-[\d.]+) other2=(-[\d.]+)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine_log", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    metadata = json.loads((PROTO / "flywire" / "metadata.json").read_text())
    roots = metadata["root_ids"]["pn"]
    assignments = [f"BLE:{name}" for name in CHANNELS]
    encoder = LiveEncoder()
    encoder.mapping = assignments
    rows = []
    for match in SAMPLE.finditer(args.engine_log.read_text(errors="replace")):
        timestamp, *readings = map(float, match.groups())
        observed = {slot: value for slot, value in zip(assignments, readings) if value != -100}
        inputs, _ = encoder.encode([{"signals": observed}])
        rows.append({"seconds": timestamp, "rssi_dbm": observed, "pn_inputs": inputs[0].tolist()})

    if not rows:
        parser.error("No ROOM_BLE_INPUT samples were found")
    mapping = {
        slot: {"rssi_root_id": str(roots[index]), "presence_root_id": str(roots[index + 27])}
        for index, slot in enumerate(assignments)
    }
    output = {"dataset": metadata["dataset"], "pn_root_ids": list(map(str, roots)),
              "mapping": mapping, "samples": rows}
    args.output.write_text(json.dumps(output, indent=2) + "\n")


if __name__ == "__main__":
    main()
