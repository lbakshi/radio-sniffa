"""Project masked camera pixels into the room's ARKit world frame using LiDAR depth."""
import argparse
import base64
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image


def project_people(frame, step=2):
    depth_data = frame.get("depthMetersFloat32LE")
    mask_data = frame.get("personMaskUInt8")
    if not depth_data or not mask_data:
        return []
    width, height = frame["depthWidth"], frame["depthHeight"]
    depth = np.frombuffer(base64.b64decode(depth_data), dtype="<f4").reshape(height, width)
    mask_width, mask_height = frame["personMaskWidth"], frame["personMaskHeight"]
    mask = np.frombuffer(base64.b64decode(mask_data), dtype=np.uint8).reshape(mask_height, mask_width)
    rows, cols = np.mgrid[0:height:step, 0:width:step]
    x = (cols + 0.5) / width
    y = (rows + 0.5) / height
    z = depth[rows, cols]
    selected = (mask[(y * mask_height).astype(int), (x * mask_width).astype(int)] > 0)
    selected &= np.isfinite(z) & (z > 0.15) & (z < 8)
    if confidence_data := frame.get("confidenceUInt8"):
        confidence = np.frombuffer(base64.b64decode(confidence_data), dtype=np.uint8).reshape(height, width)
        selected &= confidence[rows, cols] >= 1
    if not selected.any():
        return []
    u = x[selected] * frame["imageWidth"] - 0.5
    v = y[selected] * frame["imageHeight"] - 0.5
    z = z[selected]
    k = np.asarray(frame["intrinsics"]).reshape(3, 3, order="F")
    pose = np.asarray(frame["cameraToWorld"]).reshape(4, 4, order="F")
    camera = np.column_stack(((u - k[0, 2]) / k[0, 0] * z,
                              -(v - k[1, 2]) / k[1, 1] * z, -z, np.ones(len(z))))
    world = (camera @ pose.T)[:, :3]
    with Image.open(io.BytesIO(base64.b64decode(frame["jpeg"]))) as jpeg:
        rgb = np.asarray(jpeg.convert("RGB"))
    iu = np.clip(np.rint(u).astype(int), 0, rgb.shape[1] - 1)
    iv = np.clip(np.rint(v).astype(int), 0, rgb.shape[0] - 1)
    return [point.round(4).tolist() + color.tolist() for point, color in zip(world, rgb[iv, iu])]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("surfaces", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--masks", type=Path, help="Optional folder of locally derived 0000.pgm masks")
    args = parser.parse_args()
    with args.surfaces.open() as source:
        data = json.load(source)
    frames = []
    for i, frame in enumerate(data["frames"]):
        mask_path = args.masks / f"{i:04d}.pgm" if args.masks else None
        if mask_path and mask_path.exists() and not frame.get("personMaskUInt8"):
            with Image.open(mask_path) as image:
                mask = np.asarray(image)
            frame["personMaskHeight"], frame["personMaskWidth"] = mask.shape
            frame["personMaskUInt8"] = base64.b64encode((mask >= 128).astype(np.uint8).tobytes())
        frames.append({"seconds": frame["seconds"], "points": project_people(frame)})
    args.output.write_text(json.dumps({"frames": frames}, separators=(",", ":"), allow_nan=False))
    print(f"{sum(bool(frame['points']) for frame in frames)} / {len(frames)} frames with people depth")


if __name__ == "__main__":
    main()
