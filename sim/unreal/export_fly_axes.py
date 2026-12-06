"""Compile a linear FlyWire sensory-to-flight graph into two wing-pool readouts."""
import argparse
from collections import defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np


def rows(path):
    with gzip.open(path, "rt", newline="") as source:
        yield from csv.DictReader(source)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tables", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    graph = Path(__file__).resolve().parents[2] / "pherom-prototype" / "flywire"
    meta = json.loads((graph / "metadata.json").read_text())
    annotations = args.tables / "consolidated_cell_types.csv.gz"
    types = {row["root_id"]: row["primary_type"] for row in rows(annotations)}
    for filename, field in (("classification.csv.gz", "classification_sha256"),
                            ("connections.csv.gz", "connection_sha256")):
        with (args.tables / filename).open("rb") as source:
            if hashlib.file_digest(source, "sha256").hexdigest() != meta[field]:
                parser.error(f"{filename} does not match the graph snapshot")
    sides = {row["root_id"]: row["side"] for row in rows(args.tables / "classification.csv.gz")}
    pn_ids = meta["root_ids"]["pn"]
    inputs = [next(root for root in pn_ids if types.get(root) == cell_type and sides[root] == side)
              for cell_type in ("DL5_adPN", "V_ilPN") for side in ("left", "right")]
    wings = {root: sides[root] for root, typ in types.items()
             if typ.startswith("DNg02_") and sides.get(root) in ("left", "right")}
    # Walk backwards from the identified wing pools. Each iteration uses
    # edges from the release table and keeps the two population readouts separate.
    table = args.tables / "connections.csv.gz"
    counts = {side: sum(value == side for value in wings.values()) for side in ("left", "right")}
    frontier = {root: np.array([side == "left", side == "right"], dtype=float) / counts[side]
                for root, side in wings.items()}
    selected_depths = {}
    pools = np.zeros((len(inputs), 2))
    layer_counts = []
    for depth in range(1, 5):
        incoming = defaultdict(int)
        edges = defaultdict(int)
        for row in rows(table):
            pre, post = row["pre_root_id"], row["post_root_id"]
            if post in frontier and pre not in wings:
                weight = int(row["syn_count"])
                incoming[post] += weight
                edges[pre, post] += weight
        previous = defaultdict(lambda: np.zeros(2))
        for (pre, post), weight in edges.items():
            previous[pre] += frontier[post] * (weight / incoming[post])
        for index, root in enumerate(inputs):
            if root in previous and np.any(previous[root]) and root not in selected_depths:
                selected_depths[root] = depth
                pools[index] = previous[root]
        layer_counts.append(len(edges))
        if len(selected_depths) == len(inputs):
            break
        frontier = previous
    if len(selected_depths) != len(inputs) or np.any(pools.sum(axis=0) <= 0):
        parser.error(f"Missing sensory-to-wing paths. Reached {selected_depths}")
    # Preserve the graph's relative gains and use one shared scale for both sides.
    scale = float(np.max(pools.sum(axis=0)))
    if scale <= 0 or not np.isfinite(pools).all():
        parser.error("The selected sensory nodes cannot reach the flight readout")
    output = {
        "dataset": meta["dataset"], "input_root_ids": inputs, "input_order": ["DL5 left", "DL5 right", "V left", "V right"],
        "wing_root_ids": {side: sorted(root for root in wings if wings[root] == side) for side in ("left", "right")},
        "shortest_path_hops": selected_depths,
        "edge_counts_by_hop": layer_counts,
        "left_weights": (pools[:, 0] / scale).tolist(), "right_weights": (pools[:, 1] / scale).tolist(),
    }
    args.output.write_text(json.dumps(output, indent=2) + "\n")
    print(f"Measured paths from {len(selected_depths)} input neurons to two DNg02 pools: {selected_depths}")


if __name__ == "__main__":
    main()
