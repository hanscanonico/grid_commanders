"""Sculpted surfaces: a grid of points from a function, dense for the bake and plain for the game.

`kit.py` builds hard goods out of primitives. A face, a head of hair and a coat are
one skin with detail on it, so here a part is one function sampled twice. Everything
takes and gives numpy arrays, and the same arrays always give the same part.
"""

from __future__ import annotations

import math

import bpy
import numpy as np

from .kit import Kit


def smooth(x, a: float, b: float):
    """0 at `a`, 1 at `b`, eased; `a` may be the larger."""
    t = np.clip((np.asarray(x, dtype=float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def bell(x, width: float):
    return np.exp(-((np.asarray(x, dtype=float) / width) ** 2))


def curve(knots, values, at):
    """A soft curve through (knot, value) pairs, flat past either end."""
    knots, values = np.asarray(knots, float), np.asarray(values, float)
    at = np.clip(np.asarray(at, float), knots[0], knots[-1])
    slope = np.gradient(values, knots)
    i = np.clip(np.searchsorted(knots, at, side="right") - 1, 0, len(knots) - 2)
    h = knots[i + 1] - knots[i]
    t = (at - knots[i]) / h
    a, b = values[i], values[i + 1]
    return (
        a * (2 * t**3 - 3 * t**2 + 1)
        + b * (3 * t**2 - 2 * t**3)
        + h * slope[i] * (t**3 - 2 * t**2 + t)
        + h * slope[i + 1] * (t**3 - t**2)
    )


def noise(x, y, z=0.0, seed: int = 0):
    """Smooth value noise in -1..1."""
    x, y, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), np.asarray(z, float))
    cell = [np.floor(c).astype(np.int64) for c in (x, y, z)]
    f = [c - i for c, i in zip((x, y, z), cell)]
    f = [t * t * t * (t * (t * 6 - 15) + 10) for t in f]
    total = np.zeros(x.shape)
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = (cell[0] + dx) * 374761393 + (cell[1] + dy) * 668265263 + (cell[2] + dz) * 2147483647
                h = (h + seed * 144665) & 0xFFFFFFFF
                h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
                h = (h ^ (h >> 16)) & 0xFFFF
                weight = (f[0] if dx else 1 - f[0]) * (f[1] if dy else 1 - f[1]) * (f[2] if dz else 1 - f[2])
                total += weight * h
    return total / 32767.5 - 1.0


def ridges(x, y, z=0.0, seed: int = 0):
    """Noise folded into sharp crests, 0 in the valleys to 1 on the crest."""
    return 1.0 - np.abs(noise(x, y, z, seed))


# ------------------------------------------------------------------ solids to sculpt from


def egg(p, centre, radii):
    """How far `p` is outside an ellipsoid, near enough to march by."""
    q = p - np.asarray(centre, float)
    r = np.asarray(radii, float)
    k0 = np.linalg.norm(q / r, axis=-1)
    k1 = np.linalg.norm(q / (r * r), axis=-1)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-6)


def rod(p, a, b, ra: float, rb: float):
    """How far `p` is outside a tapered capsule."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    along = b - a
    t = np.clip(((p - a) @ along) / (along @ along), 0.0, 1.0)
    return np.linalg.norm(p - a - t[..., None] * along, axis=-1) - (ra + (rb - ra) * t)


def join(a, b, k: float):
    """The two solids as one, blended over `k`."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b + (a - b) * h - k * h * (1.0 - h)


def carve(a, b, k: float):
    """`a` with `b` taken out of it, the lip blended over `k`."""
    return -join(-a, b, k)


def cast(solid, origin, directions, far: float = 2.2, steps: int = 90):
    """Where rays coming in from `far` first meet the solid, as distances from `origin`."""
    origin = np.asarray(origin, float)
    t = np.full(directions.shape[:-1], far)
    for _ in range(steps):
        t = t - np.clip(solid(origin + directions * t[..., None]), -0.2, 0.2) * 0.8
    return np.maximum(t, 0.02)


# ------------------------------------------------------------------ parts


def grid(
    k: Kit,
    points,
    role: str,
    label: str,
    wrap: bool = True,
    caps: tuple[bool, bool] = (True, True),
    tint=None,
    keep=None,
    boost: float = 1.0,
    uv=None,
) -> bpy.types.Object:
    """A part from rows of points, unrolled in true lengths.

    `tint` is a multiplier for the role's paint at each point. `keep` drops the faces
    none of whose points are kept. The last row and column wrap when `wrap`.
    """
    points = np.asarray(points, float)
    rows, columns = points.shape[:2]
    verts = points.reshape(-1, 3)
    across = columns if wrap else columns - 1
    j, i = np.meshgrid(np.arange(rows - 1), np.arange(across), indexing="ij")
    n = (i + 1) % columns
    faces = np.stack([j * columns + i, j * columns + n, (j + 1) * columns + n, (j + 1) * columns + i], -1)
    if uv is None:
        ring = np.concatenate([points, points[:, :1]], 1) if wrap else points
        width = np.linalg.norm(np.diff(ring, axis=1), axis=-1).sum(1)
        length = np.linalg.norm(np.diff(points, axis=0), axis=-1).mean(1)
        steps = np.arange(across + 1) / across
        uv_u = np.outer(np.ones(rows), steps) * np.percentile(width, 75)
        uv_v = np.outer(np.concatenate([[0.0], np.cumsum(length)]), np.ones(across + 1))
    else:
        uv_u, uv_v = uv
    corner = np.stack([uv_u, uv_v], -1)
    face_uv = np.stack([corner[j, i], corner[j, i + 1], corner[j + 1, i + 1], corner[j + 1, i]], -2)
    faces, face_uv = faces.reshape(-1, 4), face_uv.reshape(-1, 4, 2)
    if keep is not None:
        kept = np.asarray(keep).reshape(-1)[faces].any(1)
        faces, face_uv = faces[kept], face_uv[kept]
    a, b, c, d = (points.reshape(-1, 3)[faces[:, n]] for n in range(4))
    middle = verts[np.unique(faces)].mean(0)
    outward = np.einsum("ij,ij->i", np.cross(c - a, d - b), (a + c) / 2 - middle).sum()
    if outward < 0:
        faces, face_uv = faces[:, ::-1], face_uv[:, ::-1]
    verts, face_list, uv_list = list(map(tuple, verts)), faces.tolist(), face_uv.reshape(-1, 2).tolist()
    ends = [(0, caps[0]), (rows - 1, caps[1])] if wrap else []
    for row, capped in ends:
        if not capped:
            continue
        rim = points[row]
        hub = rim.mean(0)
        inside = points[1 if row == 0 else row - 1].mean(0)
        normal = np.cross(rim[1] - hub, rim[2] - hub)
        order = range(columns) if normal @ (hub - inside) > 0 else range(columns - 1, -1, -1)
        order = list(order)
        u = rim[0] - hub
        u /= max(np.linalg.norm(u), 1e-9)
        v = np.cross(hub - inside, u)
        v /= max(np.linalg.norm(v), 1e-9)
        verts.append(tuple(hub))
        flat = {c: ((rim[c] - hub) @ u + 20.0 + row, (rim[c] - hub) @ v) for c in range(columns)}
        for c, nxt in zip(order, order[1:] + order[:1]):
            face_list.append([row * columns + c, row * columns + nxt, len(verts) - 1])
            uv_list += [flat[c], flat[nxt], (20.0 + row, 0.0)]
    mesh = bpy.data.meshes.new(f"{k.name}_{label}")
    mesh.from_pydata(verts, [], face_list)
    mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(uv_list, dtype=np.float32).ravel())
    if tint is not None:
        shift = np.zeros((len(verts), 3), np.float32)
        shift[: rows * columns] = np.broadcast_to(np.asarray(tint, float), (rows, columns, 3)).reshape(-1, 3) - 1.0
        mesh.attributes.new("tint", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", shift.ravel())
    if keep is not None:
        _drop_loose(mesh)
    obj = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    mesh.materials.append(k.roles[role])
    mesh.materials.append(k.roles[role])
    k.parts.append(obj)
    k.mapped.add(obj.name)
    if boost != 1.0:
        k.boost(obj, boost)
    return obj


def _drop_loose(mesh: bpy.types.Mesh) -> None:
    import bmesh

    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(mesh)
    bm.free()


def ring_angles(n: int):
    """Angles round a part seen from above, starting at its back so the seam is out of sight."""
    return -math.pi / 2 + math.tau * np.arange(n) / n


def limb(
    k: Kit,
    path,
    role: str,
    label: str,
    sides: tuple[int, int] = (10, 40),
    rows: tuple[int, int] = (10, 80),
    relief=None,
    tint=None,
    square: float = 2.0,
    caps: tuple[bool, bool] = (True, True),
    boost: float = 1.0,
):
    """A tube along (centre, across, forward) stations, soft between them.

    `relief(angle, t, points)` lifts the surface along its own normal, in cells, for
    folds and strands; `t` runs 0 to 1 down the path.
    """
    centres = np.asarray([p[0] for p in path], float)
    span = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(centres, axis=0), axis=1))])
    knots = span / span[-1]
    n, m = sides[k.hi], rows[k.hi]
    t = np.linspace(0.0, 1.0, m)
    spine = np.stack([curve(knots, centres[:, axis], t) for axis in range(3)], -1)
    wide = curve(knots, [p[1] for p in path], t)
    deep = curve(knots, [p[2] for p in path], t)
    tangent = np.gradient(spine, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    # Carried down the path, so a lock that curls over never flips its own section.
    x_axis = np.cross((0.0, 1.0, 0.0), tangent[0])
    if np.linalg.norm(x_axis) < 0.2:
        x_axis = np.array((1.0, 0.0, 0.0))
    axes = []
    for step in tangent:
        x_axis = x_axis - step * (x_axis @ step)
        x_axis = x_axis / np.linalg.norm(x_axis)
        axes.append((x_axis, np.cross(step, x_axis)))
    ax, ay = np.asarray([a for a, _ in axes]), np.asarray([b for _, b in axes])
    angle = ring_angles(n)
    c, s = np.cos(angle), np.sin(angle)
    swell = (np.abs(c) ** square + np.abs(s) ** square) ** (-1.0 / square)
    flat = ax[:, None] * (c * swell)[None, :, None] * wide[:, None, None]
    flat = flat + ay[:, None] * (s * swell)[None, :, None] * deep[:, None, None]
    points = spine[:, None] + flat
    if relief is not None:
        out = flat / np.maximum(np.linalg.norm(flat, axis=-1, keepdims=True), 1e-9)
        points = points + out * relief(angle[None, :], t[:, None], points)[..., None]
    shade = None if tint is None else tint(angle[None, :], t[:, None], points)
    return grid(k, points, role, label, caps=caps, tint=shade, boost=boost)
