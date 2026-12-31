"""Synthetic labelled road-sign scene generator (seeded, honest).

Every sign carries TRUE physical attributes and OBSERVED attributes (true
value + measurement noise, as a camera pipeline would estimate them).
Ground-truth defect labels come from the true values; the detector only
ever sees the observed values, so precision/recall below 1.0 are real.
"""
import random
from dataclasses import dataclass, field

SEED = 20261231

# sign_type -> (shape, colour class, criticality 1..5, typical size m^2)
SIGN_TYPES = {
    "stop": ("octagon", "red", 5, 0.56),
    "school_crossing": ("pentagon", "yellow-green", 5, 0.84),
    "speed_limit": ("rectangle", "white", 4, 0.36),
    "yield": ("triangle", "red-white", 4, 0.42),
    "sharp_curve": ("diamond", "yellow", 3, 0.56),
    "pedestrian_crossing": ("diamond", "yellow", 3, 0.56),
    "no_entry": ("circle", "red", 4, 0.50),
    "direction_info": ("rectangle", "green", 1, 1.20),
    "distance_marker": ("rectangle", "blue", 1, 0.80),
    "tourist_info": ("rectangle", "brown", 1, 0.90),
}
ROAD_CLASSES = {"motorway": 1.6, "arterial": 1.3, "collector": 1.0, "local": 0.7}

# Ground-truth defect thresholds on TRUE values.
GT = {"faded": 0.45, "occluded": 35.0, "tilted": 12.0,
      "damaged_graffiti": 30.0, "reflectivity": 0.35}
DEFECT_LABELS = ["faded", "occluded", "tilted", "damaged", "missing_reflectivity"]


@dataclass
class Sign:
    sign_id: str
    sign_type: str
    shape: str
    colour: str
    criticality: int
    size_m2: float
    km_marker: float
    road_class: str
    traffic_vph: int          # vehicles per hour
    # true physical state
    tilt_deg: float
    contrast: float           # 0..1, 1 = fresh paint
    occlusion_pct: float      # 0..100 of face covered
    vegetation_pct: float     # share of occlusion from vegetation
    graffiti_pct: float       # 0..100 face covered by graffiti/damage marks
    reflectivity: float       # 0..1 night retroreflectivity vs new sign
    distance_m: float         # camera distance when audited
    # observed (noisy) estimates the detector sees
    obs: dict = field(default_factory=dict)

    @property
    def apparent_px(self):
        """Rough apparent face size in pixels for a 1920px dashcam."""
        return 38000.0 * self.size_m2 / max(self.distance_m, 1.0) ** 2 * 100.0

    def true_defects(self):
        d = []
        if self.contrast < GT["faded"]:
            d.append("faded")
        if self.occlusion_pct > GT["occluded"]:
            d.append("occluded")
        if abs(self.tilt_deg) > GT["tilted"]:
            d.append("tilted")
        if self.graffiti_pct > GT["damaged_graffiti"]:
            d.append("damaged")
        if self.reflectivity < GT["reflectivity"]:
            d.append("missing_reflectivity")
        return d


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


def generate(n=240, seed=SEED):
    """Generate n signs along a 60 km corridor, sorted by km marker."""
    rng = random.Random(seed)
    types = list(SIGN_TYPES)
    weights = [14, 10, 18, 8, 10, 8, 7, 10, 8, 7]
    signs = []
    for i in range(n):
        st = rng.choices(types, weights)[0]
        shape, colour, crit, size = SIGN_TYPES[st]
        road = rng.choices(list(ROAD_CLASSES), [15, 35, 30, 20])[0]
        # Age/neglect factor drives correlated degradation.
        neglect = rng.betavariate(1.4, 2.8)
        contrast = _clamp(1.0 - 0.85 * neglect + rng.gauss(0, 0.06), 0.05, 1.0)
        reflectivity = _clamp(contrast * rng.uniform(0.55, 1.05)
                              + rng.gauss(0, 0.04), 0.02, 1.0)
        vegetation = _clamp(rng.betavariate(1.1, 4.0) * 90, 0, 95)
        other_occ = _clamp(rng.betavariate(1.0, 5.0) * 60, 0, 80)
        occlusion = _clamp(vegetation * 0.8 + other_occ, 0, 97)
        graffiti = _clamp(rng.betavariate(1.0, 5.5) * 85
                          * (1.4 if road in ("local", "collector") else 0.7), 0, 95)
        tilt = _clamp(rng.gauss(0, 3.5 + 12 * neglect), -38, 38)
        distance = rng.uniform(8, 95)
        traffic = int({"motorway": rng.uniform(1800, 4200),
                       "arterial": rng.uniform(700, 2200),
                       "collector": rng.uniform(200, 900),
                       "local": rng.uniform(30, 350)}[road])
        s = Sign(sign_id=f"SG-{i+1:03d}", sign_type=st, shape=shape,
                 colour=colour, criticality=crit, size_m2=size,
                 km_marker=round(rng.uniform(0, 60), 2), road_class=road,
                 traffic_vph=traffic, tilt_deg=round(tilt, 1),
                 contrast=round(contrast, 3),
                 occlusion_pct=round(occlusion, 1),
                 vegetation_pct=round(vegetation, 1),
                 graffiti_pct=round(graffiti, 1),
                 reflectivity=round(reflectivity, 3),
                 distance_m=round(distance, 1))
        # Camera-estimated values: noise grows with distance.
        k = 0.5 + distance / 60.0
        s.obs = {
            "tilt_deg": round(tilt + rng.gauss(0, 1.3 * k), 1),
            "contrast": round(_clamp(contrast + rng.gauss(0, 0.04 * k), 0, 1), 3),
            "occlusion_pct": round(_clamp(occlusion + rng.gauss(0, 5.0 * k), 0, 100), 1),
            "graffiti_pct": round(_clamp(graffiti + rng.gauss(0, 5.5 * k), 0, 100), 1),
            "reflectivity": round(_clamp(reflectivity + rng.gauss(0, 0.045 * k), 0, 1), 3),
            "distance_m": round(distance * rng.uniform(0.92, 1.08), 1),
        }
        signs.append(s)
    signs.sort(key=lambda s: s.km_marker)
    return signs
