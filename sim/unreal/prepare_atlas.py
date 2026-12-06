"""Prepare a local Atlas draft request from Room Scent's calibrated RGB-D frames."""
import argparse
import base64
import io
import json
from pathlib import Path
import shutil
import subprocess

import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation


def decode(value):
    return base64.b64decode(value, validate=True)


def inline(media_type, content):
    return {"base64": f"data:{media_type};base64,{base64.b64encode(content).decode('ascii')}"}


def available_views(frames, mask_folder):
    candidates = []
    for index, frame in enumerate(frames):
        if not frame.get("depthMetersFloat32LE"):
            continue
        mask_file = mask_folder / f"{index:04d}.pgm"
        if not mask_file.is_file():
            continue
        with Image.open(mask_file) as mask:
            if np.any(np.asarray(mask.convert("L")) >= 64):
                continue
        shape = (frame["depthHeight"], frame["depthWidth"])
        depth = np.frombuffer(decode(frame["depthMetersFloat32LE"]), dtype="<f4").reshape(shape)
        valid = np.isfinite(depth) & (depth > 0.15) & (depth < 12)
        if confidence := frame.get("confidenceUInt8"):
            valid &= np.frombuffer(decode(confidence), dtype=np.uint8).reshape(shape) >= 1
        if np.mean(valid) < 0.4:
            continue
        pose = np.asarray(frame["cameraToWorld"]).reshape(4, 4, order="F")
        if not np.isfinite(pose).all() or not np.allclose(pose[:3, :3].T @ pose[:3, :3], np.eye(3), atol=.01):
            continue
        if np.linalg.det(pose[:3, :3]) < 0.99:
            continue
        with Image.open(io.BytesIO(decode(frame["jpeg"]))) as photo:
            gray = np.asarray(photo.convert("L").resize((320, 240)), dtype=np.float32)
        sharpness = np.mean(np.diff(gray, axis=0) ** 2) + np.mean(np.diff(gray, axis=1) ** 2)
        candidates.append((index, pose, float(sharpness), np.where(valid, depth, np.nan)))
    return candidates


def select_views(candidates, count):
    # Favor sharp views and spread the sample over both camera positions and look directions.
    position = np.stack([entry[1][:3, 3] for entry in candidates])
    direction = np.stack([-entry[1][:3, 2] for entry in candidates])
    sharpness = np.array([entry[2] for entry in candidates])
    relative_quality = np.clip(sharpness / max(1.0, np.percentile(sharpness, 80)), 0.25, 1.25)
    features = np.column_stack((position, direction * 1.4))
    nearest = np.full(len(candidates), np.inf)
    selected = []
    index = int(np.argmax(sharpness))
    for _ in range(min(count, len(candidates))):
        selected.append(index)
        nearest = np.minimum(nearest, np.linalg.norm(features - features[index], axis=1))
        nearest[selected] = -1
        index = int(np.argmax(nearest * relative_quality))
    return sorted((candidates[i] for i in selected), key=lambda entry: entry[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("surfaces", type=Path)
    parser.add_argument("masks", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--views", type=int, choices=range(2, 33), default=12, metavar="2–32")
    args = parser.parse_args()
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        parser.error("ffmpeg is required to encode linear depth EXRs")
    frames = json.loads(args.surfaces.read_text())["frames"]
    candidates = available_views(frames, args.masks)
    if len(candidates) < 2:
        parser.error("Need at least two sharp, mask-checked views with usable depth")
    selected = select_views(candidates, args.views)
    args.destination.mkdir(parents=True, exist_ok=True)
    width, height = 960, 720
    request = {"refine": False, "enhancePrompt": False, "posedFrames": []}
    tiles = []
    for index, pose, _, depth in selected:
        frame = frames[index]
        k = np.asarray(frame["intrinsics"]).reshape(3, 3, order="F")
        sx, sy = width / frame["imageWidth"], height / frame["imageHeight"]
        with Image.open(io.BytesIO(decode(frame["jpeg"]))) as image:
            rgb = image.convert("RGB").resize((width, height), Image.Resampling.LANCZOS)
        jpeg = io.BytesIO()
        rgb.save(jpeg, format="JPEG", quality=92)
        tiles.append(rgb.resize((240, 180)))
        # Nearest-neighbor resize preserves invalid pixels and avoids interpolating across edges.
        upscaled = np.asarray(Image.fromarray(depth).resize((width, height), Image.Resampling.NEAREST), dtype="<f4")
        exr = subprocess.run(
            [ffmpeg, "-v", "error", "-f", "rawvideo", "-pixel_format", "grayf32le",
             "-video_size", f"{width}x{height}", "-i", "pipe:0", "-frames:v", "1",
             "-c:v", "exr", "-compression", "zip16", "-f", "image2pipe", "pipe:1"],
            input=upscaled.tobytes(), capture_output=True, check=True,
        ).stdout
        if not exr.startswith(b"v/1\x01"):
            raise ValueError("Unexpected EXR signature")
        request["posedFrames"].append({
            "imageAsset": inline("image/jpeg", jpeg.getvalue()),
            "depth": {"depthAsset": inline("image/x-exr", exr)},
            "camera": {
                "intrinsics": {"fx": k[0, 0] * sx, "fy": k[1, 1] * sy,
                               "cx": k[0, 2] * sx, "cy": k[1, 2] * sy, "width": width, "height": height},
                "extrinsics": {"position": pose[:3, 3].tolist(),
                               "quaternion": Rotation.from_matrix(pose[:3, :3]).as_quat().tolist(),
                               "coordinateSystem": "rub"},
            },
        })
    sheet = Image.new("RGB", (960, 180 * ((len(tiles) + 3) // 4)))
    for index, tile in enumerate(tiles):
        sheet.paste(tile, (index % 4 * 240, index // 4 * 180))
    sheet.save(args.destination / "candidate-views.jpg", quality=85)
    (args.destination / "atlas-draft.json").write_text(json.dumps(request, allow_nan=False, separators=(",", ":")))
    (args.destination / "selection.json").write_text(json.dumps({
        "source": args.surfaces.name, "indices": [view[0] for view in selected], "eligible": len(candidates)
    }, indent=2))
    print(f"Prepared {len(selected)} views from {len(candidates)} eligible frames; request stays local.")


if __name__ == "__main__":
    main()
