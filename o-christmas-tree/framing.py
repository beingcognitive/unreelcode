"""Framing check (no render, pure numpy): where the mochi and each struck bell land on the 9:16 screen, every frame.

The film camera (camera.pose) is projected as Blender does it here: sensor 36 mm fitted to the long (vertical) side,
roll about the view axis. Screen units: y in -1..1 bottom..top, x in -0.5625..0.5625 (9:16).
Also prints the face's turn away from the travel direction (scene.face_mochi's blend), since a face turned back
against the motion read wrong (director, 9 Dec, 22-23 s).

    python framing.py            spans with the mochi off screen / near an edge; struck bells off screen at contact
"""
import math, json, os
import numpy as np

import rig as RG
import camera as CAM

HX = 9 / 16


def project(t, p):
    pos, look, lens, roll = CAM.pose(t)
    d = look - pos; d /= np.linalg.norm(d); z = np.array([0, 0, 1.0])
    rt = np.cross(d, z); rt /= np.linalg.norm(rt); up = np.cross(rt, d)
    a = math.radians(roll); rt, up = rt * math.cos(a) + up * math.sin(a), up * math.cos(a) - rt * math.sin(a)
    q = p - pos; dz = q @ d
    if dz <= 0.01: return None
    k = lens / 18.0
    return np.array([(q @ rt) / dz * k, (q @ up) / dz * k])


def mochi_at(t):
    o, R = RG.sled_pose(t); return o + R @ (RG.MOCHI_C + RG.hop_offset(t)), R


def face_turn(t, R=None):
    """deg between the face's direction and the travel direction (scene.face_mochi: 0.35 fwd + 0.65 to-camera)"""
    m, R = mochi_at(t); pos = CAM.pose(t)[0]
    fwd = R[:, 0]; tc = pos - m; tc /= np.linalg.norm(tc)
    F = RG.face_dir(fwd, tc, t)
    return math.degrees(math.acos(np.clip(F @ fwd, -1, 1)))


def spans(ts, flags):
    out = []; start = None
    for t, f in zip(ts, flags):
        if f and start is None: start = t
        if not f and start is not None: out.append((start, t)); start = None
    if start is not None: out.append((start, ts[-1]))
    return out


if __name__ == "__main__":
    fps = 30; ts = [f / fps for f in range(int(-RG.PRE * fps), int(RG.T_END * fps))]
    xy = []
    for t in ts:
        m, R = mochi_at(t); s = project(t, m); xy.append(s if s is not None else np.array([9.0, 9.0]))
    xy = np.array(xy)
    off = (np.abs(xy[:, 0]) > HX) | (np.abs(xy[:, 1]) > 1.0)
    edge = (np.abs(xy[:, 0]) > HX * 0.80) | (np.abs(xy[:, 1]) > 0.88)
    print("mochi centre OFF screen:")
    for a, b in spans(ts, off): print(f"  {a:6.2f} .. {b:6.2f} s")
    print("mochi centre within 20 % of the side / 12 % of top-bottom (incl. off):")
    for a, b in spans(ts, edge): print(f"  {a:6.2f} .. {b:6.2f} s")
    B = RG.placed(); T = np.load(os.path.join(RG.HERE, f"out/strike{RG.TAG}.npz"))["t_contact"]
    miss = []
    for b, tc in zip(B, T):
        s = project(float(tc), np.array(b["c"]))
        if s is None or abs(s[0]) > HX or abs(s[1]) > 1.0: miss.append((round(float(tc), 2), None if s is None else s.round(2).tolist()))
    ft = np.array([face_turn(t) for t in ts])
    print("face turned > 100 deg from the travel direction:")
    for a, b in spans(ts, ft > 100): print(f"  {a:6.2f} .. {b:6.2f} s  (max {ft[int((a + RG.PRE)*fps):int((b + RG.PRE)*fps)+1].max():.0f} deg)")
    print(f"struck bells off screen at contact: {len(miss)} / {len(T)}")
    for m_ in miss: print("  ", m_)
