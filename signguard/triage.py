"""Repair triage: risk ranking, crew route, budget-constrained selection.

risk = defect severity x sign criticality x traffic exposure (log-scaled)
       x road-class factor x visibility penalty.
Crew-hours per repair depend on the defect mix. Selection under a crew-hour
budget is greedy by risk/hour, checked against an exact DP knapsack
(0.5 h units) so the optimality gap is measured, not assumed.
"""
import math
from .scene import ROAD_CLASSES
from .defects import severity

CREW_HOURS = {"faded": 1.5, "occluded": 0.75, "tilted": 1.0,
              "damaged": 2.0, "missing_reflectivity": 1.5}
BASE_STOP_H = 0.25  # travel/setup share per stop


def risk(sign, labels, score):
    if not labels:
        return 0.0
    traffic_factor = math.log10(sign.traffic_vph + 10) - 1.0  # ~0.6..2.6
    vis_penalty = 1.0 + max(0.0, (70.0 - (score if score is not None else 40.0))) / 70.0
    return round(severity(labels) * sign.criticality * traffic_factor
                 * ROAD_CLASSES[sign.road_class] * vis_penalty, 2)


def crew_hours(labels):
    if not labels:
        return 0.0
    return round(BASE_STOP_H + max(CREW_HOURS[l] for l in labels)
                 + 0.4 * sum(CREW_HOURS[l] for l in labels[1:]), 2)


def rank(items):
    """items: list of dicts with risk; returns sorted desc by risk."""
    return sorted(items, key=lambda x: -x["risk"])


def greedy_select(items, budget_h):
    """Greedy by risk per crew-hour."""
    order = sorted(items, key=lambda x: -(x["risk"] / x["crew_hours"]))
    chosen, used = [], 0.0
    for it in order:
        if used + it["crew_hours"] <= budget_h + 1e-9:
            chosen.append(it)
            used += it["crew_hours"]
    return chosen, round(used, 2)


def exact_select(items, budget_h):
    """Exact 0/1 knapsack DP in 0.05 h units; value = risk x100 integer."""
    cap = int(round(budget_h * 20))
    costs = [max(1, int(round(it["crew_hours"] * 20))) for it in items]
    values = [int(round(it["risk"] * 100)) for it in items]
    chosen_idx, w = [], cap
    table = [[0] * (cap + 1)]
    for c, v in zip(costs, values):
        prev = table[-1]
        row = prev[:]
        for cap_w in range(c, cap + 1):
            if prev[cap_w - c] + v > row[cap_w]:
                row[cap_w] = prev[cap_w - c] + v
        table.append(row)
    for i in range(len(items), 0, -1):
        if table[i][w] != table[i - 1][w]:
            chosen_idx.append(i - 1)
            w -= costs[i - 1]
    chosen = [items[i] for i in sorted(chosen_idx)]
    return chosen, round(sum(it["crew_hours"] for it in chosen), 2)


def route_order(chosen):
    """Crew drives the corridor once: order stops by km marker."""
    return sorted(chosen, key=lambda x: x["km_marker"])
