#!/usr/bin/env python3
"""Generate ACSL Junior Contest 1 'What Does This Program Do? — Branching'.

Programs are generated from a seed, executed by an interpreter here, and
the worked solution is the interpreter's trace table (sample-paper style).
Distractors come from re-running the program with one IF decision flipped
— exactly the mistake a student makes when they misread a condition.
"""
import json
import random
from fractions import Fraction
from pathlib import Path

VARS_POOL = ["A", "B", "C", "D", "E"]


# --------------------------------------------------------------- expressions
def ev(expr, env):
    kind = expr[0]
    if kind == "num":
        return Fraction(expr[1])
    if kind == "var":
        return Fraction(env[expr[1]])
    _, op, left, right = expr
    a, b = ev(left, env), ev(right, env)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "/":
        if b == 0:
            raise ZeroDivisionError
        return a / b
    raise ValueError(op)


def ev_cond(cond, env):
    kind = cond[0]
    if kind == "and":
        return ev_cond(cond[1], env) and ev_cond(cond[2], env)
    if kind == "or":
        return ev_cond(cond[1], env) or ev_cond(cond[2], env)
    _, op, left, right = cond
    a, b = ev(left, env), ev(right, env)
    return {">": a > b, "<": a < b, ">=": a >= b, "<=": a <= b,
            "=": a == b, "<>": a != b}[op]


def render_expr(expr, top=True):
    kind = expr[0]
    if kind == "num":
        return str(expr[1])
    if kind == "var":
        return expr[1]
    _, op, left, right = expr
    sym = {"*": "*", "/": "/", "+": "+", "-": "-"}[op]
    text = f"{render_expr(left, False)} {sym} {render_expr(right, False)}"
    return text if top else f"({text})"


def render_cond(cond):
    kind = cond[0]
    if kind in ("and", "or"):
        return f"({render_cond(cond[1])}) {kind.upper()} ({render_cond(cond[2])})"
    _, op, left, right = cond
    sym = {">=": "≥", "<=": "≤", "<>": "≠", ">": "&gt;", "<": "&lt;"}.get(op, op)
    return f"{render_expr(left, False)} {sym} {render_expr(right, False)}"


def render_assignments(assigns):
    return ": ".join(f"{v} = {render_expr(e)}" for v, e in assigns)


# --------------------------------------------------------------- simulation
def simulate(program, flip_line=None):
    """Return (outcome, trace). Outcome is ('tuple', values) or ('value', n).
    Trace rows: (description, env snapshot after the line)."""
    env = dict(program["init"])
    trace = [("start", dict(env))]
    for i, line in enumerate(program["lines"]):
        if line["type"] == "assign":
            for var, expr in line["assigns"]:
                value = ev(expr, env)
                if value.denominator != 1:
                    raise ValueError("non-integer assignment")
                env[var] = int(value)
            trace.append((render_assignments(line["assigns"]), dict(env)))
        elif line["type"] in ("if", "if_print_end"):
            taken = ev_cond(line["cond"], env)
            if flip_line == i:
                taken = not taken
            if line["type"] == "if_print_end" and taken:
                trace.append((f"IF {render_cond(line['cond'])} → true: PRINT and END",
                              dict(env)))
                return ("tuple", tuple(env[v] for v in program["vars"])), trace
            assigns = line["then"] if taken else line["else"]
            for var, expr in assigns:
                value = ev(expr, env)
                if value.denominator != 1:
                    raise ValueError("non-integer assignment")
                env[var] = int(value)
            trace.append((f"IF {render_cond(line['cond'])} → "
                          f"{'true' if taken else 'false'}: "
                          f"{render_assignments(assigns)}", dict(env)))
        else:
            raise ValueError(line["type"])
        if any(abs(v) > 200 for v in env.values()):
            raise ValueError("values too large")
    if program.get("print_expr") is not None:
        value = ev(program["print_expr"], env)
        if value.denominator != 1:
            raise ValueError("non-integer print value")
        return ("value", int(value)), trace
    return ("tuple", tuple(env[v] for v in program["vars"])), trace


def render_program(program):
    lines = [": ".join(f"{v} = {program['init'][v]}" for v in program["vars"])]
    for line in program["lines"]:
        if line["type"] == "assign":
            lines.append(render_assignments(line["assigns"]))
        elif line["type"] == "if_print_end":
            lines.append(f"IF {render_cond(line['cond'])} THEN PRINT "
                         f"{','.join(program['vars'])}: END ELSE "
                         f"{render_assignments(line['else'])}")
        else:
            lines.append(f"IF {render_cond(line['cond'])} THEN "
                         f"{render_assignments(line['then'])} ELSE "
                         f"{render_assignments(line['else'])}")
    if program.get("print_expr") is not None:
        lines.append(f"PRINT {render_expr(program['print_expr'])}")
    lines.append("END")
    return '<pre class="program">' + "\n".join(lines) + "</pre>"


# --------------------------------------------------------------- generation
def rand_simple_expr(rng, vars_):
    r = rng.random()
    v = rng.choice(vars_)
    if r < 0.35:
        return ("var", v)
    if r < 0.55:
        return ("bin", rng.choice(["+", "-"]), ("var", v), ("num", rng.randint(1, 9)))
    if r < 0.70:
        return ("bin", "*", ("num", rng.randint(2, 4)), ("var", v))
    if r < 0.85:
        other = rng.choice([x for x in vars_ if x != v] or vars_)
        return ("bin", rng.choice(["+", "-"]), ("var", v), ("var", other))
    return ("num", rng.randint(2, 30))


def rand_cond(rng, vars_):
    def expr_vars(e):
        if e[0] == "var":
            return {e[1]}
        if e[0] == "bin":
            return expr_vars(e[2]) | expr_vars(e[3])
        return set()
    def simple():
        for _ in range(20):
            left = rand_simple_expr(rng, vars_)
            right = rand_simple_expr(rng, vars_)
            lv, rv = expr_vars(left), expr_vars(right)
            if lv and lv == rv and len(lv) == 1:
                continue
            return ("cmp", rng.choice([">", "<", ">=", "<=", "=", ">", "<"]),
                    left, right)
        return ("cmp", ">", ("var", vars_[0]), ("num", 5))
    if rng.random() < 0.22:
        return (rng.choice(["and", "or"]), simple(), simple())
    return simple()


def rand_assign(rng, vars_, target=None):
    target = target or rng.choice(vars_)
    r = rng.random()
    v = rng.choice(vars_)
    if r < 0.30:
        expr = ("bin", rng.choice(["+", "-"]), ("var", target),
                ("num", rng.randint(1, 9)))
    elif r < 0.55:
        other = rng.choice([x for x in vars_ if x != v] or vars_)
        expr = ("bin", rng.choice(["+", "-"]), ("var", v), ("var", other))
    elif r < 0.75:
        expr = ("bin", "*", ("num", rng.randint(2, 3)), ("var", v))
    elif r < 0.90:
        expr = ("bin", rng.choice(["+", "-"]), ("var", v),
                ("num", rng.randint(1, 12)))
    else:
        expr = ("var", rng.choice([x for x in vars_ if x != target] or vars_))
    return (target, expr)


def rand_program(rng, kind):
    n_vars = rng.choice([4, 4, 4, 5, 3])
    vars_ = VARS_POOL[:n_vars]
    init = {v: rng.randint(1, 12) for v in vars_}
    if kind == "print_expr" and rng.random() < 0.5:
        init[vars_[0]] = rng.choice([24, 36, 48, 60, 100, 120])
    lines = []
    n_lines = rng.randint(4, 6)
    for i in range(n_lines):
        if kind == "early_end" and i == n_lines - 2:
            lines.append({"type": "if_print_end", "cond": rand_cond(rng, vars_),
                          "else": [rand_assign(rng, vars_)]})
        elif rng.random() < 0.18:
            targets = rng.sample(vars_, min(3, n_vars))
            lines.append({"type": "assign",
                          "assigns": [rand_assign(rng, vars_, t) for t in targets]})
        else:
            lines.append({"type": "if", "cond": rand_cond(rng, vars_),
                          "then": [rand_assign(rng, vars_)],
                          "else": [rand_assign(rng, vars_)]})
    program = {"vars": vars_, "init": init, "lines": lines,
               "print_expr": None}
    if kind == "print_expr":
        a, b, c, d = (vars_ + vars_)[:4]
        program["print_expr"] = rng.choice([
            ("bin", "+", ("bin", "/", ("bin", "+", ("var", a), ("var", c)),
                          ("var", b)), ("var", d)),
            ("bin", "+", ("bin", "/", ("var", a), ("var", d)),
             ("bin", "*", ("var", b), ("var", c))),
            ("bin", "-", ("bin", "*", ("var", a), ("var", b)),
             ("bin", "+", ("var", c), ("var", d))),
            ("bin", "+", ("bin", "*", ("num", 2), ("var", a)),
             ("bin", "-", ("var", b), ("var", c))),
        ])
    return program


def outcome_text(program, outcome):
    kind, value = outcome
    if kind == "value":
        return str(value)
    return ", ".join(f"{v} = {n}" for v, n in zip(program["vars"], value))


def outcome_distance(a, b):
    if a[0] != b[0]:
        return 999
    if a[0] == "value":
        return abs(a[1] - b[1])
    return sum(abs(x - y) for x, y in zip(a[1], b[1]))


def try_build(rng, kind):
    program = rand_program(rng, kind)
    try:
        outcome, trace = simulate(program)
    except (ValueError, ZeroDivisionError):
        return None
    # Branch variety: at least one true and one false IF (before any END).
    env = dict(program["init"])
    decisions = []
    try:
        for line in program["lines"]:
            if line["type"] in ("if", "if_print_end"):
                decisions.append(ev_cond(line["cond"], env))
            # advance env using the real simulation trace instead
            break
    except Exception:
        return None
    if_trace = [t for t, _ in trace if t.startswith("IF ")]
    trues = sum("→ true" in t for t in if_trace)
    falses = sum("→ false" in t for t in if_trace)
    if trues == 0 or falses == 0:
        return None
    if outcome[0] == "tuple" and outcome[1] == tuple(program["init"][v]
                                                      for v in program["vars"]):
        return None
    # Distractors: flip one IF at a time.
    distractors = []
    for i, line in enumerate(program["lines"]):
        if line["type"] not in ("if", "if_print_end"):
            continue
        try:
            flipped, _ = simulate(program, flip_line=i)
        except (ValueError, ZeroDivisionError):
            continue
        if flipped == outcome or flipped in distractors:
            continue
        if outcome_distance(outcome, flipped) > 120:
            continue
        distractors.append(flipped)
    distractors.sort(key=lambda o: outcome_distance(outcome, o))
    if len(distractors) < 3:
        return None
    choices = [outcome_text(program, outcome)] + \
              [outcome_text(program, d) for d in distractors[:3]]
    if len(set(choices)) != 4:
        return None
    # Explanation trace table.
    header = "".join(f"<th>{v}</th>" for v in program["vars"])
    rows = ""
    for desc, env in trace:
        cells = "".join(f"<td>{env[v]}</td>" for v in program["vars"])
        rows += f"<tr><td>{desc}</td>{cells}</tr>"
    explanation = (f'<table class="trace"><tr><th>line</th>{header}</tr>{rows}</table>')
    if outcome[0] == "value":
        final_env = trace[-1][1]
        explanation += (f"<br>PRINT {render_expr(program['print_expr'])} = "
                        f"{outcome[1]} with "
                        + ", ".join(f"{v} = {final_env[v]}" for v in program["vars"])
                        + ".")
    if kind == "print_expr":
        ask = "What is printed when this program is run?"
        skill = "Branching — printed value"
    elif kind == "early_end":
        ask = "What values are printed when this program is run?"
        skill = "Branching — early END"
    else:
        ask = ("What are the final values of the variables after this "
               "program is run?")
        skill = "Branching — trace variables"
    compound = sum(1 for line in program["lines"]
                   if line["type"] in ("if", "if_print_end")
                   and line["cond"][0] in ("and", "or"))
    if compound >= 2:
        skill = "Branching — AND / OR conditions"
    return {
        "skill": skill,
        "prompt": f"{ask}<br>{render_program(program)}",
        "choices": choices,
        "answer": choices[0],
        "explanation": explanation,
    }


def main():
    quotas = {"final": 28, "print_expr": 14, "early_end": 8}
    questions, seen_prompts = [], set()
    rng = random.Random(20261216)
    for kind, quota in quotas.items():
        made, attempts = 0, 0
        while made < quota:
            attempts += 1
            assert attempts < 200000, (kind, made)
            q = try_build(rng, kind)
            if q is None or q["prompt"] in seen_prompts:
                continue
            seen_prompts.add(q["prompt"])
            q["id"] = len(questions) + 1
            # id first for readability
            questions.append({"id": q.pop("id"), **q})
            made += 1
    assert len(questions) == 50
    out = Path(__file__).resolve().parent.parent / "data" / "branching.json"
    out.write_text(json.dumps(questions, indent=2) + "\n")
    from collections import Counter
    print("questions:", len(questions))
    print(Counter(q["skill"] for q in questions))
    for q in questions:
        print(q["id"], q["skill"], "| answer:", q["answer"],
              "| choices:", q["choices"])


if __name__ == "__main__":
    main()
