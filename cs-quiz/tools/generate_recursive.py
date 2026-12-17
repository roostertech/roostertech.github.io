#!/usr/bin/env python3
"""Generate ACSL Junior Contest 1 Recursive Functions questions.

Each definition is executed by a tracing evaluator: the answer and the
worked solution (one equation per distinct call, sample-paper style) both
come from that execution, and a second memo-free evaluation must agree.
Distractors are near-misses: off-by-a-step, forgotten constant, inner
call value, sign slips.
"""
import json
from pathlib import Path

QUESTIONS = []


def is_prime(n):
    if n < 2:
        return False
    return all(n % d for d in range(2, int(n ** 0.5) + 1))


class Definition:
    """cases: list of (condition_text, condition_fn, rhs_text_fn, rhs_fn).
    rhs_fn(f, *args) may call f recursively. rhs_text_fn(*args) renders RHS."""

    def __init__(self, cases, arity=1):
        self.cases = cases
        self.arity = arity

    def render(self):
        rows = "".join(
            f"<tr><td>{rhs_text(*(['x'] if self.arity == 1 else ['x', 'y']))}</td>"
            f"<td>if {cond_text}</td></tr>"
            for cond_text, _, rhs_text, _ in self.cases
        )
        name = "f(x)" if self.arity == 1 else "f(x, y)"
        return (f'<table class="piecewise"><tr><td rowspan="{len(self.cases)}">{name} =</td>'
                f"{rows[4:]}</table>") if False else (
            f'<div class="piecewise"><span>{name} =</span><table>{rows}</table></div>')

    def evaluate(self, *args):
        """Return (value, ordered distinct calls [(args, rhs_text, value)])."""
        calls = []
        seen = {}

        depth = [0]
        def f(*a):
            depth[0] += 1
            if depth[0] > 200:
                raise ValueError(f"recursion too deep at {a}")
            if a in seen:
                return seen[a]
            for cond_text, cond, rhs_text, rhs in self.cases:
                if cond(*a):
                    # Record placeholder first so order is outermost-first.
                    entry = [a, None, None]
                    calls.append(entry)
                    value = rhs(f, *a)
                    entry[1] = rhs_text(*a)
                    entry[2] = value
                    seen[a] = value
                    return value
            raise ValueError(f"no case matches {a}")

        value = f(*args)
        return value, [(tuple(a), t, v) for a, t, v in calls]

    def evaluate_plain(self, *args):
        def f(*a):
            for _, cond, _, rhs in self.cases:
                if cond(*a):
                    return rhs(f, *a)
            raise ValueError(f"no case matches {a}")
        return f(*args)


def call_text(args):
    return "f(" + ", ".join(str(a) for a in args) + ")"


def make_choices(answer, inner_values):
    offsets = [1, -1, 2, -2, 3, -3, 5, -5, 4, -4, 10, -10]
    candidates = []
    for v in inner_values:
        if v != answer:
            candidates.append(v)
    candidates += [answer + o for o in offsets]
    if answer != 0:
        candidates.append(-answer)
    choices = [answer]
    for c in candidates:
        if c not in choices and abs(c) <= max(200, abs(answer) * 2):
            choices.append(c)
        if len(choices) == 4:
            break
    assert len(choices) == 4, (answer, choices)
    return [str(c) for c in choices], str(answer)


def add_question(prompt, definition, args, skill, ask_text=None):
    value, calls = definition.evaluate(*args)
    assert definition.evaluate_plain(*args) == value
    assert len(calls) <= 14, (prompt, len(calls))
    lines = [f"{call_text(a)} = {rhs} = {v}" for a, rhs, v in calls]
    explanation = "<br>".join(lines) + "<br>Now substitute backwards to get the answer."
    inner = [v for _, _, v in calls[1:]]
    choices, answer = make_choices(value, inner)
    ask = ask_text or f"Find {call_text(args)}."
    QUESTIONS.append({
        "id": len(QUESTIONS) + 1,
        "skill": skill,
        "prompt": f"{ask}<br>{definition.render()}",
        "choices": choices,
        "answer": answer,
        "explanation": explanation,
    })


def sub_vars(text, x, y):
    """Substitute numbers for x/y, keeping implicit multiplication visible:
    '3x - 4y' at (8,5) -> '3\u00b78 - 4\u00b75', not '38 - 45'."""
    import re as _re
    def repl(m):
        prefix = "\u00b7" if m.group(1).isdigit() else ""
        return m.group(1) + prefix + str(x if m.group(2) == "x" else y)
    return _re.sub(r"(.)([xy])\b", repl, " " + text)[1:]


def C(cond_text, cond, rhs_text, rhs):
    return (cond_text, cond, rhs_text, rhs)


# ---------------------------------------------------------- A. linear chains
# f(x) = f(x-a) + b if x > c; polynomial/constant base otherwise.
linear_specs = [
    # (a, b, c, base_text, base_fn, start)
    (6, 2, 10, "x<sup>2</sup> + 1", lambda x: x * x + 1, 23),
    (3, 10, 8, "x<sup>2</sup> − x", lambda x: x * x - x, 17),
    (2, 1, 7, "4", lambda x: 4, 15),
    (5, 3, 12, "2x − 1", lambda x: 2 * x - 1, 27),
    (4, -2, 9, "x<sup>2</sup>", lambda x: x * x, 21),
    (7, 5, 15, "3x", lambda x: 3 * x, 36),
    (3, -4, 6, "x + 10", lambda x: x + 10, 18),
    (8, 6, 20, "x<sup>2</sup> − 5x", lambda x: x * x - 5 * x, 44),
]
for a, b, c, base_text, base_fn, start in linear_specs:
    sign = "+" if b >= 0 else "−"
    definition = Definition([
        C(f"x &gt; {c}", lambda x, c=c: x > c,
          lambda x, a=a, b=b, sign=sign: f"f({x} − {a}) {sign} {abs(b)}",
          lambda f, x, a=a, b=b: f(x - a) + b),
        C("otherwise", lambda x: True,
          lambda x, base_text=base_text: base_text.replace("x", f"({x})") if "x" in base_text else base_text,
          lambda f, x, base_fn=base_fn: base_fn(x)),
    ])
    add_question("", definition, (start,), "Recursive functions — one variable")

# Three-case definitions with a middle band that steps up.
band_definitions = [
    (Definition([
        C("x &gt; 8", lambda x: x > 8,
          lambda x: f"f({x} \u2212 3) + {x}", lambda f, x: f(x - 3) + x),
        C("6 &lt; x \u2264 8", lambda x: 6 < x <= 8,
          lambda x: f"f({x} + 1) \u2212 2", lambda f, x: f(x + 1) - 2),
        C("x \u2264 6", lambda x: x <= 6,
          lambda x: f"({x})<sup>2</sup> \u2212 ({x})", lambda f, x: x * x - x),
    ]), 13),
    (Definition([
        C("x &gt; 5", lambda x: x > 5,
          lambda x: f"f({x} \u2212 2) + {x}", lambda f, x: f(x - 2) + x),
        C("x &lt; 5", lambda x: x < 5,
          lambda x: f"f({x} + 1) \u2212 4", lambda f, x: f(x + 1) - 4),
        C("x = 5", lambda x: x == 5,
          lambda x: "20", lambda f, x: 20),
    ]), 12),
    (Definition([
        C("x &gt; 7", lambda x: x > 7,
          lambda x: f"f({x} \u2212 2) + 1", lambda f, x: f(x - 2) + 1),
        C("x &lt; 7", lambda x: x < 7,
          lambda x: f"f({x} + 1) \u2212 2", lambda f, x: f(x + 1) - 2),
        C("x = 7", lambda x: x == 7,
          lambda x: "4", lambda f, x: 4),
    ]), 15),
    (Definition([
        C("x &gt; 10", lambda x: x > 10,
          lambda x: f"f({x} \u2212 5) + 3", lambda f, x: f(x - 5) + 3),
        C("6 &lt; x \u2264 10", lambda x: 6 < x <= 10,
          lambda x: f"f({x} + 1) \u2212 2", lambda f, x: f(x + 1) - 2),
        C("x \u2264 6", lambda x: x <= 6,
          lambda x: f"2({x}) + 2", lambda f, x: 2 * x + 2),
    ]), 20),
]
for definition, start in band_definitions:
    add_question("", definition, (start,), "Recursive functions \u2014 one variable")

# ---------------------------------------------------------- B. two variables
two_var_specs = [
    # (dx_lt, dy_lt, add_lt, eq_text, eq_fn, gt_text, gt_fn, start)
    (1, -2, 1, "2f(x + 2, y − 1) − 2", lambda f, x, y: 2 * f(x + 2, y - 1) - 2,
     "3x − 4y", lambda f, x, y: 3 * x - 4 * y, (4, 10)),
    (-3, 2, -1, "y + x", lambda f, x, y: y + x,
     "f(2x + 1, y − 4) + 1", lambda f, x, y: f(2 * x + 1, y - 4) + 1, (12, 3)),
    (2, -3, 2, "f(x − 1, y) − 3", lambda f, x, y: f(x - 1, y) - 3,
     "2x + 5y", lambda f, x, y: 2 * x + 5 * y, (2, 11)),
    (-2, 1, -3, "f(x + 2, y − 2) + 1", lambda f, x, y: f(x + 2, y - 2) + 1,
     "x<sup>2</sup> − 3y", lambda f, x, y: x * x - 3 * y, (9, 4)),
    (3, -1, -2, "x·y − 5", lambda f, x, y: x * y - 5,
     "4x − y", lambda f, x, y: 4 * x - y, (3, 9)),
    (-1, 3, 4, "2y − x", lambda f, x, y: 2 * y - x,
     "x + 2y", lambda f, x, y: x + 2 * y, (8, 2)),
    (2, -2, -1, "f(x + 1, y + 1) + 2", lambda f, x, y: f(x + 1, y + 1) + 2,
     "5x − 2y", lambda f, x, y: 5 * x - 2 * y, (5, 11)),
    (-4, 2, 3, "3y + 1", lambda f, x, y: 3 * y + 1,
     "2x − 3y", lambda f, x, y: 2 * x - 3 * y, (14, 5)),
    (1, -3, 5, "x<sup>2</sup> + y", lambda f, x, y: x * x + y,
     "6x − y", lambda f, x, y: 6 * x - y, (4, 13)),
    (-2, 4, -2, "4x − y", lambda f, x, y: 4 * x - y,
     "x·y − 10", lambda f, x, y: x * y - 10, (11, 6)),
]
for dx, dy, add_c, eq_text, eq_fn, gt_text, gt_fn, start in two_var_specs:
    # Direction of the "moving" case depends on which side we start from:
    # specs with dx>0 move while x<y; specs with dx<0 move while x>y and
    # their gt_text is actually the x<y base. Normalize by start point.
    if start[0] < start[1]:
        move_cond, move_text = "x &lt; y", "x &lt; y"
        base_cond, base_text, base_fn = "x &gt; y", gt_text, gt_fn
        move = (move_text, lambda x, y: x < y)
        base = (base_cond, lambda x, y: x > y)
    else:
        move = ("x &gt; y", lambda x, y: x > y)
        base = ("x &lt; y", lambda x, y: x < y)
        base_text, base_fn = gt_text, gt_fn
    sx = "+" if dx >= 0 else "−"
    sy = "+" if dy >= 0 else "−"
    sa = "+" if add_c >= 0 else "−"
    definition = Definition([
        C(move[0], move[1],
          lambda x, y, dx=dx, dy=dy, add_c=add_c, sx=sx, sy=sy, sa=sa:
              f"f({x} {sx} {abs(dx)}, {y} {sy} {abs(dy)}) {sa} {abs(add_c)}",
          lambda f, x, y, dx=dx, dy=dy, add_c=add_c: f(x + dx, y + dy) + add_c),
        C("x = y", lambda x, y: x == y,
          lambda x, y, eq_text=eq_text: sub_vars(eq_text, x, y),
          eq_fn),
        C(base[0], base[1],
          lambda x, y, base_text=base_text: sub_vars(base_text, x, y),
          base_fn),
    ], arity=2)
    add_question("", definition, start, "Recursive functions — two variables")

# ---------------------------------------------------------- C. nested + floor
floor_specs = [
    (200, 5, 2, 10, 3, 2, -5),
    (150, 5, 2, 10, 3, 2, -5),
    (320, 4, 3, 8, 2, 1, -4),
    (96, 3, 1, 6, 2, 3, -2),
    (500, 5, 4, 12, 4, 2, -6),
    (180, 6, 2, 9, 3, 1, -3),
]
for start, d1, s1, a1, d2, s2, a2 in floor_specs:
    definition = Definition([
        C("x &gt; 20", lambda x: x > 20,
          lambda x, d1=d1, s1=s1, a1=a1: f"f([{x}/{d1}] − {s1}) + {a1}",
          lambda f, x, d1=d1, s1=s1, a1=a1: f(x // d1 - s1) + a1),
        C("10 ≤ x ≤ 20", lambda x: 10 <= x <= 20,
          lambda x, d2=d2, s2=s2, a2=a2: f"f([{x}/{d2}] + {s2}) − {abs(a2)}",
          lambda f, x, d2=d2, s2=s2, a2=a2: f(x // d2 + s2) + a2),
        C("x &lt; 10", lambda x: x < 10,
          lambda x: f"[{x}/2] + {x}",
          lambda f, x: x // 2 + x),
    ])
    # Ask for f(f(f(start))) — evaluate outer calls manually for the trace.
    v1, calls1 = definition.evaluate(start)
    v2, calls2 = definition.evaluate(v1)
    v3, calls3 = definition.evaluate(v2)
    lines = []
    for label, v, calls in [(f"f({start})", v1, calls1), (f"f({v1})", v2, calls2),
                            (f"f({v2})", v3, calls3)]:
        lines.append(f"{label}: " + "; ".join(
            f"{call_text(a)} = {rhs} = {val}" for a, rhs, val in calls))
    choices, answer = make_choices(v3, [v1, v2])
    QUESTIONS.append({
        "id": len(QUESTIONS) + 1,
        "skill": "Recursive functions — nested calls",
        "prompt": (f"[x] = greatest integer less than or equal to x.<br>"
                   f"Find f(f(f({start}))).<br>{definition.render()}"),
        "choices": choices,
        "answer": answer,
        "explanation": "<br>".join(lines) +
                       f"<br>So f(f(f({start}))) = f(f({v1})) = f({v2}) = {v3}.",
    })

# ---------------------------------------------------------- D. even/odd/prime
parity_specs = [
    # (start, even_op, even_add, odd_op, odd_add, base_text, base_fn)
    (36, ("div2", -3), ("plus1", 4), "x<sup>2</sup>", lambda x: x * x),
    (48, ("div2", -2), ("plus1", 5), "3x", lambda x: 3 * x),
    (27, ("div2", 4), ("plus1", -3), "x<sup>2</sup> − 2x", lambda x: x * x - 2 * x),
    (64, ("div2", -5), ("plus1", 6), "2x + 1", lambda x: 2 * x + 1),
    (45, ("div2", 2), ("plus1", -4), "x<sup>2</sup> + x", lambda x: x * x + x),
    (80, ("div2", -1), ("plus1", 3), "5x", lambda x: 5 * x),
]
for start, (even_op, even_add), (odd_op, odd_add), base_text, base_fn in parity_specs:
    def se(a):
        return "+" if a >= 0 else "−"
    definition = Definition([
        C("x is even and x &gt; 10", lambda x: x % 2 == 0 and x > 10,
          lambda x, even_add=even_add: f"f({x}/2) {se(even_add)} {abs(even_add)}",
          lambda f, x, even_add=even_add: f(x // 2) + even_add),
        C("x is odd, not prime, and x &gt; 10",
          lambda x: x % 2 == 1 and not is_prime(x) and x > 10,
          lambda x, odd_add=odd_add: f"f({x} + 1) {se(odd_add)} {abs(odd_add)}",
          lambda f, x, odd_add=odd_add: f(x + 1) + odd_add),
        C("otherwise", lambda x: True,
          lambda x, base_text=base_text: base_text.replace("x", f"({x})"),
          lambda f, x, base_fn=base_fn: base_fn(x)),
    ])
    add_question("", definition, (start,), "Recursive functions — even / odd / prime")

# ---------------------------------------------------------- E. f(f(x-a)) + b
nested_specs = [
    (3, 3, "x<sup>2</sup> \u2212 2", lambda x: x * x - 2, 8),
    (2, 4, "x \u2212 2", lambda x: x - 2, 11),
    (4, -1, "x \u2212 2", lambda x: x - 2, 11),
    (3, 5, "x \u2212 2", lambda x: x - 2, 8),
    (3, 3, "\u2212x", lambda x: -x, 9),
]
for a, b, base_text, base_fn, start in nested_specs:
    sign = "+" if b >= 0 else "−"
    definition = Definition([
        C("x &gt; 0", lambda x: x > 0,
          lambda x, a=a, b=b, sign=sign: f"f(f({x} − {a})) {sign} {abs(b)}",
          lambda f, x, a=a, b=b: f(f(x - a)) + b),
        C("otherwise", lambda x: True,
          lambda x, base_text=base_text: base_text.replace("x", f"({x})"),
          lambda f, x, base_fn=base_fn: base_fn(x)),
    ])
    add_question("", definition, (start,), "Recursive functions — nested calls")

# ---------------------------------------------------------- F. digit recursion
digit_specs = [
    ("sum", 4827), ("sum", 90314), ("count", 70707), ("product", 2345),
]
for kind, start in digit_specs:
    if kind == "sum":
        definition = Definition([
            C("x &gt; 0", lambda x: x > 0,
              lambda x: f"f([{x}/10]) + {x % 10 if isinstance(x, int) else chr(39)+'last digit'+chr(39)}",
              lambda f, x: f(x // 10) + x % 10),
            C("x = 0", lambda x: x == 0, lambda x: "0", lambda f, x: 0),
        ])
        note = " ([x/10] drops the last digit; the added term is that digit.)"
    elif kind == "count":
        definition = Definition([
            C("x &gt; 0", lambda x: x > 0,
              lambda x: f"f([{x}/10]) + {1 if isinstance(x,int) and x % 10 == 7 else 0 if isinstance(x,int) else chr(39)+'1 if last digit is 7, else 0'+chr(39)}",
              lambda f, x: f(x // 10) + (1 if x % 10 == 7 else 0)),
            C("x = 0", lambda x: x == 0, lambda x: "0", lambda f, x: 0),
        ])
        note = " (This counts how many digits of x are 7.)"
    else:
        definition = Definition([
            C("x &gt; 0", lambda x: x > 0,
              lambda x: f"f([{x}/10]) \u00d7 {x % 10 if isinstance(x, int) else chr(39)+'last digit'+chr(39)}",
              lambda f, x: f(x // 10) * (x % 10)),
            C("x = 0", lambda x: x == 0, lambda x: "1", lambda f, x: 1),
        ])
        note = " (This multiplies the digits of x.)"
    value, calls = definition.evaluate(start)
    assert definition.evaluate_plain(start) == value
    lines = [f"{call_text(a)} = {rhs} = {v}" for a, rhs, v in calls]
    if kind == "product":
        choices, answer = [str(value), "60", "24", "100"], str(value)
    else:
        choices, answer = make_choices(value, [v for _, _, v in calls[1:]])
    QUESTIONS.append({
        "id": len(QUESTIONS) + 1,
        "skill": "Recursive functions — digits",
        "prompt": f"Find f({start}).{note}<br>{definition.render()}",
        "choices": choices,
        "answer": answer,
        "explanation": "<br>".join(lines) + "<br>Now substitute backwards.",
    })

# ---------------------------------------------------------- G. growth problems
growth_specs = [
    ("An amoeba is placed in a jar at noon. It splits into two amoebas at "
     "midnight, and this repeats every 12 hours for each amoeba. How many "
     "days will it take to have at least 1000 amoebas?", 2, 12, 1000, "days"),
    ("A bacteria culture doubles every 3 hours. Starting with 1 bacterium, "
     "how many hours until there are at least 500 bacteria?", 2, 3, 500, "hours"),
    ("A sheet of paper is folded in half repeatedly, doubling the number of "
     "layers each time. Starting with 1 layer, how many folds until there "
     "are at least 200 layers?", 2, 1, 200, "folds"),
    ("A rumor spreads so that the number of people who know it triples "
     "every day. Starting with 1 person, how many days until at least "
     "700 people know it?", 3, 1, 700, "days"),
]
for text, factor, period, target, unit in growth_specs:
    count, steps = 1, 0
    rows = [(steps, count)]
    while count < target:
        count *= factor
        steps += 1
        rows.append((steps, count))
    if unit == "days" and period == 12:
        answer_val = steps / 2
        answer = str(int(answer_val)) if answer_val == int(answer_val) else str(answer_val)
        expl_rows = "; ".join(f"after {s/2:g} days: {c}" for s, c in rows)
        distract = [f"{answer_val - 0.5:g}", f"{answer_val + 0.5:g}",
                    f"{answer_val + 1:g}"]
        choices = [answer] + [d for d in distract if d != answer][:3]
    elif unit == "hours":
        answer_val = steps * period
        answer = str(answer_val)
        expl_rows = "; ".join(f"after {s*period} hours: {c}" for s, c in rows)
        choices = [answer, str(answer_val - period), str(answer_val + period),
                   str(answer_val - 1)]
    else:
        answer = str(steps)
        expl_rows = "; ".join(f"after {s} {unit}: {c}" for s, c in rows)
        choices = [answer, str(steps - 1), str(steps + 1), str(steps + 2)]
    assert len(set(choices)) == 4
    QUESTIONS.append({
        "id": len(QUESTIONS) + 1,
        "skill": "Recursive functions — growth",
        "prompt": text,
        "choices": choices,
        "answer": answer,
        "explanation": (f"The count multiplies by {factor} each step: {expl_rows}. "
                        f"The first count reaching {target} gives the answer: {answer} {unit}."),
    })

# ---------------------------------------------------------- H. Fibonacci-like
fib_specs = [
    (1, 1, 9, "f(n − 1) + f(n − 2)"),
    (2, 3, 8, "f(n − 1) + f(n − 2)"),
    (1, 2, 8, "2·f(n − 1) + f(n − 2)"),
]
for f1, f2, n, rule in fib_specs:
    mult = 2 if rule.startswith("2") else 1
    definition = Definition([
        C("n = 1", lambda x: x == 1, lambda x, f1=f1: str(f1), lambda f, x, f1=f1: f1),
        C("n = 2", lambda x: x == 2, lambda x, f2=f2: str(f2), lambda f, x, f2=f2: f2),
        C("n &gt; 2", lambda x: x > 2,
          lambda x, mult=mult: (f"2·f({x} − 1) + f({x} − 2)" if mult == 2
                                else f"f({x} − 1) + f({x} − 2)"),
          lambda f, x, mult=mult: mult * f(x - 1) + f(x - 2)),
    ])
    # Render with n instead of x for readability.
    value, calls = definition.evaluate(n)
    assert definition.evaluate_plain(n) == value
    seq = [definition.evaluate_plain(i) for i in range(1, n + 1)]
    choices, answer = make_choices(value, list(reversed(seq[:-1]))[:2])
    QUESTIONS.append({
        "id": len(QUESTIONS) + 1,
        "skill": "Recursive functions — sequences",
        "prompt": (f"A sequence is defined by f(1) = {f1}, f(2) = {f2}, and "
                   f"f(n) = {rule} for n &gt; 2. Find f({n})."),
        "choices": choices,
        "answer": answer,
        "explanation": ("Build the sequence from the start: " +
                        ", ".join(f"f({i}) = {v}" for i, v in enumerate(seq, 1)) +
                        f". So f({n}) = {value}."),
    })

assert len(QUESTIONS) == 50, len(QUESTIONS)
out = Path(__file__).resolve().parent.parent / "data" / "recursive-functions.json"
out.write_text(json.dumps(QUESTIONS, indent=2) + "\n")

from collections import Counter
print("questions:", len(QUESTIONS))
print(Counter(q["skill"] for q in QUESTIONS))
for q in QUESTIONS:
    prompt = q["prompt"].replace("<br>", " | ")
    import re
    prompt = re.sub(r"<[^>]+>", "", prompt)
    print(q["id"], q["skill"], "|", prompt[:130], "| answer:", q["answer"], "| choices:", q["choices"])
