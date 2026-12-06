"""v12: small helpers for scene.py (Blender's python has no PIL, so it can't import timeline.py): the take-off lip."""
import os, json, importlib.util
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))


def _joy_solve():
    """this film's solve.py by path (by path, so no other solve.py on sys.path can shadow it)"""
    sp = importlib.util.spec_from_file_location("joy_solve", os.path.join(HERE, "solve.py")); m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m); return m


def lip_point():
    """world position of the ramp's lip (from out/solve.json's track and out/layout.json)"""
    SV = _joy_solve()
    SJ = json.load(open(os.path.join(HERE, "out/solve.json"))); TK = SJ["track"]; sl = SV.s_lip()
    S = np.array(TK["S"]); return [float(np.interp(sl - 0.03, S, np.array(TK[k]))) for k in ("X", "Y", "Z")]
