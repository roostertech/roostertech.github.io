#!/usr/bin/env python3
"""Generate ACSL Junior Contest 4 Digital Electronics questions.

Circuits are drawn as inline SVG logic-gate diagrams like the sample
papers. Answers come from evaluating the gate tree over all input
assignments; simplification uses Quine-McCluskey minimal sum-of-products.
Distractors are gate-misreading mutations (AND read as OR, dropped NOT
bubble, swapped input) and are checked to be non-equivalent to the key.
"""
import itertools
import json
import random
from pathlib import Path

VARS3 = ["A", "B", "C"]
VARS4 = ["A", "B", "C", "D"]


# --------------------------------------------------------------- expressions
def ev(e, env):
    kind = e[0]
    if kind == "var":
        return env[e[1]]
    if kind == "not":
        return not ev(e[1], env)
    a, b = ev(e[1], env), ev(e[2], env)
    return {"and": a and b, "or": a or b, "nand": not (a and b),
            "nor": not (a or b), "xor": a != b}[kind]


def truth_table(e, vars_):
    rows = []
    for bits in itertools.product([0, 1], repeat=len(vars_)):
        env = dict(zip(vars_, bits))
        rows.append((bits, 1 if ev(e, env) else 0))
    return rows


def equivalent(e1, e2, vars_):
    return all(ev(e1, dict(zip(vars_, bits))) ==
               ev(e2, dict(zip(vars_, bits)))
               for bits in itertools.product([0, 1], repeat=len(vars_)))


def overline(text):
    return f'<span style="text-decoration:overline">{text}</span>'


PREC = {"or": 1, "xor": 1, "and": 2}


def render(e, parent_prec=0):
    kind = e[0]
    if kind == "var":
        return e[1]
    if kind == "not":
        inner = e[1]
        if inner[0] in ("and", "or"):
            return overline(render(inner, 0).replace("(", "").replace(")", "")
                            if False else render_bare(inner))
        return overline(render(inner, 0))
    if kind in ("nand", "nor"):
        return overline(render_bare((("and" if kind == "nand" else "or"),
                                      e[1], e[2])))
    prec = PREC[kind]
    if kind == "and":
        text = render(e[1], prec) + render(e[2], prec)
    elif kind == "or":
        text = render(e[1], prec) + " + " + render(e[2], prec)
    else:  # xor
        text = render(e[1], prec) + " ⊕ " + render(e[2], prec)
    return f"({text})" if prec < parent_prec else text


def render_bare(e):
    """Render inside an overbar, where the bar itself groups."""
    kind = e[0]
    if kind == "and":
        return render(e[1], 2) + render(e[2], 2)
    if kind == "or":
        return render(e[1], 1) + " + " + render(e[2], 1)
    return render(e, 0)


# --------------------------------------------------------------- simplify
def prime_implicants(minterms, n):
    terms = {(m, 0) for m in minterms}  # (value, dash mask)
    primes = set()
    while terms:
        combined, used = set(), set()
        for a, b in itertools.combinations(sorted(terms), 2):
            if a[1] == b[1]:
                diff = a[0] ^ b[0]
                if diff and diff & (diff - 1) == 0 and not diff & a[1]:
                    combined.add((a[0] & ~diff, a[1] | diff))
                    used.add(a)
                    used.add(b)
        primes |= terms - used
        terms = combined
    return primes


def covers(term, minterm):
    value, dash = term
    return (minterm & ~dash) == value


def minimal_sops(e, vars_):
    """All minimal-cost SOP covers as lists of (value, dash) terms."""
    n = len(vars_)
    minterms = [sum(b << (n - 1 - i) for i, b in enumerate(bits))
                for bits, out in truth_table(e, vars_) if out]
    if not minterms:
        return [[]]  # constant 0
    if len(minterms) == 2 ** n:
        return [[(0, (1 << n) - 1)]]  # constant 1
    primes = sorted(prime_implicants(minterms, n))
    best = None
    results = []
    for r in range(1, len(primes) + 1):
        for combo in itertools.combinations(primes, r):
            if all(any(covers(t, m) for t in combo) for m in minterms):
                cost = (r, sum(n - bin(t[1]).count("1") for t in combo))
                if best is None or cost < best:
                    best, results = cost, [list(combo)]
                elif cost == best:
                    results.append(list(combo))
        if results:
            break
    return results


def sop_to_expr(terms, vars_):
    n = len(vars_)
    if not terms:
        return ("const", 0)
    if len(terms) == 1 and terms[0][1] == (1 << n) - 1:
        return ("const", 1)
    term_exprs = []
    for value, dash in terms:
        lits = []
        for i, v in enumerate(vars_):
            bit = 1 << (n - 1 - i)
            if dash & bit:
                continue
            lits.append(("var", v) if value & bit else ("not", ("var", v)))
        expr = lits[0]
        for lit in lits[1:]:
            expr = ("and", expr, lit)
        term_exprs.append(expr)
    expr = term_exprs[0]
    for t in term_exprs[1:]:
        expr = ("or", expr, t)
    return expr


def render_sop(terms, vars_):
    expr = sop_to_expr(terms, vars_)
    if expr[0] == "const":
        return str(expr[1])
    return render(expr)


def sop_literals(terms, vars_):
    n = len(vars_)
    return sum(n - bin(t[1]).count("1") for t in terms)


# --------------------------------------------------------------- circuit SVG
def leaves(e):
    if e[0] == "var":
        return [e]
    if e[0] == "not":
        return leaves(e[1])
    return leaves(e[1]) + leaves(e[2])


def height(e):
    if e[0] == "var":
        return 0
    if e[0] == "not":
        return 1 + height(e[1])
    return 1 + max(height(e[1]), height(e[2]))


GATE_W = {"and": 32, "nand": 40, "or": 36, "nor": 44, "xor": 42, "not": 34}


def gate_path(kind, x, y):
    if kind in ("and", "nand"):
        body = (f"M {x},{y - 16} L {x + 16},{y - 16} "
                f"A 16,16 0 0 1 {x + 16},{y + 16} L {x},{y + 16} Z")
        bubble = (f'<circle cx="{x + 36}" cy="{y}" r="4" fill="none" '
                  f'stroke="currentColor" stroke-width="1.6"/>'
                  if kind == "nand" else "")
        return body, bubble
    if kind in ("or", "nor", "xor"):
        shift = 6 if kind == "xor" else 0
        gx = x + shift
        body = (f"M {gx},{y - 16} Q {gx + 22},{y - 16} {gx + 36},{y} "
                f"Q {gx + 22},{y + 16} {gx},{y + 16} "
                f"Q {gx + 10},{y} {gx},{y - 16} Z")
        extra = (f'<path d="M {x},{y - 16} Q {x + 10},{y} {x},{y + 16}" '
                 f'fill="none" stroke="currentColor" stroke-width="1.6"/>'
                 if kind == "xor" else "")
        bubble = (f'<circle cx="{gx + 40}" cy="{y}" r="4" fill="none" '
                  f'stroke="currentColor" stroke-width="1.6"/>'
                  if kind == "nor" else "")
        return body, extra + bubble
    # not
    body = f"M {x},{y - 14} L {x},{y + 14} L {x + 26},{y} Z"
    bubble = (f'<circle cx="{x + 30}" cy="{y}" r="4" fill="none" '
              f'stroke="currentColor" stroke-width="1.6"/>')
    return body, bubble


def svg_circuit(e):
    leaf_list = leaves(e)
    leaf_y = {}
    parts = []
    wires = []

    # Assign each leaf occurrence a row.
    counter = [0]

    def layout(node):
        """Return (output_point, y). Draw gates/wires into parts/wires."""
        if node[0] == "var":
            y = 26 + counter[0] * 38
            counter[0] += 1
            parts.append(f'<text class="terminal" x="8" y="{y + 5}" '
                         f'font-size="15" fill="currentColor">{node[1]}</text>')
            return (30, y), y
        kind = node[0]
        children = [node[1]] if kind == "not" else [node[1], node[2]]
        child_points = [layout(c) for c in children]
        ys = [p[1] for p in child_points]
        y = sum(ys) / len(ys)
        gx = 62 + (height(node) - 1) * 92
        if kind == "not":
            in_ports = [(gx, y)]
        else:
            in_ports = [(gx + (4 if kind in ("or", "nor", "xor") else 0),
                         y - 9), (gx + (4 if kind in ("or", "nor", "xor")
                                      else 0), y + 9)]
        out_port = (gx + GATE_W[kind], y)
        for (cx_, cy_), (px_, py_) in zip([p[0] for p in child_points],
                                          in_ports):
            midx = (cx_ + px_) / 2
            wires.append(f'<polyline points="{cx_},{cy_} {midx},{cy_} '
                         f'{midx},{py_} {px_},{py_}" fill="none" '
                         f'stroke="currentColor" stroke-width="1.6"/>')
        body, extra = gate_path(kind, gx, y)
        in_attr = ";".join(f"{px_},{py_}" for px_, py_ in in_ports)
        parts.append(f'<path class="gate" data-gate="{kind}" '
                     f'data-in="{in_attr}" data-out="{out_port[0]},{out_port[1]}" '
                     f'd="{body}" fill="none" stroke="currentColor" '
                     f'stroke-width="1.6"/>' + extra)
        return out_port, y

    out_point, out_y = layout(e)
    end_x = out_point[0] + 42
    wires.append(f'<polyline points="{out_point[0]},{out_point[1]} '
                 f'{end_x},{out_point[1]}" fill="none" '
                 f'stroke="currentColor" stroke-width="1.6"/>')
    parts.append(f'<text x="{end_x + 6}" y="{out_point[1] + 5}" '
                 f'font-size="15" fill="currentColor">F</text>')
    width = end_x + 30
    height_px = 26 + len(leaf_list) * 38
    svg = (f'<svg viewBox="0 0 {width} {height_px}" width="{min(width, 420)}" '
           f'style="display:block;margin:8px auto;max-width:100%" role="img" '
           f'aria-label="digital circuit">'
           + "".join(wires) + "".join(parts) + "</svg>")
    return svg


# --------------------------------------------------------------- generation
def rand_expr(rng, vars_, depth):
    if depth == 0 or (depth == 1 and rng.random() < 0.25):
        return ("var", rng.choice(vars_))
    kind = rng.choices(["and", "or", "nand", "nor", "not", "xor"],
                       weights=[3, 3, 2, 2, 1.5, 0.7])[0]
    if kind == "not":
        return ("not", rand_expr(rng, vars_, depth - 1))
    return (kind, rand_expr(rng, vars_, depth - 1),
            rand_expr(rng, vars_, depth - 1))


def mutations(e, vars_):
    """Plausible misreadings of the circuit/expression."""
    results = []

    def walk(node, rebuild):
        kind = node[0]
        if kind == "var":
            for v in vars_:
                if v != node[1]:
                    results.append(rebuild(("var", v)))
            return
        if kind == "not":
            results.append(rebuild(node[1]))  # dropped bubble
            walk(node[1], lambda c: rebuild(("not", c)))
            return
        flip = {"and": "or", "or": "and", "nand": "and", "nor": "or",
                "xor": "or"}[kind]
        results.append(rebuild((flip, node[1], node[2])))
        if kind in ("and", "or"):
            results.append(rebuild(("nand" if kind == "and" else "nor",
                                    node[1], node[2])))
        walk(node[1], lambda c: rebuild((kind, c, node[2])))
        walk(node[2], lambda c: rebuild((kind, node[1], c)))

    walk(e, lambda x: x)
    return results


def expr_choices(rng, answer_expr, vars_, simplify=False):
    answer = render(answer_expr)
    cands = []
    for m in mutations(answer_expr, vars_):
        if equivalent(m, answer_expr, vars_):
            continue
        if simplify:
            sops = minimal_sops(m, vars_)
            text = render_sop(sops[0], vars_)
            cand_expr = sop_to_expr(sops[0], vars_)
            if cand_expr[0] == "const" or equivalent(cand_expr, answer_expr,
                                                      vars_):
                continue
        else:
            text = render(m)
        if text != answer and text not in cands:
            cands.append(text)
    rng.shuffle(cands)
    if len(cands) < 3:
        return None
    return [answer] + cands[:3]


def near_choices(answer, rng, hi):
    cands = [answer + d for d in (1, -1, 2, -2, 3, -3)
             if 0 <= answer + d <= hi]
    rng.shuffle(cands)
    choices = [answer] + cands[:3]
    assert len(choices) == 4
    return [str(c) for c in choices]


def gate_trace(e):
    """Bottom-up description of gate outputs for the explanation."""
    lines = []

    def walk(node):
        if node[0] == "var":
            return node[1]
        if node[0] == "not":
            inner = walk(node[1])
            lines.append(f"NOT gate: {overline(inner)}")
            return overline(inner) if len(inner) == 1 else overline(f"({inner})")
        left, right = walk(node[1]), walk(node[2])
        name = node[0].upper()
        lines.append(f"{name} gate on {left} and {right}: "
                     f"{render(node)}")
        return render(node)

    walk(e)
    return "<br>".join(lines)


def build(rng, kind):
    for _ in range(800):
        vars_ = VARS4 if (kind == "count" and rng.random() < 0.35) else VARS3
        e = rand_expr(rng, vars_, rng.choice([2, 2, 3]))
        leaf_vars = [leaf[1] for leaf in leaves(e)]
        if not (3 <= len(leaf_vars) <= 5) or height(e) < 2:
            continue
        if set(leaf_vars) != set(vars_):
            continue
        if any(leaf_vars.count(v) > 2 for v in vars_):
            continue
        def has_twin(node):
            if node[0] == "var":
                return False
            if node[0] == "not":
                return node[1][0] == "not" or has_twin(node[1])
            return node[1] == node[2] or has_twin(node[1]) or has_twin(node[2])
        if has_twin(e):
            continue
        def neg_depth(node):
            if node[0] == "var":
                return 0
            if node[0] == "not":
                return 1 + neg_depth(node[1])
            own = 1 if node[0] in ("nand", "nor") else 0
            return own + max(neg_depth(node[1]), neg_depth(node[2]))
        if neg_depth(e) > 2:
            continue
        rows = truth_table(e, vars_)
        true_count = sum(out for _, out in rows)
        if kind == "translate":
            choices = expr_choices(rng, e, vars_)
            if choices is None:
                continue
            return {
                "skill": "Digital Electronics — circuit to expression",
                "prompt": ("Translate the following digital circuit into a "
                           f"Boolean expression.<br>{svg_circuit(e)}"),
                "choices": choices,
                "answer": choices[0],
                "explanation": ("Work from the inputs to the output, one "
                                "gate at a time:<br>" + gate_trace(e)
                                + f"<br>So F = {render(e)}."),
            }
        if kind == "simplify_circuit":
            sops = minimal_sops(e, vars_)
            if len(sops) != 1:
                continue
            terms = sops[0]
            if sop_literals(terms, vars_) > 3 or len(terms) > 2:
                continue
            answer_expr = sop_to_expr(terms, vars_)
            if answer_expr[0] == "const":
                continue
            if render(answer_expr) == render(e):
                continue
            choices = expr_choices(rng, answer_expr, vars_, simplify=True)
            if choices is None:
                continue
            return {
                "skill": "Digital Electronics — simplify circuit",
                "prompt": ("Simplify the Boolean expression represented by "
                           f"the following digital circuit.<br>{svg_circuit(e)}"),
                "choices": choices,
                "answer": choices[0],
                "explanation": (f"The circuit is F = {render(e)}. Simplifying "
                                "(absorption, complement and De Morgan laws; "
                                "equivalently, checking all "
                                f"{2 ** len(vars_)} assignments) gives "
                                f"F = {render(answer_expr)}."),
            }
        if kind == "count":
            total = 2 ** len(vars_)
            if not (1 <= true_count <= total - 1):
                continue
            want_true = rng.random() < 0.7
            answer = true_count if want_true else total - true_count
            word = "TRUE" if want_true else "FALSE"
            tuple_word = {3: "triples", 4: "quadruples"}[len(vars_)]
            satisfying = [bits for bits, out in rows
                          if out == (1 if want_true else 0)]
            listing = ", ".join("(" + ",".join(str(b) for b in bits) + ")"
                                for bits in satisfying[:10])
            if len(satisfying) > 10:
                listing += ", …"
            return {
                "skill": "Digital Electronics — count assignments",
                "prompt": (f"How many ordered {tuple_word} make the following "
                           f"digital circuit {word}?<br>{svg_circuit(e)}"),
                "choices": near_choices(answer, rng, total),
                "answer": str(answer),
                "explanation": (f"The circuit is F = {render(e)}. Checking "
                                f"all {total} assignments, F is {word} for "
                                f"{listing} — {answer} of the {total} "
                                f"ordered {tuple_word}."),
            }
        if kind == "which_triple":
            if not (1 <= true_count <= 6):
                continue
            good = [bits for bits, out in rows if out]
            bad = [bits for bits, out in rows if not out]
            answer_bits = rng.choice(good)
            # Distractors: false assignments one bit away where possible.
            near_bad = sorted(bad, key=lambda b: sum(
                x != y for x, y in zip(b, answer_bits)))
            distract = near_bad[:3]
            if len(distract) < 3:
                continue

            def fmt(bits):
                return ("(" + ", ".join(f"{v}={b}" for v, b in
                                        zip(vars_, bits)) + ")")

            choices = [fmt(answer_bits)] + [fmt(b) for b in distract]
            return {
                "skill": "Digital Electronics — satisfying assignment",
                "prompt": ("Which ordered triple makes the following digital "
                           f"circuit TRUE?<br>{svg_circuit(e)}"),
                "choices": choices,
                "answer": choices[0],
                "explanation": (f"The circuit is F = {render(e)}. Substituting "
                                f"{fmt(answer_bits)} gives F = 1; each other "
                                "choice gives F = 0."),
            }
        if kind == "expression":
            sub = rng.choice(["simplify", "count"])
            if sub == "simplify":
                sops = minimal_sops(e, vars_)
                if len(sops) != 1:
                    continue
                terms = sops[0]
                answer_expr = sop_to_expr(terms, vars_)
                if answer_expr[0] == "const":
                    continue
                if render(answer_expr) == render(e):
                    continue
                if sop_literals(terms, vars_) > 3:
                    continue
                choices = expr_choices(rng, answer_expr, vars_, simplify=True)
                if choices is None:
                    continue
                return {
                    "skill": "Digital Electronics — simplify expression",
                    "prompt": (f"Simplify the Boolean expression {render(e)}."),
                    "choices": choices,
                    "answer": choices[0],
                    "explanation": (f"Using absorption, complement and De "
                                    f"Morgan laws, {render(e)} simplifies to "
                                    f"{render(answer_expr)} (the two agree "
                                    "on all 8 assignments)."),
                }
            else:
                if not (1 <= true_count <= 7):
                    continue
                satisfying = [bits for bits, out in rows if out]
                listing = ", ".join("(" + ",".join(str(b) for b in bits) + ")"
                                    for bits in satisfying)
                return {
                    "skill": "Digital Electronics — count assignments",
                    "prompt": ("How many ordered triples make the Boolean "
                               f"expression {render(e)} TRUE?"),
                    "choices": near_choices(true_count, rng, 8),
                    "answer": str(true_count),
                    "explanation": (f"Checking all 8 assignments, the "
                                    f"expression is TRUE for {listing} — "
                                    f"{true_count} of the 8 ordered triples."),
                }
    raise RuntimeError(f"could not build {kind}")


def main():
    quotas = [("translate", 12), ("simplify_circuit", 12), ("count", 14),
              ("which_triple", 6), ("expression", 6)]
    rng = random.Random(20261217)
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
    out = Path(__file__).resolve().parent.parent / "data" / "digital-electronics.json"
    out.write_text(json.dumps(questions, indent=2) + "\n")
    from collections import Counter
    print("questions:", len(questions))
    print(Counter(q["skill"] for q in questions))
    for q in questions:
        print(q["id"], q["skill"], "| answer:", q["answer"],
              "| choices:", q["choices"])


if __name__ == "__main__":
    main()
