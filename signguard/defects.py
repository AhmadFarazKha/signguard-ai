"""Multi-label defect classification from OBSERVED values only.

Thresholds are the detector's operating points, deliberately not identical
to ground truth: combined with measurement noise this produces honest
false positives/negatives for the benchmark.
"""
from .scene import DEFECT_LABELS

# detector operating points
DET = {"faded": 0.46, "occluded": 34.0, "tilted": 11.5,
       "damaged_graffiti": 29.0, "reflectivity": 0.36}

SEVERITY = {"faded": 2.0, "occluded": 3.0, "tilted": 1.5,
            "damaged": 2.5, "missing_reflectivity": 2.5}


def classify(sign):
    """Return list of predicted defect labels ([] means ok)."""
    o = sign.obs
    d = []
    if o["contrast"] < DET["faded"]:
        d.append("faded")
    if o["occlusion_pct"] > DET["occluded"]:
        d.append("occluded")
    if abs(o["tilt_deg"]) > DET["tilted"]:
        d.append("tilted")
    if o["graffiti_pct"] > DET["damaged_graffiti"]:
        d.append("damaged")
    if o["reflectivity"] < DET["reflectivity"]:
        d.append("missing_reflectivity")
    return d


def severity(labels):
    """Combined severity: worst defect dominates, extras add half weight."""
    if not labels:
        return 0.0
    vals = sorted((SEVERITY[l] for l in labels), reverse=True)
    return round(vals[0] + 0.5 * sum(vals[1:]), 2)


def benchmark(signs, abstained_ids):
    """Precision/recall/F1 per label + micro/macro vs ground truth.

    Abstained signs are excluded from scoring and reported as coverage,
    never silently counted as correct.
    """
    scored = [s for s in signs if s.sign_id not in abstained_ids]
    per = {}
    tp = fp = fn = 0
    for label in DEFECT_LABELS:
        l_tp = l_fp = l_fn = 0
        for s in scored:
            pred = label in classify(s)
            true = label in s.true_defects()
            if pred and true:
                l_tp += 1
            elif pred:
                l_fp += 1
            elif true:
                l_fn += 1
        p = l_tp / (l_tp + l_fp) if l_tp + l_fp else 1.0
        r = l_tp / (l_tp + l_fn) if l_tp + l_fn else 1.0
        f1 = 2 * p * r / (p + r) if p + r else 0.0
        per[label] = {"tp": l_tp, "fp": l_fp, "fn": l_fn,
                      "precision": round(p, 3), "recall": round(r, 3),
                      "f1": round(f1, 3)}
        tp += l_tp; fp += l_fp; fn += l_fn
    mp = tp / (tp + fp) if tp + fp else 1.0
    mr = tp / (tp + fn) if tp + fn else 1.0
    mf1 = 2 * mp * mr / (mp + mr) if mp + mr else 0.0
    macro = sum(v["f1"] for v in per.values()) / len(per)
    ok_true = sum(1 for s in scored if not s.true_defects())
    ok_pred = sum(1 for s in scored if not classify(s))
    return {"per_label": per, "micro_precision": round(mp, 3),
            "micro_recall": round(mr, 3), "micro_f1": round(mf1, 3),
            "macro_f1": round(macro, 3), "scored_signs": len(scored),
            "abstained": len(signs) - len(scored),
            "coverage_pct": round(100.0 * len(scored) / max(1, len(signs)), 1),
            "truly_ok": ok_true, "predicted_ok": ok_pred}
