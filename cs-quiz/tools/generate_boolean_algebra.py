#!/usr/bin/env python3
"""Generate ACSL Junior Contest 3 Boolean Algebra questions.

Notation follows the sample papers: juxtaposition is AND, + is OR, and an
overbar is NOT. Simplify questions are built by applying equivalence-
preserving expansions to a simple target expression, so the worked
solution is the reverse chain of those steps. All answers are computed
from truth tables; distractors are near-miss expressions that are
checked NOT to be equivalent to the key.
"""
import itertools
import json
import random
from pathlib import Path

# AST: ('var', name) ('not', x) ('and', x, y) ('or', x, y) ('const', 0/1)
V = lambda n: ("var", n)
NOT = lambda x: ("not", x)
AND = lambda x, y: ("and", x, y)
OR = lambda x, y: ("or", x, y)


def evaluate(expr, env):
    kind = expr[0]
    if kind == "var":
        return env[expr[1]]
    if kind == "const":
        return expr[1]
    if kind == "not":
        return 1 - evaluate(expr[1], env)
    if kind == "and":
        return evaluate(expr[1], env) & evaluate(expr[2], env)
    if kind == "or":
        return evaluate(expr[1], env) | evaluate(expr[2], env)
    raise ValueError(kind)


def variables(expr):
    if expr[0] == "var":
        return {expr[1]}
    if expr[0] == "const":
        return set()
    out = set()
    for child in expr[1:]:
        out |= variables(child)
    return out


def truth_table(expr, vars_):
    return [evaluate(expr, dict(zip(vars_, bits)))
            for bits in itertools.product([0, 1], repeat=len(vars_))]


def equivalent(a, b, vars_=("A", "B", "C")):
    return truth_table(a, list(vars_)) == truth_table(b, list(vars_))


def render(expr, parent=None):
    kind = expr[0]
    if kind == "var":
        return expr[1]
    if kind == "const":
        return str(expr[1])
    if kind == "not":
        inner = render(expr[1], "not")
        if expr[1][0] in ("and", "or"):
            inner = f"({inner})"
        return f'<span style="text-decoration:overline">{inner}</span>'
    if kind == "and":
        parts = []
        for child in expr[1:]:
            text = render(child, "and")
            if child[0] == "or":
                text = f"({text})"
            parts.append(text)
        return "".join(parts)
    if kind == "or":
        return " + ".join(render(child, "or") for child in expr[1:])
    raise ValueError(kind)


def size(expr):
    if expr[0] in ("var", "const"):
        return 1
    return 1 + sum(size(c) for c in expr[1:])


# ---------------------------------------------------------- random expressions
def random_expr(rng, vars_, depth=2):
    if depth == 0 or rng.random() < 0.3:
        base = V(rng.choice(vars_))
        return NOT(base) if rng.random() < 0.35 else base
    op = rng.choice([AND, OR])
    expr = op(random_expr(rng, vars_, depth - 1),
              random_expr(rng, vars_, depth - 1))
    if rng.random() < 0.25:
        expr = NOT(expr)
    return expr


def subterms(expr, path=()):
    yield path, expr
    if expr[0] in ("and", "or"):
        yield from subterms(expr[1], path + (1,))
        yield from subterms(expr[2], path + (2,))
    elif expr[0] == "not":
        yield from subterms(expr[1], path + (1,))


def replace_at(expr, path, new):
    if not path:
        return new
    parts = list(expr)
    parts[path[0]] = replace_at(parts[path[0]], path[1:], new)
    return tuple(parts)


def expand_once(rng, expr, vars_):
    """One equivalence-preserving expansion at a random subterm."""
    paths = [p for p, _ in subterms(expr)]
    for _ in range(30):
        path = rng.choice(paths)
        node = expr
        for step in path:
            node = node[step]
        y = V(rng.choice(vars_))
        if rng.random() < 0.4:
            y = NOT(y)
        kind = rng.choice(["absorb_or", "absorb_and", "demorgan",
                           "double_not", "distribute", "factor"])
        if kind == "absorb_or":
            new = OR(node, AND(node, y))          # X = X + XY
        elif kind == "absorb_and":
            new = AND(node, OR(node, y))          # X = X(X + Y)
        elif kind == "demorgan":
            if node[0] == "or":
                new = NOT(AND(NOT(node[1]), NOT(node[2])))
            elif node[0] == "and":
                new = NOT(OR(NOT(node[1]), NOT(node[2])))
            elif node[0] == "not" and node[1][0] == "and":
                new = OR(NOT(node[1][1]), NOT(node[1][2]))
            elif node[0] == "not" and node[1][0] == "or":
                new = AND(NOT(node[1][1]), NOT(node[1][2]))
            else:
                continue
        elif kind == "double_not":
            new = NOT(NOT(node))
        elif kind == "distribute":
            if node[0] == "and" and node[2][0] == "or":
                new = OR(AND(node[1], node[2][1]), AND(node[1], node[2][2]))
            elif node[0] == "and" and node[1][0] == "or":
                new = OR(AND(node[2], node[1][1]), AND(node[2], node[1][2]))
            elif node[0] == "or" and node[2][0] == "and":
                new = AND(OR(node[1], node[2][1]), OR(node[1], node[2][2]))
            else:
                continue
        else:  # factor
            if node[0] == "or" and node[1][0] == "and" and node[2][0] == "and":
                a, b = node[1], node[2]
                common = [t for t in (a[1], a[2]) if t in (b[1], b[2])]
                if not common:
                    continue
                c = common[0]
                rest_a = a[2] if a[1] == c else a[1]
                rest_b = b[2] if b[1] == c else b[1]
                new = AND(c, OR(rest_a, rest_b))
            else:
                continue
        candidate = replace_at(expr, path, new)
        if size(candidate) <= 15 and equivalent(candidate, expr):
            return candidate
    return None


TARGETS = [
    OR(V("A"), V("B")), AND(V("A"), V("B")), OR(NOT(V("A")), V("B")),
    AND(NOT(V("A")), NOT(V("B"))), OR(V("A"), NOT(V("B"))),
    AND(V("A"), NOT(V("B"))), V("A"), NOT(V("A")), V("B"),
    OR(V("B"), V("C")), AND(V("B"), V("C")), OR(NOT(V("B")), V("C")),
    OR(AND(V("A"), V("B")), V("C")), AND(OR(V("A"), V("B")), V("C")),
    OR(V("A"), AND(V("B"), V("C"))), AND(V("A"), OR(V("B"), V("C"))),
    OR(NOT(V("A")), AND(V("B"), V("C"))),
    AND(NOT(V("A")), OR(V("B"), V("C"))),
]


def near_miss_exprs(rng, target, vars_):
    """Plausible wrong simplifications: flip a negation, swap AND/OR,
    drop a term, complement a variable. Filtered to non-equivalent."""
    candidates = []

    def mutate(expr):
        paths = [p for p, n in subterms(expr) if n[0] in ("var", "and", "or", "not")]
        rng.shuffle(paths)
        for path in paths:
            node = expr
            for step in path:
                node = node[step]
            if node[0] == "var":
                yield replace_at(expr, path, NOT(node))
            elif node[0] == "not":
                yield replace_at(expr, path, node[1])
            elif node[0] in ("and", "or"):
                flipped = ("or" if node[0] == "and" else "and", node[1], node[2])
                yield replace_at(expr, path, flipped)
                yield replace_at(expr, path, node[1])
                yield replace_at(expr, path, node[2])

    for cand in mutate(target):
        if not equivalent(cand, target) and render(cand) != render(target):
            candidates.append(cand)
    # complements of the whole thing / De Morgan errors
    candidates.append(NOT(target))
    rng.shuffle(candidates)
    out, seen = [], {render(target)}
    for cand in candidates:
        if render(cand) not in seen and not equivalent(cand, target):
            seen.add(render(cand))
            out.append(cand)
        if len(out) == 3:
            break
    return out


def ugly(expr):
    """Forms the papers would not print: double negation, X+X, XX."""
    for _, node in subterms(expr):
        if node[0] == "not" and node[1][0] == "not":
            return True
        if node[0] in ("and", "or"):
            def flat(n):
                if n[0] == node[0]:
                    return flat(n[1]) + flat(n[2])
                return [render(n)]
            factors = flat(node)
            if len(factors) != len(set(factors)):
                return True
    return size(expr) > 13


def truth_table_html(expr, vars_):
    header = "".join(f"<th>{v}</th>" for v in vars_) + "<th>value</th>"
    rows = ""
    for bits in itertools.product([0, 1], repeat=len(vars_)):
        value = evaluate(expr, dict(zip(vars_, bits)))
        cells = "".join(f"<td>{b}</td>" for b in bits)
        rows += f"<tr>{cells}<td>{value}</td></tr>"
    return f'<table class="trace"><tr>{header}</tr>{rows}</table>'


# ---------------------------------------------------------- question builders
def q_simplify(rng):
    target = rng.choice(TARGETS)
    vars_ = sorted(variables(target)) or ["A"]
    chain = [target]
    expr = target
    for _ in range(rng.randint(2, 4)):
        nxt = expand_once(rng, expr, ["A", "B", "C"])
        if nxt is None or render(nxt) == render(expr):
            break
        chain.append(nxt)
        expr = nxt
    if len(chain) < 3 or ugly(expr) or size(expr) < size(target) + 3:
        return None
    distractors = near_miss_exprs(rng, target, vars_)
    if len(distractors) < 3:
        return None
    choices = [render(target)] + [render(d) for d in distractors]
    steps = "<br>".join(
        f"{render(chain[i])} = {render(chain[i - 1])}"
        for i in range(len(chain) - 1, 0, -1))
    return {
        "skill": "Boolean Algebra — simplify",
        "prompt": f"Simplify the following Boolean expression:<br>{render(expr)}",
        "choices": choices,
        "answer": choices[0],
        "explanation": steps + f"<br>So the expression simplifies to {render(target)}.",
    }


def q_count(rng):
    vars_ = ["A", "B"] if rng.random() < 0.6 else ["A", "B", "C"]
    expr = random_expr(rng, vars_, depth=rng.choice([2, 2, 3]))
    if variables(expr) != set(vars_) or ugly(expr):
        return None
    table = truth_table(expr, vars_)
    count = sum(table)
    total = len(table)
    if count in (0, total):
        return None
    word = "ordered pairs" if len(vars_) == 2 else "ordered triples"
    offsets = [1, -1, 2, -2, 3, -3]
    rng.shuffle(offsets)
    choices = [str(count)]
    for o in offsets:
        cand = count + o
        if 0 <= cand <= total and str(cand) not in choices:
            choices.append(str(cand))
        if len(choices) == 4:
            break
    if len(choices) < 4:
        return None
    true_rows = [bits for bits in itertools.product([0, 1], repeat=len(vars_))
                 if evaluate(expr, dict(zip(vars_, bits)))]
    listing = ", ".join(str(b).replace(" ", "") for b in true_rows)
    return {
        "skill": "Boolean Algebra — count TRUE assignments",
        "prompt": (f"How many {word} ({', '.join(vars_)}) make the following "
                   f"Boolean expression TRUE?<br>{render(expr)}"),
        "choices": choices,
        "answer": choices[0],
        "explanation": (truth_table_html(expr, vars_) +
                        f"<br>The expression is TRUE for {listing}: "
                        f"{count} of the {total} assignments."),
    }


def q_which_pair(rng):
    vars_ = ["A", "B"]
    expr = random_expr(rng, vars_, depth=rng.choice([2, 3]))
    if variables(expr) != set(vars_) or ugly(expr):
        return None
    table = truth_table(expr, vars_)
    want_true = rng.random() < 0.7
    hits = [bits for bits in itertools.product([0, 1], repeat=2)
            if bool(evaluate(expr, dict(zip(vars_, bits)))) == want_true]
    if len(hits) != 1:
        return None
    answer = hits[0]
    others = [b for b in itertools.product([0, 1], repeat=2) if b != answer]
    rng.shuffle(others)
    fmt = lambda b: f"({b[0]}, {b[1]})"
    choices = [fmt(answer)] + [fmt(b) for b in others[:3]]
    word = "TRUE" if want_true else "FALSE"
    return {
        "skill": "Boolean Algebra — which assignment",
        "prompt": (f"Which ordered pair (A, B) makes the following Boolean "
                   f"expression {word}?<br>{render(expr)}"),
        "choices": choices,
        "answer": choices[0],
        "explanation": (truth_table_html(expr, vars_) +
                        f"<br>Only {fmt(answer)} makes it {word}."),
    }


def q_which_true(rng):
    vars_ = ["A", "B", "C"]
    env = {v: rng.randint(0, 1) for v in vars_}
    exprs, seen = [], set()
    attempts = 0
    while len(exprs) < 4 and attempts < 200:
        attempts += 1
        expr = random_expr(rng, vars_, depth=2)
        if render(expr) in seen or variables(expr) != set(vars_) or ugly(expr):
            continue
        seen.add(render(expr))
        exprs.append(expr)
    if len(exprs) < 4:
        return None
    values = [evaluate(e, env) for e in exprs]
    if sum(values) != 1:
        return None
    answer_idx = values.index(1)
    choices = [render(exprs[answer_idx])] + \
              [render(e) for i, e in enumerate(exprs) if i != answer_idx]
    given = ", ".join(f"{v} = {env[v]}" for v in vars_)
    lines = "<br>".join(
        f"{render(e)} = {evaluate(e, env)}" for e in
        [exprs[answer_idx]] + [e for i, e in enumerate(exprs) if i != answer_idx])
    return {
        "skill": "Boolean Algebra — evaluate",
        "prompt": (f"If {given}, which of the following Boolean expressions "
                   f"is TRUE?"),
        "choices": choices,
        "answer": choices[0],
        "explanation": f"Substitute {given}:<br>{lines}<br>Only one of them is TRUE.",
    }


def q_equivalent(rng):
    target = rng.choice(TARGETS)
    expr = target
    for _ in range(rng.randint(1, 3)):
        nxt = expand_once(rng, expr, ["A", "B", "C"])
        if nxt is None:
            break
        expr = nxt
    if render(expr) == render(target) or ugly(expr):
        return None
    # The equivalent choice is a different expansion of the same target.
    equiv = target
    for _ in range(rng.randint(1, 2)):
        nxt = expand_once(rng, equiv, ["A", "B", "C"])
        if nxt is None:
            break
        equiv = nxt
    if render(equiv) in (render(expr), render(target)) or ugly(equiv):
        equiv = target
    distractors = near_miss_exprs(rng, target, ["A", "B", "C"])
    if len(distractors) < 3:
        return None
    choices = [render(equiv)] + [render(d) for d in distractors]
    if len(set(choices)) != 4:
        return None
    vars_ = sorted(variables(expr) | variables(equiv))
    return {
        "skill": "Boolean Algebra — equivalent expressions",
        "prompt": (f"Which of the following Boolean expressions is equivalent "
                   f"to {render(expr)}?"),
        "choices": choices,
        "answer": choices[0],
        "explanation": (f"Both expressions simplify to {render(target)}; "
                        f"checking all {2 ** len(vars_)} assignments of "
                        f"{', '.join(vars_)} gives identical values, while "
                        f"each other choice differs on at least one assignment."),
    }


def main():
    quotas = [(q_simplify, 18), (q_count, 14), (q_which_pair, 8),
              (q_which_true, 6), (q_equivalent, 4)]
    rng = random.Random(20261216)
    questions, seen = [], set()
    for builder, quota in quotas:
        made, attempts = 0, 0
        while made < quota:
            attempts += 1
            assert attempts < 100000, builder.__name__
            q = builder(rng)
            if q is None:
                continue
            key = q["prompt"]
            if key in seen:
                continue
            seen.add(key)
            questions.append({"id": len(questions) + 1, **q})
            made += 1
    assert len(questions) == 50
    out = Path(__file__).resolve().parent.parent / "data" / "boolean-algebra.json"
    out.write_text(json.dumps(questions, indent=2) + "\n")
    from collections import Counter
    print("questions:", len(questions))
    print(Counter(q["skill"] for q in questions))
    import re
    for q in questions:
        prompt = re.sub(r"<[^>]+>", "", q["prompt"])
        answer = re.sub(r"<[^>]+>", "~", q["answer"])
        print(q["id"], q["skill"], "|", prompt[:110], "| answer:", answer)


if __name__ == "__main__":
    main()
