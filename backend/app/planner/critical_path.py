"""
THE APPROVAL JOURNEY PLANNER -- part 2: critical path and total time.

Critical Path Method on the dependency graph (a DAG):
  earliest_finish(n) = duration(n) + max(earliest_finish(p) for p in prerequisites(n))
The total journey time is the largest earliest_finish. Walking back through the
prerequisite that set each max gives the CRITICAL PATH: the chain that decides
the total time -- delaying any step on it delays everything, so the user should
start it first. Steps off the path have slack (they can wait without delaying).

Durations: official timeline if a source states one, else a labelled estimate.
If any step on the path is an estimate, the total is reported as an estimate.
Unknown durations count as 0 and are listed separately (never invented).
"""
from dataclasses import dataclass
from .graph import Graph, parallel_levels


@dataclass
class Schedule:
    levels: list[list[str]]
    earliest_start: dict[str, int]
    earliest_finish: dict[str, int]
    slack: dict[str, int]
    critical_path: list[str]
    total_days: int
    total_is_estimate: bool
    unknown_duration: list[str]


def schedule(g: Graph, durations: dict[str, tuple[int | None, bool]]) -> Schedule:
    levels = parallel_levels(g)
    order = [n for lvl in levels for n in lvl]
    es, ef, best_pred = {}, {}, {}
    unknown = [n for n in order if durations[n][0] is None]
    for n in order:
        preds = g.preds(n)
        start = max((ef[p] for p in preds), default=0)
        best_pred[n] = max(preds, key=lambda p: ef[p]) if preds else None
        es[n] = start
        ef[n] = start + (durations[n][0] or 0)
    total = max(ef.values(), default=0)
    # walk back from the node that finishes last
    path, cur = [], (max(order, key=lambda n: ef[n]) if order else None)
    while cur is not None:
        path.append(cur)
        cur = best_pred[cur]
    path.reverse()
    # latest finish without delaying the project -> slack
    lf = {n: total for n in order}
    for n in reversed(order):
        for a, b in g.edges:
            if a == n:
                lf[n] = min(lf[n], lf[b] - (durations[b][0] or 0))
    slack = {n: lf[n] - ef[n] for n in order}
    is_est = any(not durations[n][1] for n in path if durations[n][0] is not None)
    return Schedule(levels, es, ef, slack, path, total, is_est, unknown)
