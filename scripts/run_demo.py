"""Run the demo and write outputs/results.json + PNG charts."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from signguard.pipeline import run
from signguard.charts import corridor_chart, defect_chart, triage_chart

ROOT = os.path.join(os.path.dirname(__file__), "..")


def main():
    _, rows, r = run()
    os.makedirs(os.path.join(ROOT, "outputs"), exist_ok=True)
    corridor_chart(rows, os.path.join(ROOT, "outputs", "corridor_audit.png"))
    defect_chart(r, os.path.join(ROOT, "outputs", "defects.png"))
    triage_chart(r, os.path.join(ROOT, "outputs", "triage.png"))
    with open(os.path.join(ROOT, "outputs", "results.json"), "w") as f:
        json.dump(r, f, indent=2)
    print(json.dumps({k: r[k] for k in
                      ("bands", "mean_visibility", "defective_signs",
                       "defect_counts", "exact", "greedy_gap_pct",
                       "risk_covered_pct", "runtime_ms")}, indent=2))
    b = r["benchmark"]
    print(f"F1 {b['micro_f1']} precision {b['micro_precision']} "
          f"recall {b['micro_recall']} coverage {b['coverage_pct']}%")


if __name__ == "__main__":
    main()
