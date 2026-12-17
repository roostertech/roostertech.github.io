#!/usr/bin/env python3
"""Generate ACSL Junior Contest 4 Graph Theory questions.

Directed graphs are drawn as inline SVG (vertices on a circle, arrowheads
on edges) like the sample papers. Answers are computed from the edge set;
distractors are near-misses and classic errors (counting each undirected
pair once, forgetting the diagonal, off-by-one cycle counts).
"""
import json
import math
import random
from itertools import permutations
from pathlib import Path

LETTERS = "ABCDEF"


def svg_graph(n, edges):
    cx = cy = 95
    radius = 68
    pos = {}
    for i in range(n):
        ang = -math.pi / 2 + 2 * math.pi * i / n
        pos[LETTERS[i]] = (cx + radius * math.cos(ang), cy + radius * math.sin(ang))
    parts = ['<svg viewBox="0 0 190 190" width="230" height="230" '
             'style="display:block;margin:8px auto" role="img" '
             'aria-label="directed graph">']
    edge_set = set(edges)
    for a, b in edges:
        x1, y1 = pos[a]
        x2, y2 = pos[b]
        dx, dy = x2 - x1, y2 - y1
        dist = math.hypot(dx, dy)
        ux, uy = dx / dist, dy / dist
        # Offset bidirectional pairs so both arrows are visible.
        off = 5 if (b, a) in edge_set else 0
        px, py = -uy * off, ux * off
        sx, sy = x1 + ux * 15 + px, y1 + uy * 15 + py
        ex, ey = x2 - ux * 17 + px, y2 - uy * 17 + py
        parts.append(f'<line x1="{sx:.1f}" y1="{sy:.1f}" x2="{ex:.1f}" '
                     f'y2="{ey:.1f}" stroke="currentColor" stroke-width="1.6"/>')
        # Arrowhead at the target end.
        tipx, tipy = x2 - ux * 14 + px, y2 - uy * 14 + py
        bx, by = tipx - ux * 9, tipy - uy * 9
        parts.append(
            f'<polygon points="{tipx:.1f},{tipy:.1f} '
            f'{bx - uy * 4:.1f},{by + ux * 4:.1f} '
            f'{bx + uy * 4:.1f},{by - ux * 4:.1f}" fill="currentColor"/>')
    for i in range(n):
        x, y = pos[LETTERS[i]]
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="13" fill="none" '
                     f'stroke="currentColor" stroke-width="1.8"/>')
        parts.append(f'<text x="{x:.1f}" y="{y + 5:.1f}" text-anchor="middle" '
                     f'font-size="15" fill="currentColor">{LETTERS[i]}</text>')
    parts.append("</svg>")
    return "".join(parts)


def adjacency(n, edges):
    m = [[0] * n for _ in range(n)]
    for a, b in edges:
        m[LETTERS.index(a)][LETTERS.index(b)] = 1
    return m


def matrix_html(n, m):
    header = "".join(f"<th>{LETTERS[i]}</th>" for i in range(n))
    rows = ""
    for i in range(n):
        cells = "".join(f"<td>{m[i][j]}</td>" for j in range(n))
        rows += f"<tr><th>{LETTERS[i]}</th>{cells}</tr>"
    return (f'<table class="trace"><tr><th></th>{header}</tr>{rows}</table>')


def find_cycles(n, edges, start=None):
    """Simple directed cycles, each listed once starting from its
    alphabetically first vertex (or from `start` if given)."""
    adj = {LETTERS[i]: [] for i in range(n)}
    for a, b in edges:
        adj[a].append(b)
    cycles = []
    starts = [start] if start else [LETTERS[i] for i in range(n)]
    for s in starts:
        # DFS paths from s visiting only vertices >= s (so s is the
        # smallest vertex on the cycle and each cycle is found once).
        stack = [(s, [s])]
        while stack:
            node, path = stack.pop()
            for nxt in adj[node]:
                if nxt == s and len(path) >= 2:
                    cycles.append(path + [s])
                elif nxt not in path and (start or nxt > s):
                    stack.append((nxt, path + [nxt]))
    cycles.sort(key=lambda c: (len(c), c))
    return cycles


def paths_of_length(n, edges, length, src=None, dst=None):
    adj = {LETTERS[i]: [] for i in range(n)}
    for a, b in edges:
        adj[a].append(b)
    result = []

    def walk(node, path):
        if len(path) == length + 1:
            if dst is None or node == dst:
                result.append(list(path))
            return
        for nxt in adj[node]:
            walk(nxt, path + [nxt])

    for s in ([src] if src else [LETTERS[i] for i in range(n)]):
        walk(s, [s])
    return result


def near_choices(answer, error_values, rng, lo=0):
    cands = []
    for v in error_values + [answer + d for d in (1, -1, 2, -2, 3, -3, 4, -4)]:
        if (v != answer and v >= lo and v not in cands
                and abs(v - answer) <= max(5, abs(answer) * 0.6)):
            cands.append(v)
    rng.shuffle(cands[:2])  # keep error-model values prominent but varied
    choices = [answer] + cands[:3]
    assert len(choices) == 4, (answer, choices)
    return [str(c) for c in choices]


def rand_graph(rng, n=None, p=None):
    n = n or rng.choice([4, 5, 5, 6])
    p = p or rng.choice([0.3, 0.35, 0.4])
    edges = [(LETTERS[i], LETTERS[j]) for i in range(n) for j in range(n)
             if i != j and rng.random() < p]
    return n, edges


def build(rng, kind):
    for _ in range(500):
        n, edges = rand_graph(rng)
        if not (4 <= len(edges) <= 16):
            continue
        m = adjacency(n, edges)
        prompt_graph = svg_graph(n, edges)
        if kind == "adjacency_ones":
            answer = len(edges)
            pairs = len({tuple(sorted(e)) for e in edges})
            q = {
                "skill": "Graph Theory — adjacency matrix",
                "prompt": ("How many 1s are in the adjacency matrix for the "
                           f"following directed graph?<br>{prompt_graph}"),
                "choices": near_choices(answer, [pairs, n * n - answer,
                                                 answer + n], rng),
                "answer": str(answer),
                "explanation": ("Each directed edge contributes exactly one 1 "
                                "(row = from, column = to):<br>"
                                + matrix_html(n, m)
                                + f"<br>There are {answer} edges, so {answer} "
                                  "entries are 1."),
            }
        elif kind in ("cycles", "cycles_from"):
            start = "A" if kind == "cycles_from" else None
            cycles = find_cycles(n, edges, start)
            if not ((3 if start is None else 2) <= len(cycles) <= 9):
                continue
            answer = len(cycles)
            listing = ", ".join("".join(c) for c in cycles)
            ask = ("How many cycles are there from vertex A in the directed "
                   "graph below?" if start else
                   "How many cycles are there in the directed graph below?")
            q = {
                "skill": "Graph Theory — cycles",
                "prompt": (f"{ask} (A cycle follows the arrows back to its "
                           "start without repeating a vertex; count each "
                           f"cycle once.)<br>{prompt_graph}"),
                "choices": near_choices(answer, [answer + 2], rng),
                "answer": str(answer),
                "explanation": (f"By inspection, the cycles are: {listing}. "
                                f"That is {answer} cycles."),
            }
        elif kind == "paths2":
            paths = paths_of_length(n, edges, 2)
            if not (5 <= len(paths) <= 40):
                continue
            answer = len(paths)
            by_mid = {}
            for pth in paths:
                by_mid.setdefault(pth[1], []).append("".join(pth))
            detail = "; ".join(f"through {k}: {len(v)}"
                                for k, v in sorted(by_mid.items()))
            q = {
                "skill": "Graph Theory — paths of length 2",
                "prompt": ("How many paths of length 2 are there in the "
                           f"following directed graph?<br>{prompt_graph}"),
                "choices": near_choices(answer, [len(edges) * 2], rng),
                "answer": str(answer),
                "explanation": ("A path of length 2 is two arrows in a row. "
                                "Counting by the middle vertex — each arrow "
                                "into it can pair with each arrow out of it: "
                                f"{detail}. Total: {answer}."),
            }
        elif kind == "pairs_no_path2":
            paths = paths_of_length(n, edges, 2)
            reached = {(p[0], p[2]) for p in paths}
            answer = n * n - len(reached)
            if answer < 2:
                continue
            m2 = [[1 if (LETTERS[i], LETTERS[j]) in reached else 0
                   for j in range(n)] for i in range(n)]
            q = {
                "skill": "Graph Theory — paths of length 2",
                "prompt": ("How many ordered pairs of vertices do not have "
                           "a path of length 2 between them in the following "
                           "directed graph? For example, (B, A) means from "
                           f"B to A.<br>{prompt_graph}"),
                "choices": near_choices(answer, [len(reached), n * n - answer + 1], rng),
                "answer": str(answer),
                "explanation": ("Square the adjacency matrix; a nonzero entry "
                                "means a path of length 2 exists. The "
                                "reachability pattern is:<br>"
                                + matrix_html(n, m2)
                                + f"<br>Of the {n * n} ordered pairs, "
                                  f"{len(reached)} have a path of length 2, "
                                  f"so {n * n} − {len(reached)} = {answer} "
                                  "do not."),
            }
        elif kind == "paths3_between":
            src, dst = rng.sample([LETTERS[i] for i in range(n)], 2)
            paths = paths_of_length(n, edges, 3, src, dst)
            if not (2 <= len(paths) <= 8):
                continue
            answer = len(paths)
            listing = ", ".join("".join(p) for p in paths)
            q = {
                "skill": "Graph Theory — paths of length 3",
                "prompt": (f"How many paths of length 3 are there from {src} "
                           f"to {dst} in the following directed graph?"
                           f"<br>{prompt_graph}"),
                "choices": near_choices(answer, [answer + 2], rng),
                "answer": str(answer),
                "explanation": (f"The paths of length 3 from {src} to {dst} "
                                f"are: {listing}. That is {answer}."),
            }
        elif kind == "degrees":
            vertex = rng.choice([LETTERS[i] for i in range(n)])
            out_d = sum(1 for a, _ in edges if a == vertex)
            in_d = sum(1 for _, b in edges if b == vertex)
            which = rng.choice(["out", "in", "diff"])
            if which == "out":
                answer, ask = out_d, f"What is the out-degree of vertex {vertex}?"
                expl = (f"Count the arrows leaving {vertex}: "
                        + ", ".join(f"{a}→{b}" for a, b in edges if a == vertex)
                        + f". Out-degree = {answer}.")
                errors = [in_d, out_d + in_d]
            elif which == "in":
                answer, ask = in_d, f"What is the in-degree of vertex {vertex}?"
                expl = (f"Count the arrows entering {vertex}: "
                        + ", ".join(f"{a}→{b}" for a, b in edges if b == vertex)
                        + f". In-degree = {answer}.")
                errors = [out_d, out_d + in_d]
            else:
                answer = out_d - in_d
                ask = (f"For vertex {vertex}, what is out-degree minus "
                       "in-degree?")
                expl = (f"{vertex} has {out_d} arrows leaving and {in_d} "
                        f"entering, so {out_d} − {in_d} = {answer}.")
                errors = [in_d - out_d, out_d + in_d]
            q = {
                "skill": "Graph Theory — degrees",
                "prompt": f"{ask}<br>{prompt_graph}",
                "choices": near_choices(answer, errors, rng, lo=-9),
                "answer": str(answer),
                "explanation": expl,
            }
        elif kind == "matrix_given":
            ask_kind = rng.choice(["edges", "out_degree", "entry"])
            vertex = rng.choice([LETTERS[i] for i in range(n)])
            if ask_kind == "edges":
                answer = len(edges)
                ask = ("The adjacency matrix of a directed graph is shown "
                       "below. How many edges does the graph have?")
                expl = (f"Each 1 is one directed edge. Counting the 1s gives "
                        f"{answer} edges.")
                errors = [n * n - answer, answer // 2]
            elif ask_kind == "out_degree":
                answer = sum(m[LETTERS.index(vertex)])
                ask = ("The adjacency matrix of a directed graph is shown "
                       f"below. What is the out-degree of vertex {vertex}?")
                expl = (f"Row {vertex} lists the edges leaving {vertex}; it "
                        f"contains {answer} ones, so the out-degree is "
                        f"{answer}.")
                errors = [sum(m[i][LETTERS.index(vertex)] for i in range(n))]
            else:
                other = rng.choice([LETTERS[i] for i in range(n)])
                answer = m[LETTERS.index(vertex)][LETTERS.index(other)]
                ask = ("The adjacency matrix of a directed graph is shown "
                       f"below. Is there an edge from {vertex} to {other}? "
                       "Answer 1 for yes, 0 for no.")
                expl = (f"Look at row {vertex}, column {other}: the entry is "
                        f"{answer}, so there {'is' if answer else 'is no'} "
                        f"edge {vertex}→{other}.")
                errors = [1 - answer]
                q = {
                    "skill": "Graph Theory — adjacency matrix",
                    "prompt": f"{ask}<br>{matrix_html(n, m)}",
                    "choices": ["1", "0", "2", str(n)],
                    "answer": str(answer),
                    "explanation": expl,
                }
                return q
            q = {
                "skill": "Graph Theory — adjacency matrix",
                "prompt": f"{ask}<br>{matrix_html(n, m)}",
                "choices": near_choices(answer, errors, rng),
                "answer": str(answer),
                "explanation": expl,
            }
        else:
            raise ValueError(kind)
        return q
    raise RuntimeError(f"could not build {kind}")


def main():
    quotas = [("adjacency_ones", 8), ("cycles", 10), ("cycles_from", 6),
              ("paths2", 8), ("pairs_no_path2", 6), ("paths3_between", 4),
              ("degrees", 4), ("matrix_given", 4)]
    rng = random.Random(20261216)
    questions, seen = [], set()
    for kind, quota in quotas:
        made = 0
        while made < quota:
            q = build(rng, kind)
            if q["prompt"] in seen:
                continue
            seen.add(q["prompt"])
            questions.append({"id": len(questions) + 1, **q})
            made += 1
    assert len(questions) == 50
    out = Path(__file__).resolve().parent.parent / "data" / "graph-theory.json"
    out.write_text(json.dumps(questions, indent=2) + "\n")
    from collections import Counter
    print("questions:", len(questions))
    print(Counter(q["skill"] for q in questions))
    for q in questions:
        print(q["id"], q["skill"], "| answer:", q["answer"],
              "| choices:", q["choices"])


if __name__ == "__main__":
    main()
