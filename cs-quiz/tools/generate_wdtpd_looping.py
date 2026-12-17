#!/usr/bin/env python3
"""Generate ACSL Junior Contest 2 'What Does This Program Do? Looping'.

Programs are built as ASTs in the pseudocode style of recent papers
(for/while/if/output), executed by an interpreter here, and explained
with an iteration trace table (or a counting argument for long loops).
Distractors come from re-running the program with one numeric literal
mutated — the classic off-by-one loop mistake — plus near offsets.
"""
import html
import json
import random
from fractions import Fraction
from pathlib import Path


# --------------------------------------------------------------- AST helpers
def num(n):
    return ("num", n)


def var(v):
    return ("var", v)


def binop(op, a, b):
    return ("bin", op, a, b)


def cmp(op, a, b):
    return ("cmp", op, a, b)


def assign(v, expr):
    return ("assign", v, expr)


# --------------------------------------------------------------- execution
def ev(expr, env):
    kind = expr[0]
    if kind == "num":
        return Fraction(str(expr[1]))
    if kind == "var":
        return env[expr[1]]
    _, op, a, b = expr
    x, y = ev(a, env), ev(b, env)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    if op == "*":
        return x * y
    if op == "/":
        return x / y
    if op == "%":
        return x % y
    if op == "^":
        return x ** int(y)
    raise ValueError(op)


def ev_cond(cond, env):
    if cond[0] == "and":
        return ev_cond(cond[1], env) and ev_cond(cond[2], env)
    if cond[0] == "or":
        return ev_cond(cond[1], env) or ev_cond(cond[2], env)
    _, op, a, b = cond
    x, y = ev(a, env), ev(b, env)
    return {"<": x < y, "<=": x <= y, ">": x > y, ">=": x >= y,
            "==": x == y, "!=": x != y}[op]


def execute(program):
    """Return (env, output, trace). Trace: env snapshot after each
    loop iteration."""
    env, output, trace = {}, None, []
    steps = [0]
    depth = [0]

    def run(stmts):
        nonlocal output
        for stmt in stmts:
            steps[0] += 1
            if steps[0] > 5000:
                raise ValueError("too many steps")
            kind = stmt[0]
            if kind == "assign":
                env[stmt[1]] = ev(stmt[2], env)
            elif kind == "output":
                output = ev(stmt[1], env)
            elif kind == "if":
                if ev_cond(stmt[1], env):
                    run([stmt[2]])
            elif kind == "for":
                _, v, start, stop, step, body = stmt
                env[v] = Fraction(start)
                depth[0] += 1
                while (env[v] <= stop) if step > 0 else (env[v] >= stop):
                    run(body)
                    trace.append((depth[0], dict(env)))
                    env[v] += step
                    steps[0] += 1
                    if steps[0] > 5000:
                        raise ValueError("too many steps")
                depth[0] -= 1
            elif kind == "while":
                depth[0] += 1
                while ev_cond(stmt[1], env):
                    run(stmt[2])
                    trace.append((depth[0], dict(env)))
                    steps[0] += 1
                    if steps[0] > 5000:
                        raise ValueError("too many steps")
                depth[0] -= 1
            else:
                raise ValueError(kind)

    run(program)
    return env, output, trace


# --------------------------------------------------------------- rendering
def render_expr(expr, top=True):
    kind = expr[0]
    if kind == "num":
        n = expr[1]
        return str(int(n)) if float(n).is_integer() else str(n)
    if kind == "var":
        return expr[1]
    _, op, a, b = expr
    text = f"{render_expr(a, False)} {op} {render_expr(b, False)}"
    return text if top else f"({text})"


def render_cond(cond):
    if cond[0] in ("and", "or"):
        sym = "&&" if cond[0] == "and" else "||"
        return f"{render_cond(cond[1])} {sym} {render_cond(cond[2])}"
    _, op, a, b = cond
    return f"{render_expr(a, False)} {op} {render_expr(b, False)}"


def render_program(program, indent=0):
    lines = []
    pad = "     " * indent
    for stmt in program:
        kind = stmt[0]
        if kind == "assign":
            lines.append(f"{pad}{stmt[1]} = {render_expr(stmt[2])}")
        elif kind == "output":
            lines.append(f"{pad}output {render_expr(stmt[1])}")
        elif kind == "if":
            inner = render_program([stmt[2]], 0)[0]
            lines.append(f"{pad}if {render_cond(stmt[1])} then {inner}")
        elif kind == "for":
            _, v, start, stop, step, body = stmt
            step_text = f" step {step}" if step != 1 else ""
            lines.append(f"{pad}for {v} = {start} to {stop}{step_text}")
            lines += render_program(body, indent + 1)
            lines.append(f"{pad}next {v}")
        elif kind == "while":
            lines.append(f"{pad}while {render_cond(stmt[1])}")
            lines += render_program(stmt[2], indent + 1)
            lines.append(f"{pad}end while")
    return lines


def program_html(program):
    text = "\n".join(render_program(program))
    return '<pre class="program">' + html.escape(text) + "</pre>"


def fmt(value):
    value = Fraction(value)
    return str(int(value)) if value.denominator == 1 else str(float(value))


def trace_table(trace, variables, max_rows=14):
    if len(trace) > max_rows:
        return None
    header = "".join(f"<th>{v}</th>" for v in variables)
    rows = ""
    for i, env in enumerate(trace, 1):
        cells = "".join(f"<td>{fmt(env[v]) if v in env else ''}</td>"
                        for v in variables)
        rows += f"<tr><td>{i}</td>{cells}</tr>"
    return (f'<table class="trace"><tr><th>iteration</th>{header}</tr>'
            f"{rows}</table>")


def variables_in(program):
    seen = []

    def walk(stmts):
        for stmt in stmts:
            if stmt[0] == "assign" and stmt[1] not in seen:
                seen.append(stmt[1])
            elif stmt[0] == "for":
                if stmt[1] not in seen:
                    seen.append(stmt[1])
                walk(stmt[5])
            elif stmt[0] == "while":
                walk(stmt[2])
            elif stmt[0] == "if":
                walk([stmt[2]])

    walk(program)
    return seen


# --------------------------------------------------------------- distractors
def literal_mutations(program):
    """Copies of the program with one numeric literal nudged by 1
    (for bounds/steps, by one step where that reads as off-by-one)."""
    import copy
    results = []

    def spots(node, path=()):
        found = []
        if isinstance(node, tuple):
            if node and node[0] == "num":
                found.append(path)
            for i, child in enumerate(node):
                found += spots(child, path + (i,))
        elif isinstance(node, list):
            for i, child in enumerate(node):
                found += spots(child, path + (i,))
        return found

    def get(node, path):
        for i in path:
            node = node[i]
        return node

    def set_at(node, path, value):
        if not path:
            return value
        items = list(node)
        items[path[0]] = set_at(items[path[0]], path[1:], value)
        return tuple(items) if isinstance(node, tuple) else items

    for path in spots(program):
        original = get(program, path)[1]
        for delta in (1, -1, 2, -2):
            mutated = set_at(program, path, ("num", original + delta))
            results.append(mutated)
    # also nudge for-loop bounds/steps (plain ints in the AST)
    def for_spots(stmts, path=()):
        found = []
        for i, stmt in enumerate(stmts):
            if stmt[0] == "for":
                for j in (2, 3, 4):
                    found.append(path + (i, j))
                found += for_spots(stmt[5], path + (i, 5))
            elif stmt[0] == "while":
                found += for_spots(stmt[2], path + (i, 2))
            elif stmt[0] == "if":
                found += for_spots([stmt[2]], path + (i, 2))
        return found

    for path in for_spots(program):
        original = get(program, path)
        step = get(program, path[:-1] + (4,)) if path[-1] != 4 else 1
        for delta in (step, -step, 1, -1):
            if delta == 0:
                continue
            results.append(set_at(program, path, original + delta))
    return results


def make_choices(program, answer_value, ask_var=None):
    candidates = []
    for mutated in literal_mutations(program):
        try:
            env, output, _ = execute(mutated)
        except Exception:
            continue
        value = env[ask_var] if ask_var else output
        if value is None or Fraction(value).denominator != 1:
            continue
        value = int(value)
        if value != answer_value and abs(value - answer_value) <= \
                max(30, abs(answer_value)):
            candidates.append(value)
    candidates.sort(key=lambda v: (abs(v - answer_value) == 1,
                                   abs(v - answer_value)))
    candidates += [answer_value + d for d in (1, -1, 2, -2, 10, -10)]
    choices = [str(answer_value)]
    for c in candidates:
        if str(c) not in choices:
            choices.append(str(c))
        if len(choices) == 4:
            break
    assert len(choices) == 4
    return choices


# --------------------------------------------------------------- templates
def tpl_for_sum(rng):
    form = rng.choice(["plain", "square", "half", "double", "cube-ish"])
    if form == "half":
        start, stop, step = 2, rng.choice([10, 12, 14, 16]), 2
        body_expr = binop("/", var("i"), num(2))
        desc = "i / 2"
    elif form == "square":
        start, stop, step = 1, rng.choice([5, 6, 7, 8]), 1
        body_expr = binop("^", var("i"), num(2))
        desc = "i ^ 2"
    elif form == "double":
        start, stop, step = rng.choice([1, 2, 3]), rng.choice([8, 9, 10]), \
            rng.choice([1, 2])
        body_expr = binop("*", num(2), var("i"))
        desc = "2 * i"
    elif form == "cube-ish":
        start, stop, step = rng.choice([2, 3]), rng.choice([7, 8, 9]), 1
        body_expr = binop("*", var("i"), binop("-", var("i"), num(1)))
        desc = "i * (i - 1)"
    else:
        start = rng.choice([1, 2, 3, 5])
        step = rng.choice([1, 2, 3])
        stop = start + step * rng.choice([5, 6, 7, 8])
        body_expr = var("i")
        desc = "i"
    program = [assign("s", num(0)),
               ("for", "i", start, stop, step,
                [assign("s", binop("+", var("s"), body_expr))]),
               ("output", var("s"))]
    values = list(range(start, stop + 1, step)) if step > 0 else \
        list(range(start, stop - 1, step))
    return program, None, f"The loop adds {desc} for i = " + \
        ", ".join(str(v) for v in values) + "."


def tpl_two_loops(rng):
    # like the 2024 paper: two for loops accumulating into s
    a_stop = rng.choice([8, 10, 12])
    b_start = rng.choice([3, 4, 5])
    program = [assign("s", num(0)),
               ("for", "y", 2, a_stop, 2,
                [assign("s", binop("+", var("s"), binop("/", var("y"), num(2))))]),
               ("for", "z", b_start, 1, -1,
                [assign("s", binop("+", var("s"), binop("^", var("z"), num(2))))]),
               ("output", var("s"))]
    return program, None, ("Trace each loop: the first adds y / 2 for even y, "
                           "the second adds z ^ 2 counting down.")


def tpl_while_growth(rng):
    form = rng.choice(["double-count", "triple-count", "penny", "halve"])
    if form == "double-count":
        limit = rng.choice([100, 200, 500, 1000])
        factor = rng.choice([2, 2, 3])
        program = [assign("x", num(1)), assign("c", num(0)),
                   ("while", cmp("<", var("x"), num(limit)),
                    [assign("x", binop("*", var("x"), num(factor))),
                     assign("c", binop("+", var("c"), num(1)))]),
                   ("output", rng.choice([var("c"), var("x")]))]
        return program, None, f"x multiplies by {factor} each iteration until it reaches at least {limit}."
    if form == "triple-count":
        limit = rng.choice([80, 150, 300])
        program = [assign("x", num(2)), assign("c", num(0)),
                   ("while", cmp("<=", var("x"), num(limit)),
                    [assign("x", binop("+", binop("*", var("x"), num(2)), num(1))),
                     assign("c", binop("+", var("c"), num(1)))]),
                   ("output", var("c"))]
        return program, None, "Each iteration replaces x by 2 * x + 1 and counts it."
    if form == "penny":
        program = [assign("p", num(0.01)), assign("d", num(1)),
                   assign("t", num(0.01)),
                   ("while", cmp("<", var("t"), var("d")),
                    [assign("d", binop("+", var("d"), num(1))),
                     assign("p", binop("*", var("p"), num(2))),
                     assign("t", binop("+", var("t"), var("p")))]),
                   ("output", var("d"))]
        return program, None, ("p doubles each day and t is the running total; "
                               "the loop stops once t catches up with d.")
    start = rng.choice([96, 128, 200, 256, 360])
    program = [assign("x", num(start)), assign("c", num(0)),
               ("while", cmp(">", var("x"), num(1)),
                [assign("x", binop("/", var("x"), num(2))),
                 assign("c", binop("+", var("c"), num(1)))]),
               ("output", var("c"))]
    return program, None, "x is halved each iteration; c counts the halvings."


def tpl_euclid(rng):
    import math
    while True:
        m, n = rng.randint(24, 120), rng.randint(12, 90)
        if m != n and math.gcd(m, n) > 1:
            break
    if rng.random() < 0.5:
        program = [assign("m", num(m)), assign("n", num(n)),
                   ("while", cmp("!=", var("n"), num(0)),
                    [assign("r", binop("%", var("m"), var("n"))),
                     assign("m", var("n")),
                     assign("n", var("r"))]),
                   ("output", var("m"))]
        return program, None, ("This is Euclid's algorithm: it outputs the "
                               f"greatest common factor of {m} and {n}.")
    program = [assign("a", num(m)), assign("b", num(n)),
               ("while", cmp("!=", var("a"), var("b")),
                [("if", cmp(">", var("a"), var("b")),
                  assign("a", binop("-", var("a"), var("b")))),
                 ("if", cmp("<", var("a"), var("b")),
                  assign("b", binop("-", var("b"), var("a"))))]),
               ("output", var("a"))]
    return program, None, ("Repeatedly subtract the smaller from the larger; "
                           f"both end at the greatest common factor of {m} and {n}.")


def tpl_counting(rng):
    form = rng.choice(["single", "double-if", "two-loops"])
    if form == "single":
        n = rng.choice([30, 40, 50, 60])
        a = rng.choice([3, 4, 5, 6, 7])
        r = rng.randrange(a)
        program = [assign("c", num(0)),
                   ("for", "i", 1, n, 1,
                    [("if", cmp("==", binop("%", var("i"), num(a)), num(r)),
                      assign("c", binop("+", var("c"), num(1))))]),
                   ("output", var("c"))]
        hits = [i for i in range(1, n + 1) if i % a == r]
        return program, None, (f"c counts the values of i from 1 to {n} with "
                               f"i % {a} == {r}: " +
                               ", ".join(str(h) for h in hits) + ".")
    if form == "double-if":
        n = rng.choice([40, 50, 60])
        a, b = rng.choice([(6, 4), (4, 6), (3, 5), (5, 7)])
        program = [assign("c", num(0)),
                   ("for", "j", 2, n, 2,
                    [("if", ("and", cmp("==", binop("%", var("j"), num(a)), num(0)),
                             cmp("!=", binop("%", var("j"), num(b)), num(0))),
                      assign("c", binop("+", var("c"), num(1)))),
                     ("if", cmp("==", binop("%", var("j"), num(7)), num(0)),
                      assign("c", binop("+", var("c"), num(1))))]),
                   ("output", var("c"))]
        return program, None, ("c counts even j up to "
                               f"{n} satisfying each if condition; a value can "
                               "be counted twice if both ifs fire.")
    n = rng.choice([30, 40, 50])
    a, r = rng.choice([(4, 3), (5, 2), (3, 1), (6, 5)])
    program = [assign("c", num(0)),
               ("for", "i", 1, n, 1,
                [("if", cmp("==", binop("%", var("i"), num(a)), num(r)),
                  assign("c", binop("+", var("c"), num(1))))]),
               ("for", "j", 2, n, 2,
                [("if", cmp("==", binop("%", var("j"), num(7)), num(0)),
                  assign("c", binop("+", var("c"), num(1))))]),
               ("output", var("c"))]
    return program, None, ("The first loop counts i with "
                           f"i % {a} == {r}; the second adds the even "
                           "multiples of 7.")


def tpl_nested(rng):
    form = rng.choice(["count", "sum-j", "sum-ij", "triangle"])
    if form == "count":
        a, b = rng.choice([(3, 4), (4, 5), (5, 3), (4, 4)])
        program = [assign("c", num(0)),
                   ("for", "i", 1, a, 1,
                    [("for", "j", 1, b, 1,
                      [assign("c", binop("+", var("c"), num(1)))])]),
                   ("output", var("c"))]
        return program, None, (f"The inner loop runs {b} times for each of the "
                               f"{a} values of i, so c is incremented {a} * {b} times.")
    if form == "sum-j":
        a, b = rng.choice([(3, 4), (4, 3), (2, 5)])
        program = [assign("s", num(0)),
                   ("for", "i", 1, a, 1,
                    [("for", "j", 1, b, 1,
                      [assign("s", binop("+", var("s"), var("j")))])]),
                   ("output", var("s"))]
        return program, None, (f"Each pass of the outer loop adds 1 + 2 + ... + {b}, "
                               f"and there are {a} passes.")
    if form == "sum-ij":
        a, b = rng.choice([(3, 3), (2, 4), (4, 2)])
        program = [assign("s", num(0)),
                   ("for", "i", 1, a, 1,
                    [("for", "j", 1, b, 1,
                      [assign("s", binop("+", var("s"),
                                          binop("*", var("i"), var("j"))))])]),
                   ("output", var("s"))]
        return program, None, "s accumulates i * j over every pair (i, j)."
    n = rng.choice([4, 5, 6])
    program = [assign("c", num(0)),
               ("for", "i", 1, n, 1,
                [("for", "j", 1, 1, 1, [])]),  # placeholder replaced below
               ("output", var("c"))]
    # triangle: inner bound depends on i -> use while-style via for with
    # variable stop is not in our AST; emulate with if inside fixed loop
    program = [assign("c", num(0)),
               ("for", "i", 1, n, 1,
                [("for", "j", 1, n, 1,
                  [("if", cmp("<=", var("j"), var("i")),
                    assign("c", binop("+", var("c"), num(1))))])]),
               ("output", var("c"))]
    return program, None, (f"For each i, j = 1..{n} counts only when j &lt;= i, "
                           f"so the counts are 1 + 2 + ... + {n}.")


def tpl_digits(rng):
    form = rng.choice(["sum", "product", "count-even", "reverse"])
    n = rng.choice([4729, 83516, 60427, 9182, 35791, 24680, 13579])
    strip = assign("n", binop("/", binop("-", var("n"), var("d")), num(10)))
    if form == "sum":
        program = [assign("n", num(n)), assign("s", num(0)),
                   ("while", cmp(">", var("n"), num(0)),
                    [assign("d", binop("%", var("n"), num(10))),
                     assign("s", binop("+", var("s"), var("d"))),
                     strip]),
                   ("output", var("s"))]
        return program, None, (f"d peels off the last digit of {n} each iteration "
                               "and s adds the digits.")
    if form == "product":
        n = rng.choice([234, 315, 422, 531, 246, 1234])
        program = [assign("n", num(n)), assign("p", num(1)),
                   ("while", cmp(">", var("n"), num(0)),
                    [assign("d", binop("%", var("n"), num(10))),
                     assign("p", binop("*", var("p"), var("d"))),
                     strip]),
                   ("output", var("p"))]
        return program, None, f"p multiplies the digits of {n} one at a time."
    if form == "count-even":
        program = [assign("n", num(n)), assign("c", num(0)),
                   ("while", cmp(">", var("n"), num(0)),
                    [assign("d", binop("%", var("n"), num(10))),
                     ("if", cmp("==", binop("%", var("d"), num(2)), num(0)),
                      assign("c", binop("+", var("c"), num(1)))),
                     strip]),
                   ("output", var("c"))]
        return program, None, f"c counts the even digits of {n}."
    n = rng.choice([1234, 4071, 2583, 6902, 31415])
    program = [assign("n", num(n)), assign("r", num(0)),
               ("while", cmp(">", var("n"), num(0)),
                [assign("d", binop("%", var("n"), num(10))),
                 assign("r", binop("+", binop("*", var("r"), num(10)), var("d"))),
                 strip]),
               ("output", var("r"))]
    return program, None, f"r builds the digits of {n} in reverse order."


def tpl_sequence(rng):
    form = rng.choice(["fib", "fib", "linear", "alternating"])
    if form == "fib":
        a, b = rng.choice([(0, 1), (1, 1), (1, 2), (2, 3)])
        k = rng.choice([5, 6, 7, 8])
        program = [assign("a", num(a)), assign("b", num(b)),
                   ("for", "i", 1, k, 1,
                    [assign("t", binop("+", var("a"), var("b"))),
                     assign("a", var("b")),
                     assign("b", var("t"))]),
                   ("output", var("a"))]
        return program, None, ("Each iteration shifts the pair (a, b) to "
                               "(b, a + b), walking the Fibonacci-style sequence.")
    if form == "linear":
        start, mult, add = rng.choice([(1, 2, 1), (3, 2, -1), (2, 3, 1), (5, 2, 3)])
        k = rng.choice([4, 5, 6])
        program = [assign("x", num(start)),
                   ("for", "i", 1, k, 1,
                    [assign("x", binop("+", binop("*", var("x"), num(mult)),
                                        num(add)))]),
                   ("output", var("x"))]
        return program, None, f"Each iteration replaces x by {mult} * x + {add}."
    n = rng.choice([6, 7, 8, 9, 10])
    program = [assign("s", num(0)), assign("sign", num(1)),
               ("for", "i", 1, n, 1,
                [assign("s", binop("+", var("s"),
                                    binop("*", var("sign"), var("i")))),
                 assign("sign", binop("*", var("sign"), num(-1)))]),
               ("output", var("s"))]
    return program, None, (f"sign flips each iteration, so s = 1 - 2 + 3 - ... "
                           f"up to {n}.")


def tpl_product(rng):
    form = rng.choice(["factorial", "odd-product", "power-sum", "final-var"])
    if form == "factorial":
        n = rng.choice([5, 6, 7])
        program = [assign("p", num(1)),
                   ("for", "i", 2, n, 1,
                    [assign("p", binop("*", var("p"), var("i")))]),
                   ("output", var("p"))]
        return program, None, f"p = 2 * 3 * ... * {n}."
    if form == "odd-product":
        n = rng.choice([7, 9, 11])
        program = [assign("p", num(1)),
                   ("for", "i", 1, n, 2,
                    [assign("p", binop("*", var("p"), var("i")))]),
                   ("output", var("p"))]
        return program, None, f"p multiplies the odd numbers up to {n}."
    if form == "power-sum":
        n = rng.choice([4, 5, 6])
        program = [assign("s", num(0)), assign("p", num(1)),
                   ("for", "i", 1, n, 1,
                    [assign("p", binop("*", var("p"), num(2))),
                     assign("s", binop("+", var("s"), var("p")))]),
                   ("output", var("s"))]
        return program, None, f"s = 2 + 4 + 8 + ... doubling {n} times."
    n = rng.choice([10, 12, 15])
    program = [assign("c", num(0)),
               ("for", "i", 1, n, 1,
                [("if", cmp("==", binop("%", var("i"), num(3)), num(0)),
                  assign("c", binop("+", var("c"), var("i"))))]),
               ]
    return program, "c", f"c adds the multiples of 3 up to {n}."


TEMPLATES = [
    ("for-sum", tpl_for_sum, 6, "Looping — for-loop sums"),
    ("two-loops", tpl_two_loops, 2, "Looping — for-loop sums"),
    ("while-growth", tpl_while_growth, 7, "Looping — while loops"),
    ("euclid", tpl_euclid, 5, "Looping — while loops"),
    ("counting", tpl_counting, 8, "Looping — counting with if"),
    ("nested", tpl_nested, 6, "Looping — nested loops"),
    ("digits", tpl_digits, 6, "Looping — digit loops"),
    ("sequence", tpl_sequence, 5, "Looping — sequences"),
    ("product", tpl_product, 5, "Looping — products"),
]


def main():
    rng = random.Random(20261219)
    questions, seen = [], set()
    for name, template, quota, skill in TEMPLATES:
        made = 0
        for _ in range(2000):
            if made >= quota:
                break
            program, ask_var, note = template(rng)
            try:
                env, output, trace = execute(program)
            except Exception:
                continue
            value = env[ask_var] if ask_var else output
            if value is None or Fraction(value).denominator != 1:
                continue
            if abs(value) > 5000:
                continue
            prompt_text = "\n".join(render_program(program))
            if prompt_text in seen:
                continue
            seen.add(prompt_text)
            answer = int(value)
            if ask_var:
                ask = (f"What is the final value of {ask_var} when this "
                       "program is executed?")
            else:
                ask = "What is output by the following program?"
            deepest = max((d for d, _ in trace), default=0)
            table = trace_table([e for d, e in trace if d == deepest],
                                variables_in(program))
            explanation = note
            if table:
                explanation += "<br>" + table
            explanation += f"<br>The answer is {answer}."
            questions.append({
                "id": len(questions) + 1,
                "skill": skill,
                "prompt": f"{ask}<br>{program_html(program)}",
                "choices": make_choices(program, answer, ask_var),
                "answer": str(answer),
                "explanation": explanation,
            })
            made += 1
        assert made == quota, (name, made)
    assert len(questions) == 50
    out = Path(__file__).resolve().parent.parent / "data" / "wdtpd-looping.json"
    out.write_text(json.dumps(questions, indent=2) + "\n")
    from collections import Counter
    print("questions:", len(questions))
    print(Counter(q["skill"] for q in questions))
    for q in questions:
        print(q["id"], q["skill"], "| answer:", q["answer"],
              "| choices:", q["choices"])


if __name__ == "__main__":
    main()
