"""The film's camera paths, in plain numpy. Shared by Blender (blender/scene.py keys
the cameras from them) and titles.py (which projects 3D points to the screen so
graphics can stick to the scene), so both see exactly the same cameras.

Positions are metres, rotations are world-from-camera matrices (columns: camera
x, camera y, camera -forward), lens is the focal length in mm on a 36 mm sensor.
ortho is the width an orthographic camera shows (m), 0 for a perspective camera.
"""

import numpy as np

M = 0.001  # the CAD's mm -> metres
SENSOR = 36.0  # mm, horizontal (Blender's sensor fit is "auto": width for landscape)
MOVING = ("pod", "link1", "link2", "effector")


def ease(u, kind="inout"):
    u = min(1.0, max(0.0, u))
    if kind == "linear":
        return u
    if kind == "out":
        return 1 - (1 - u) ** 3
    return u * u * u * (10 - 15 * u + 6 * u * u)


class Points:
    """Resolves storyboard points (already resolved to mm or a track by export)."""

    def __init__(self, scene):
        self.tracks = {k: np.asarray(v) for k, v in scene["tracks"].items() if k in MOVING}
        self.pieces = {k: np.asarray(v) for k, v in scene["piece_tracks"].items()}

    def at(self, spec, frames):
        """(len(frames), 3) array in metres."""
        frames = np.asarray(frames)
        if isinstance(spec, list):
            return np.tile(np.asarray(spec) * M, (len(frames), 1))
        name, off = spec["track"], np.asarray(spec["off"])
        if name in self.tracks:
            base = self.tracks[name][frames, :3]
        elif name[6:] in self.pieces:
            base = self.pieces[name[6:]][frames, :3]
        else:
            base = np.tile(spec["static"][:3], (len(frames), 1))
        return (base + off) * M


def smooth(path, seconds, fps):
    """Centred moving average (a camera operator lagging a little)."""
    k = int(seconds * fps)
    if k < 1:
        return path
    pad = np.pad(path, ((k, k), (0, 0)), mode="edge")
    kernel = np.hanning(2 * k + 3)[1:-1]
    kernel /= kernel.sum()
    return np.stack([np.convolve(pad[:, i], kernel, mode="valid") for i in range(3)], 1)


def look_at(pos, target, up):
    """World-from-camera rotation: the camera at pos looks at target, up as given."""
    fwd = target - pos
    fwd = fwd / np.linalg.norm(fwd)
    up = np.asarray(up, float)
    if abs(fwd @ up) > 0.999:
        up = np.array([0.0, 1.0, 0.0])
    x = np.cross(fwd, up)
    x /= np.linalg.norm(x)
    y = np.cross(x, fwd)
    return np.stack([x, y, -fwd], axis=1)


def shot_path(shot, first, count, points, fps):
    """Per frame of one shot: pos (m), rot (3x3), lens (mm), focus distance (m)."""
    spec = shot["camera"]
    frames = np.arange(first, first + count)
    w = np.array([ease(i / max(1, count - 1), spec["ease"]) for i in range(count)])[:, None]

    def track(pair, lag=0.0):
        a, b = points.at(pair[0], frames), points.at(pair[1], frames)
        return smooth(a + (b - a) * w, lag, fps)

    target = track(spec["target"], spec["smooth"])
    if "orbit" in spec:
        o = spec["orbit"]
        centre = np.asarray(o["center"]) * M
        az = np.radians(o["az"][0] + (o["az"][1] - o["az"][0]) * w[:, 0])
        r = o["radius"] * M
        pos = np.stack(
            [
                centre[0] + r * np.sin(az),
                centre[1] + r * np.cos(az),
                np.full(count, centre[2] + o["height"] * M),
            ],
            1,
        )
    else:
        pos = track(spec["pos"], spec["smooth"])
    focus = track(spec["focus"], spec["smooth"] * 0.5)
    lens = spec["lens"][0] + (spec["lens"][1] - spec["lens"][0]) * w[:, 0]
    up = spec["up"] or (0, 0, 1)
    rot = np.stack([look_at(pos[i], target[i], up) for i in range(count)])
    fwd = -rot[:, :, 2]
    dist = np.maximum(0.02, np.einsum("ij,ij->i", focus - pos, fwd))
    ortho = np.zeros(count)
    if spec.get("ortho"):
        a, b = spec["ortho"]
        ortho = (a + (b - a) * w[:, 0]) * M
    return {"pos": pos, "rot": rot, "lens": lens, "focus": dist, "ortho": ortho}


def film_paths(scene):
    """The camera of every film frame: one shot_path per shot, end to end."""
    fps, points = scene["fps"], Points(scene)
    parts, first = [], 0
    for shot in scene["shots"]:
        count = round(shot["duration"] * fps)
        parts.append(shot_path(shot, first, count, points, fps))
        first += count
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}


def project(paths, frame, world_m, aspect):
    """Screen position (0..1 from the left, 0..1 from the top) and depth (m) of
    world points (N, 3) at a film frame (0-based)."""
    p = np.atleast_2d(world_m) - paths["pos"][frame]
    cam = p @ paths["rot"][frame]  # world -> camera axes
    depth = -cam[:, 2]
    width = paths["ortho"][frame]
    if width > 0:  # orthographic: no perspective divide
        u = 0.5 + cam[:, 0] / width
        v = 0.5 - aspect * cam[:, 1] / width
        return np.stack([u, v], 1), depth
    k = paths["lens"][frame] / SENSOR
    u = 0.5 + k * cam[:, 0] / depth
    v = 0.5 - k * aspect * cam[:, 1] / depth
    return np.stack([u, v], 1), depth
