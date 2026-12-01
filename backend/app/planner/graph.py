"""
THE APPROVAL JOURNEY PLANNER -- part 1: the dependency graph and parallel plan.

Each applicable approval is a node; "needs this first" is an arrow dep -> approval.
Dependencies on approvals that do NOT apply to this business are dropped.

Parallel plan = Kahn's topological sort, processed level by level:
  level 0: approvals with no prerequisites   -> can all be filed on day 1
  level k: approvals whose prerequisites are all in earlier levels
A cycle in the rule book is reported as an error (it would make planning impossible).
"""
from dataclasses import dataclass


class CycleError(Exception):
    pass


@dataclass
class Graph:
    nodes: list[str]
    edges: list[tuple[str, str]]          # (prerequisite, approval)

    def preds(self, n: str) -> list[str]:
        return [a for a, b in self.edges if b == n]


def build_graph(applicable: dict[str, list[str]]) -> Graph:
    """applicable: rule_id -> its depends_on list (only rules that APPLY)."""
    nodes = list(applicable)
    edges = [(d, n) for n, deps in applicable.items() for d in deps if d in applicable]
    return Graph(nodes, edges)


def parallel_levels(g: Graph) -> list[list[str]]:
    indeg = {n: 0 for n in g.nodes}
    for _, b in g.edges:
        indeg[b] += 1
    level = sorted(n for n, d in indeg.items() if d == 0)
    levels, done = [], 0
    while level:
        levels.append(level)
        done += len(level)
        nxt = []
        for n in level:
            for a, b in g.edges:
                if a == n:
                    indeg[b] -= 1
                    if indeg[b] == 0:
                        nxt.append(b)
        level = sorted(nxt)
    if done != len(g.nodes):
        stuck = sorted(n for n, d in indeg.items() if d > 0)
        raise CycleError(f"Dependency cycle among: {stuck}")
    return levels
