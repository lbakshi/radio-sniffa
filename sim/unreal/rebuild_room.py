"""Project captured camera colors onto the aligned ARKit LiDAR mesh and write a glTF binary."""
import argparse
import base64
import io
import json
from pathlib import Path
import struct

import numpy as np
from PIL import Image, ImageFilter


def read_mesh(path):
    vertices, triangles = [], []
    with path.open() as stream:
        for line in stream:
            if line.startswith("v "):
                vertices.append(tuple(map(float, line.split()[1:])))
            elif line.startswith("f "):
                triangles.append(tuple(int(value) - 1 for value in line.split()[1:]))
    positions = np.asarray(vertices, dtype="<f4")
    indices = np.asarray(triangles, dtype="<u4")
    if positions.shape[1:] != (3,) or indices.shape[1:] != (3,) or indices.max() >= len(positions):
        raise ValueError("Expected the triangular OBJ from Room Scent")
    return positions, indices


def write_glb(path, positions, indices, colors):
    arrays = [positions, indices, colors]
    views, data = [], bytearray()
    for array, target in zip(arrays, (34962, 34963, 34962)):
        view = {"buffer": 0, "byteOffset": len(data), "byteLength": array.nbytes, "target": target}
        data.extend(array.tobytes())
        data.extend(b"\0" * (-len(data) % 4))
        views.append(view)
    gltf = {
        "asset": {"version": "2.0", "generator": "Room Scent RGB-D color projection"},
        "extensionsUsed": ["KHR_materials_unlit"],
        "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": "Scanned room"}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "COLOR_0": 2}, "indices": 1, "material": 0}]}],
        "materials": [{"name": "Captured room color", "doubleSided": True, "extensions": {"KHR_materials_unlit": {}}}],
        "buffers": [{"byteLength": len(data)}], "bufferViews": views,
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": len(positions), "type": "VEC3",
             "min": positions.min(axis=0).tolist(), "max": positions.max(axis=0).tolist()},
            {"bufferView": 1, "componentType": 5125, "count": indices.size, "type": "SCALAR"},
            {"bufferView": 2, "componentType": 5121, "normalized": True, "count": len(colors), "type": "VEC3"}
        ],
    }
    metadata = json.dumps(gltf, separators=(",", ":")).encode()
    metadata += b" " * (-len(metadata) % 4)
    with path.open("wb") as handle:
        handle.write(struct.pack("<4sII", b"glTF", 2, 28 + len(metadata) + len(data)))
        handle.write(struct.pack("<I4s", len(metadata), b"JSON"))
        handle.write(metadata)
        handle.write(struct.pack("<I4s", len(data), b"BIN\0"))
        handle.write(data)


def color_mesh(vertices, frames, masks):
    colors = np.full(vertices.shape, 125, dtype=np.uint8)
    weights = np.zeros(len(vertices), dtype=np.float32)
    counts = np.zeros(len(vertices), dtype=np.uint16)
    for i, frame in enumerate(frames):
        if not frame.get("depthMetersFloat32LE"):
            continue
        width, height = frame["imageWidth"], frame["imageHeight"]
        dw, dh = frame["depthWidth"], frame["depthHeight"]
        pose = np.asarray(frame["cameraToWorld"], dtype=np.float32).reshape(4, 4, order="F")
        k = np.asarray(frame["intrinsics"], dtype=np.float32).reshape(3, 3, order="F")
        camera = (vertices - pose[:3, 3]) @ pose[:3, :3]
        z = -camera[:, 2]
        vertex = np.flatnonzero((z > 0.20) & (z < 8))
        d = z[vertex]
        u = k[0, 0] * camera[vertex, 0] / d + k[0, 2]
        v = -k[1, 1] * camera[vertex, 1] / d + k[1, 2]
        inside = (u >= 1) & (v >= 1) & (u < width - 1) & (v < height - 1)
        vtx, u, v, d = vertex[inside], u[inside], v[inside], d[inside]
        dx, dy = (u * dw / width).astype(int), (v * dh / height).astype(int)
        depth = np.frombuffer(base64.b64decode(frame["depthMetersFloat32LE"]), dtype="<f4").reshape(dh, dw)
        error = np.abs(depth[dy, dx] - d)
        keep = np.isfinite(error) & (error <= 0.10 + 0.035 * d)
        if confidence := frame.get("confidenceUInt8"):
            buffer = np.frombuffer(base64.b64decode(confidence), dtype=np.uint8).reshape(dh, dw)
            keep &= buffer[dy, dx] >= 1
        mask_path = masks / f"{i:04d}.pgm" if masks else None
        if mask_path and mask_path.exists():
            with Image.open(mask_path) as mask_image:
                mask = np.asarray(mask_image.filter(ImageFilter.MaxFilter(5)))
            my, mx = mask.shape
            keep &= mask[(v * my / height).astype(int), (u * mx / width).astype(int)] < 64
        counts[vtx[keep]] += 1
        center_penalty = (u / width - 0.5) ** 2 + (v / height - 0.5) ** 2
        score = 1.0 / (0.25 + d * (1 + 3 * center_penalty) + 5 * error)
        use = keep & (score > weights[vtx])
        if not np.any(use):
            continue
        with Image.open(io.BytesIO(base64.b64decode(frame["jpeg"]))) as picture:
            image = np.asarray(picture.convert("RGB"))
        colors[vtx[use]] = image[v[use].astype(int), u[use].astype(int)]
        weights[vtx[use]] = score[use]
    # glTF normalized vertex colors are linear RGB.
    encoded = colors / 255.0
    colors = np.rint(255 * np.where(encoded <= 0.04045, encoded / 12.92,
                                  ((encoded + 0.055) / 1.055) ** 2.4)).astype(np.uint8)
    return colors, counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mesh", type=Path)
    parser.add_argument("surfaces", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--masks", type=Path)
    parser.add_argument("--unreal-mesh", type=Path, help="Optional native Room Scent mesh for Unreal")
    args = parser.parse_args()
    vertices, faces = read_mesh(args.mesh)
    frames = json.loads(args.surfaces.read_text())["frames"]
    colors, counts = color_mesh(vertices, frames, args.masks)
    write_glb(args.output, vertices, faces, colors)
    if args.unreal_mesh:
        with args.unreal_mesh.open("wb") as mesh:
            mesh.write(struct.pack("<4sII", b"RSM1", len(vertices), faces.size))
            mesh.write(vertices.tobytes())
            mesh.write(faces.tobytes())
            mesh.write(colors.tobytes())
    print(json.dumps({"vertices": len(vertices), "triangles": len(faces), "frames": len(frames),
                      "colored_vertices": int(np.count_nonzero(counts)),
                      "colored_vertices_multiple_views": int(np.count_nonzero(counts >= 2)),
                      "mesh_height_m": round(float(np.ptp(vertices[:, 1])), 3)}))


if __name__ == "__main__":
    main()
