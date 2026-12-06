"""Build an Unreal collision mesh in the original metric LiDAR coordinate frame."""
import argparse
from pathlib import Path
import struct

import numpy as np

from rebuild_room import read_mesh


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lidar_obj", type=Path)
    parser.add_argument("collision_mesh", type=Path)
    args = parser.parse_args()
    vertices, faces = read_mesh(args.lidar_obj)
    # Collapse points in a 4 cm grid. Keep measured surface topology and open scan gaps.
    _, inverse = np.unique(np.floor(vertices / 0.04).astype(np.int32), axis=0, return_inverse=True)
    counts = np.bincount(inverse)
    collapsed = np.stack([np.bincount(inverse, v) / counts for v in vertices.T], axis=1).astype("<f4")
    faces = np.sort(inverse[faces], axis=1)
    faces = np.unique(faces[(faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2])], axis=0).astype("<u4")
    if not len(faces):
        parser.error("No triangles remain")
    with args.collision_mesh.open("wb") as output:
        output.write(struct.pack("<4sII", b"RSM1", len(collapsed), faces.size))
        output.write(collapsed.tobytes())
        output.write(faces.tobytes())
        output.write(bytes(3 * len(collapsed)))
    print(f"{len(collapsed)} vertices, {len(faces)} measured triangles")


if __name__ == "__main__":
    main()
