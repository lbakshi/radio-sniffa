"""Build a LiDAR-seeded Gaussian PLY and render an Unreal flight trace over it."""
import argparse
from pathlib import Path
import re
import struct
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation


def room_gaussians(mesh):
    raw = mesh.read_bytes()
    magic, count, index_count = struct.unpack_from("<4sII", raw)
    if magic != b"RSM1":
        raise ValueError("Expected an RSM1 camera-colored scan")
    vert = np.frombuffer(raw, "<f4", count * 3, 12).reshape(-1, 3)
    face = np.frombuffer(raw, "<u4", index_count, 12 + count * 12).reshape(-1, 3)
    rgb = np.frombuffer(raw, "u1", count * 3, 12 + count * 12 + index_count * 4).reshape(-1, 3)
    normals = np.zeros_like(vert)
    area_normal = np.cross(vert[face[:, 1]] - vert[face[:, 0]], vert[face[:, 2]] - vert[face[:, 0]])
    # The covariance is invariant to normal sign. Align each face normal before averaging.
    axis = np.argmax(np.abs(area_normal), axis=1)
    area_normal *= np.where(area_normal[np.arange(len(face)), axis] < 0, -1, 1)[:, None]
    for corner in face.T:
        np.add.at(normals, corner, area_normal)
    length = np.linalg.norm(normals, axis=1)
    usable = length > 1e-8
    vert, rgb = vert[usable], rgb[usable]
    normals = normals[usable] / length[usable, None]
    _, indexes = np.unique(np.floor(vert / .04).astype(np.int32), axis=0, return_index=True)
    return vert[indexes], normals[indexes], rgb[indexes] / 255.0


def write_ply(path, points, normals, colors):
    tangent = np.cross(np.eye(3)[np.argmin(np.abs(normals), axis=1)], normals)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    basis = np.stack((tangent, np.cross(normals, tangent), normals), axis=2)
    xyzw = Rotation.from_matrix(basis).as_quat()
    # Standard 3DGS fields: DC SH color, logit opacity, log scales, and wxyz quaternion.
    srgb = np.where(colors < .0031308, colors * 12.92, 1.055 * colors ** (1 / 2.4) - .055)
    dc = (srgb - .5) / .28209479177387814
    items = np.column_stack((points, normals, dc, np.full(len(points), 1.39),
                             np.broadcast_to(np.log([.033, .033, .009]), (len(points), 3)),
                             xyzw[:, [3, 0, 1, 2]])).astype("<f4")
    fields = ("x y z nx ny nz f_dc_0 f_dc_1 f_dc_2 opacity "
              "scale_0 scale_1 scale_2 rot_0 rot_1 rot_2 rot_3").split()
    header = f"ply\nformat binary_little_endian 1.0\nelement vertex {len(items)}\n"
    header += "".join(f"property float {field}\n" for field in fields) + "end_header\n"
    with path.open("wb") as out:
        out.write(header.encode())
        out.write(items.tobytes())


class Camera:
    def __init__(self, focus, offset, width, height):
        self.eye = focus + offset
        forward = -offset / np.linalg.norm(offset)
        right = np.cross(forward, [0.0, 1.0, 0.0])
        right /= np.linalg.norm(right)
        self.basis = np.stack((right, np.cross(forward, right), forward))
        self.width, self.height = width, height
        self.focal = 850.0

    def project(self, points):
        x, y, z = ((points - self.eye) @ self.basis.T).T
        return np.column_stack((self.width / 2 + self.focal * x / z,
                                self.height / 2 + self.focal * y / z))


def splat_background(camera, points, normals, colors):
    pos = (points - camera.eye) @ camera.basis.T
    pixels = camera.project(points)
    w, h = camera.width, camera.height
    visible = ((pos[:, 2] > .15) & (pixels[:, 0] > -44) & (pixels[:, 0] < w + 44)
               & (pixels[:, 1] > -44) & (pixels[:, 1] < h + 44))
    x, y, z = pos[visible].T
    p = pixels[visible]
    n = normals[visible] @ camera.basis.T
    colors = colors[visible]
    # Project the 3D covariance with the perspective Jacobian.
    j = np.zeros((len(x), 2, 3))
    j[:, 0, 0] = j[:, 1, 1] = camera.focal / z
    j[:, 0, 2], j[:, 1, 2] = -camera.focal * x / z**2, -camera.focal * y / z**2
    jn = (j @ n[..., None])
    cov = .033**2 * (j @ j.transpose(0, 2, 1)) + (.009**2 - .033**2) * (jn @ jn.transpose(0, 2, 1))
    cov += np.eye(2) * .4
    inv = np.linalg.inv(cov)
    extent = np.ceil(3 * np.sqrt(cov.diagonal(axis1=1, axis2=2))).astype(int)
    background = np.broadcast_to([.012, .021, .031], (h, w, 3)).copy()
    for i in np.argsort(-z):
        px, py = p[i]
        rx, ry = extent[i]
        left, right = max(0, int(px) - rx), min(w, int(px) + rx + 1)
        top, bottom = max(0, int(py) - ry), min(h, int(py) + ry + 1)
        if left >= right or top >= bottom:
            continue
        dx, dy = np.arange(left, right) - px, np.arange(top, bottom)[:, None] - py
        q = inv[i]
        alpha = .8 * np.exp(-.5 * (q[0, 0] * dx**2 + 2 * q[0, 1] * dx * dy + q[1, 1] * dy**2))
        patch = background[top:bottom, left:right]
        patch[:] = patch * (1 - alpha[..., None]) + colors[i] * alpha[..., None]
    srgb = np.where(background < .0031308, background * 12.92, 1.055 * background ** (1 / 2.4) - .055)
    return Image.fromarray(np.uint8(np.clip(srgb * 255, 0, 255)))


def render_trace(log, output, points, normals, colors):
    rows = np.array([line.split() for line in re.findall(r"ROOM_SCENT_FRAME ([^\r\n]+)", log.read_text())],
                    dtype=float)
    if rows.shape != (70, 13):
        raise ValueError(f"Expected 70 Unreal samples, found {len(rows)}")
    move = rows[:, 1:4][:, [0, 2, 1]] / 100
    target = rows[:, 4:7][:, [0, 2, 1]] / 100
    center = np.mean(np.vstack((move, target)), axis=0) + [.7, -.6, -1.1]
    camera = Camera(center, np.array([-3.5, 7., 3.5]), 1120, 720)
    cut = points[:, 1] < .52
    backdrop = splat_background(camera, points[cut], normals[cut], colors[cut])
    mover, beacon = camera.project(move), camera.project(target)
    title = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 26)
    text = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 18)
    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{camera.width}x{camera.height}", "-r", "5", "-i", "-", "-c:v", "libx264",
               "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as proc:
        for i, row in enumerate(rows):
            frame = backdrop.copy()
            draw = ImageDraw.Draw(frame)
            if i:
                draw.line([tuple(point) for point in mover[:i + 1]], fill="#61daec", width=3)
                draw.line([tuple(point) for point in beacon[:i + 1]], fill="#8ee696", width=3)
            fly_label = "Fly · blocked" if row[12] else "Fly"
            for (x, y), color, label in ((mover[i], "#61daec", fly_label), (beacon[i], "#a4f5a1", "Synthetic target")):
                draw.ellipse((x - 6, y - 6, x + 6, y + 6), fill=color, outline="#162230", width=2)
                draw.text((x + 12, y - 11), label, font=text, fill=color, stroke_width=2, stroke_fill="#14202a")
            draw.rounded_rectangle((22, 20, 445, 99), radius=12, fill="#12202d")
            draw.text((38, 30), "Room Scent · Gaussian cutaway", fill="#f2f7fa", font=title)
            draw.text((38, 68), f"{row[0]:04.1f} s   ·   Unreal simulation replay", fill="#b4c4d1", font=text)
            draw.rounded_rectangle((22, 631, 630, 698), radius=12, fill="#12202d")
            draw.text((38, 642), f"Friendly trail   1 synthetic target   ·   {row[11]:.1f} dBm",
                      fill="#a4f5a1", font=text)
            draw.text((38, 668), f"CO₂ stress   L {int(row[7])} / R {int(row[8])} captured BLE IDs   ·   {row[9]:.2f} / {row[10]:.2f}",
                      fill="#f9aa88", font=text)
            draw.rounded_rectangle((754, 631, 1098, 698), radius=12, fill="#12202d")
            draw.text((770, 642), f"Fly displacement   {np.linalg.norm(move[i] - move[0]):.2f} m",
                      font=text, fill="#61daec")
            status = "LiDAR collision · command active" if row[12] else "Connectome activity drives motion"
            draw.text((770, 668), status, font=text, fill="#f9aa88" if row[12] else "#b4c4d1")
            if i == 34:
                frame.save(output.with_suffix(".png"))
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Video encoding failed")
    print(f"All {len(rows)} samples rendered. Stress contributors L/R max {rows[:, 7:9].max(axis=0).astype(int)}")
    print(f"Synthetic target vertical travel {np.ptp(target[:, 1]):.2f} m")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mesh", type=Path)
    parser.add_argument("unreal_log", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    points, normals, colors = room_gaussians(args.mesh)
    write_ply(args.output.with_suffix(".ply"), points, normals, colors)
    print(f"{len(points):,} room Gaussians")
    render_trace(args.unreal_log, args.output, points, normals, colors)


if __name__ == "__main__":
    main()
