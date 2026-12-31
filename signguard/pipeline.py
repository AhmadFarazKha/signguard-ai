"""End-to-end audit pipeline: generate -> score -> classify -> triage."""
import time
from collections import Counter
from .scene import generate, SEED
from .scoring import visibility, band
from .defects import classify, benchmark, severity
from .triage import risk, crew_hours, rank, greedy_select, exact_select, route_order

BUDGET_H = 40.0  # one crew-week of repair hours


def run(n=240, seed=SEED, budget_h=BUDGET_H):
    t0 = time.perf_counter()
    signs = generate(n=n, seed=seed)
    rows = []
    for s in signs:
        vis = visibility(s)
        labels = [] if vis["abstain"] else classify(s)
        rows.append({
            "sign_id": s.sign_id, "sign_type": s.sign_type, "shape": s.shape,
            "colour": s.colour, "criticality": s.criticality,
            "km_marker": s.km_marker, "road_class": s.road_class,
            "traffic_vph": s.traffic_vph,
            "visibility": vis["score"], "uncertainty": vis["uncertainty"],
            "band": band(vis["score"]), "abstain": vis["abstain"],
            "abstain_reason": vis["reason"],
            "defects": labels, "severity": severity(labels),
            "risk": risk(s, labels, vis["score"]),
            "crew_hours": crew_hours(labels),
            "obs": s.obs,
        })
    abstained = {r["sign_id"] for r in rows if r["abstain"]}
    bench = benchmark(signs, abstained)
    defective = [r for r in rows if r["defects"]]
    ranked = rank(defective)
    greedy, greedy_h = greedy_select(defective, budget_h)
    exact, exact_h = exact_select(defective, budget_h)
    greedy_risk = round(sum(r["risk"] for r in greedy), 2)
    exact_risk = round(sum(r["risk"] for r in exact), 2)
    route = route_order(exact)
    bands = Counter(r["band"] for r in rows)
    defect_counts = Counter(l for r in rows for l in r["defects"])
    scored = [r["visibility"] for r in rows if r["visibility"] is not None]
    total_risk = round(sum(r["risk"] for r in defective), 2)
    results = {
        "seed": seed, "signs_audited": len(rows), "corridor_km": 60,
        "synthetic": True,
        "bands": {k: bands.get(k, 0) for k in
                  ("good", "watch", "poor", "critical", "recheck")},
        "mean_visibility": round(sum(scored) / len(scored), 1) if scored else None,
        "defective_signs": len(defective),
        "defect_counts": dict(defect_counts),
        "benchmark": bench,
        "budget_crew_hours": budget_h,
        "greedy": {"selected": len(greedy), "hours": greedy_h,
                   "risk_covered": greedy_risk},
        "exact": {"selected": len(exact), "hours": exact_h,
                  "risk_covered": exact_risk},
        "greedy_gap_pct": round(100.0 * (exact_risk - greedy_risk)
                                / exact_risk, 2) if exact_risk else 0.0,
        "total_risk": total_risk,
        "risk_covered_pct": round(100.0 * exact_risk / total_risk, 1)
        if total_risk else 0.0,
        "top_risks": [{k: r[k] for k in ("sign_id", "sign_type", "km_marker",
                                         "road_class", "traffic_vph",
                                         "visibility", "defects", "risk",
                                         "crew_hours")}
                      for r in ranked[:10]],
        "crew_route": [{"order": i + 1, "sign_id": r["sign_id"],
                        "sign_type": r["sign_type"], "km_marker": r["km_marker"],
                        "defects": r["defects"], "risk": r["risk"],
                        "crew_hours": r["crew_hours"]}
                       for i, r in enumerate(route)],
        "runtime_ms": round((time.perf_counter() - t0) * 1000, 1),
    }
    return signs, rows, results
