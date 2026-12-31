"""CLI: python -m signguard demo | triage | benchmark"""
import argparse
import json
from .pipeline import run


def main(argv=None):
    p = argparse.ArgumentParser(prog="signguard",
                                description="Road-sign visibility & damage audit")
    p.add_argument("command", choices=["demo", "triage", "benchmark"],
                   nargs="?", default="demo")
    p.add_argument("--signs", type=int, default=240)
    p.add_argument("--budget", type=float, default=40.0,
                   help="crew-hour budget")
    a = p.parse_args(argv)
    _, _, r = run(n=a.signs, budget_h=a.budget)
    b = r["benchmark"]
    if a.command == "benchmark":
        print(json.dumps(b, indent=2))
        return 0
    print(f"SignGuard AI - audited {r['signs_audited']} signs on a "
          f"{r['corridor_km']} km corridor (synthetic, seed {r['seed']})")
    print(f"Bands: {r['bands']}  mean visibility {r['mean_visibility']}")
    print(f"Defect detection: precision {b['micro_precision']} "
          f"recall {b['micro_recall']} F1 {b['micro_f1']} "
          f"(coverage {b['coverage_pct']}%, {b['abstained']} abstained)")
    print(f"Defective signs: {r['defective_signs']}  defects: {r['defect_counts']}")
    print(f"Budget {r['budget_crew_hours']} crew-hours -> exact plan repairs "
          f"{r['exact']['selected']} signs, covers {r['risk_covered_pct']}% "
          f"of total risk (greedy gap {r['greedy_gap_pct']}%)")
    print("Top risks:")
    for t in r["top_risks"][:5]:
        print(f"  {t['sign_id']} {t['sign_type']} km {t['km_marker']} "
              f"visibility {t['visibility']} {','.join(t['defects'])} "
              f"risk {t['risk']}")
    if a.command == "triage":
        print("Crew route (km order):")
        for s in r["crew_route"]:
            print(f"  {s['order']:>2}. km {s['km_marker']:>6} {s['sign_id']} "
                  f"{s['sign_type']} {','.join(s['defects'])} "
                  f"({s['crew_hours']} h)")
    print(f"Completed successfully in {r['runtime_ms']} ms - pure Python, offline")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
