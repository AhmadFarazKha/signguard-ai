"""Visibility scoring 0-100 with uncertainty and honest abstention.

A sign photographed too small or almost fully covered cannot be judged;
the scorer abstains ('recheck') instead of inventing a score.
"""
import math

MIN_APPARENT_PX = 260.0     # below this the face is too small to judge
MAX_OCCLUSION_JUDGE = 80.0  # above this we cannot see enough of the face


def visibility(sign):
    """Return dict(score 0-100|None, uncertainty 0-1, abstain bool, reason)."""
    o = sign.obs
    if sign.apparent_px < MIN_APPARENT_PX:
        return {"score": None, "uncertainty": 1.0, "abstain": True,
                "reason": f"too small in frame ({sign.apparent_px:.1f}px < {MIN_APPARENT_PX:.0f}px)"}
    if o["occlusion_pct"] > MAX_OCCLUSION_JUDGE:
        return {"score": None, "uncertainty": 0.95, "abstain": True,
                "reason": f"face {o['occlusion_pct']:.0f}% occluded - cannot judge"}
    contrast_term = o["contrast"] ** 0.8
    occlusion_term = 1.0 - (o["occlusion_pct"] / 100.0) ** 1.15
    tilt_term = math.exp(-(abs(o["tilt_deg"]) / 26.0) ** 2)
    reflect_term = 0.35 + 0.65 * o["reflectivity"]   # night matters, day still counts
    graffiti_term = 1.0 - 0.55 * (o["graffiti_pct"] / 100.0)
    dist_term = math.exp(-max(0.0, o["distance_m"] - 45.0) / 90.0)
    raw = (contrast_term ** 0.30 * occlusion_term ** 0.30 * tilt_term ** 0.12
           * reflect_term ** 0.16 * graffiti_term ** 0.12) * dist_term
    score = round(100.0 * max(0.0, min(1.0, raw)), 1)
    # Uncertainty: distance, borderline occlusion, small apparent size.
    unc = (0.10 + 0.35 * min(1.0, o["distance_m"] / 85.0)
           + 0.30 * (o["occlusion_pct"] / 100.0)
           + 0.25 * max(0.0, 1.0 - sign.apparent_px / 4000.0))
    return {"score": score, "uncertainty": round(min(0.95, unc), 3),
            "abstain": False, "reason": ""}


def band(score):
    if score is None:
        return "recheck"
    if score >= 75:
        return "good"
    if score >= 55:
        return "watch"
    if score >= 35:
        return "poor"
    return "critical"
