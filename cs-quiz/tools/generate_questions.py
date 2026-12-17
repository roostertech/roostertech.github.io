#!/usr/bin/env python3
"""Generate and verify the ACSL Junior Contest 1 Computer Number Systems set.

Every answer is computed here from the operands (never typed by hand), and
distractors are built from common student errors: off-by-one place values,
swapped adjacent digits, grouping from the wrong end, treating a hex digit
as decimal, carrying at 10 instead of at the base, etc.
"""
import json
from pathlib import Path

DIGITS = "0123456789ABCDEF"
QUESTIONS = []


def fmt(n, base):
    if n == 0:
        return "0"
    out = ""
    while n:
        out = DIGITS[n % base] + out
        n //= base
    return out


def val(s, base):
    return int(s, base)


def notation(s, base):
    return f"{s}<sub>{base}</sub>"


def swap_adjacent(s):
    """Swap an adjacent pair of differing digits (a classic slip).

    Prefer a non-leading pair so the distractor stays the same magnitude;
    swapping the leading digits usually makes it obviously wrong.
    """
    for i in range(1, len(s) - 1):
        if s[i] != s[i + 1]:
            return s[:i] + s[i + 1] + s[i] + s[i + 2:]
    if len(s) == 2 and s[0] != s[1]:
        return s[::-1]
    return s


def make_choices(correct, base, error_values):
    """correct/error_values are integer values; choices are formatted in base."""
    seen = {fmt(correct, base)}
    choices = [fmt(correct, base)]
    for e in error_values:
        if e is None or e < 0:
            continue
        # Reject distractors whose magnitude gives them away.
        if correct >= 16 and not (0.5 * correct <= e <= 1.8 * correct):
            continue
        s = fmt(e, base)
        if s not in seen:
            seen.add(s)
            choices.append(s)
        if len(choices) == 4:
            break
    # Fallback near-misses if the error models collided.
    for delta in (1, -1, base, -base, base - 1, -(base - 1), 2, -2, base + 1):
        if len(choices) == 4:
            break
        e = correct + delta
        if e >= 0 and fmt(e, base) not in seen:
            seen.add(fmt(e, base))
            choices.append(fmt(e, base))
    assert len(choices) == 4, (correct, base, choices)
    return [notation(c, base) if base != 10 else c for c in choices], (
        notation(fmt(correct, base), base) if base != 10 else fmt(correct, base)
    )


def add(prompt, choices, answer, explanation, skill):
    assert len(choices) == 4 and len(set(choices)) == 4, prompt
    assert answer in choices, prompt
    QUESTIONS.append(
        {
            "id": len(QUESTIONS) + 1,
            "skill": skill,
            "prompt": prompt,
            "choices": choices,
            "answer": answer,
            "explanation": explanation,
        }
    )


def place_value_explanation(s, base):
    terms = []
    n = len(s)
    for i, ch in enumerate(s):
        power = n - 1 - i
        d = DIGITS.index(ch)
        if d:
            terms.append(f"{d}×{base}<sup>{power}</sup>")
    total = val(s, base)
    expanded = " + ".join(
        f"{DIGITS.index(ch)}×{base ** (n - 1 - i)}"
        for i, ch in enumerate(s)
        if DIGITS.index(ch)
    )
    return (
        f"Use place values in base {base}: {notation(s, base)} = "
        + " + ".join(terms)
        + f" = {expanded} = {total}."
    )


def division_explanation(n, base):
    steps = []
    x = n
    while x:
        steps.append(f"{x} ÷ {base} = {x // base} remainder {fmt(x % base, base)}")
        x //= base
    return (
        "Divide repeatedly by "
        f"{base} and read the remainders from last to first: "
        + "; ".join(steps)
        + f". So {n}<sub>10</sub> = {notation(fmt(n, base), base)}."
    )


def grouping_explanation(s, from_base, to_base):
    bits_per = {8: 3, 16: 4}
    binary = "".join(fmt(DIGITS.index(ch), 2).rjust(bits_per[from_base], "0") for ch in s)
    binary = binary.lstrip("0") or "0"
    group = bits_per[to_base]
    padded = binary.rjust(((len(binary) + group - 1) // group) * group, "0")
    groups = [padded[i:i + group] for i in range(0, len(padded), group)]
    result = "".join(fmt(int(g, 2), to_base) for g in groups).lstrip("0") or "0"
    return (
        f"Convert each base-{from_base} digit to {bits_per[from_base]} bits: "
        f"{notation(s, from_base)} = {notation(binary, 2)}. "
        f"Regroup the bits in {group}s from the right: {' '.join(groups)}. "
        f"Each group is one base-{to_base} digit, giving {notation(result, to_base)}."
    )


# ---------------------------------------------------------------- conversions
for s in ["101101", "1101011", "10101110", "11100101", "100111011"]:
    correct = val(s, 2)
    # Errors: drop/double a place value, read bits in reverse, off by one bit.
    errors = [correct + 8, correct - 16, correct + 1, correct - 4, val(s[::-1], 2)]
    choices, answer = make_choices(correct, 10, errors)
    add(
        f"Convert {notation(s, 2)} to decimal.",
        choices, answer, place_value_explanation(s, 2), "Binary → decimal",
    )

for n in [45, 86, 173, 219, 342]:
    correct = n
    s = fmt(n, 2)
    errors = [val(swap_adjacent(s), 2), n + 8, n - 8, n + 1, n - 16]
    choices, answer = make_choices(correct, 2, errors)
    add(
        f"Convert {n}<sub>10</sub> to binary.",
        choices, answer, division_explanation(n, 2), "Decimal → binary",
    )

for s in ["247", "531", "764"]:
    correct = val(s, 8)
    errors = [correct + 8, correct - 64, val(swap_adjacent(s), 8), correct + 1]
    choices, answer = make_choices(correct, 10, errors)
    add(
        f"Convert {notation(s, 8)} to decimal.",
        choices, answer, place_value_explanation(s, 8), "Octal → decimal",
    )

for n in [189, 356, 729]:
    s = fmt(n, 8)
    errors = [val(swap_adjacent(s), 8), n + 8, n - 64, n + 1]
    choices, answer = make_choices(n, 8, errors)
    add(
        f"Convert {n}<sub>10</sub> to octal.",
        choices, answer, division_explanation(n, 8), "Decimal → octal",
    )

for s in ["2F", "9C", "1A7"]:
    correct = val(s, 16)
    # Errors: treat the letter digit as one less/more, swap digits, off by 16.
    errors = [correct - 16, correct + 1, val(swap_adjacent(s), 16), correct + 16]
    choices, answer = make_choices(correct, 10, errors)
    add(
        f"Convert {notation(s, 16)} to decimal.",
        choices, answer, place_value_explanation(s, 16), "Hexadecimal → decimal",
    )

for n in [188, 745, 2026]:
    s = fmt(n, 16)
    errors = [val(swap_adjacent(s), 16), n + 16, n - 1, n - 16]
    choices, answer = make_choices(n, 16, errors)
    add(
        f"Convert {n}<sub>10</sub> to hexadecimal.",
        choices, answer, division_explanation(n, 16), "Decimal → hexadecimal",
    )

for s in ["3F8A", "A7C4", "19E6", "D35B", "6C29"]:
    correct = val(s, 16)
    octal = fmt(correct, 8)
    errors = [
        val(swap_adjacent(octal), 8),
        correct + 64,
        correct - 8,
        correct + 8,
    ]
    choices, answer = make_choices(correct, 8, errors)
    add(
        f"Convert {notation(s, 16)} to octal.",
        choices, answer, grouping_explanation(s, 16, 8), "Hexadecimal → octal",
    )

for s in ["2471", "5364", "7015", "6253"]:
    correct = val(s, 8)
    hexs = fmt(correct, 16)
    errors = [val(swap_adjacent(hexs), 16), correct + 16, correct - 256, correct + 1]
    choices, answer = make_choices(correct, 16, errors)
    add(
        f"Convert {notation(s, 8)} to hexadecimal.",
        choices, answer, grouping_explanation(s, 8, 16), "Octal → hexadecimal",
    )

for s, to_base in [
    ("1011110010", 16),
    ("110101101111", 16),
    ("101110101", 8),
    ("1100101110", 8),
    ("1110001011", 8),
]:
    correct = val(s, 2)
    result = fmt(correct, to_base)
    errors = [val(swap_adjacent(result), to_base), correct + to_base, correct - 1, correct + 1]
    choices, answer = make_choices(correct, to_base, errors)
    group = 4 if to_base == 16 else 3
    padded = s.rjust(((len(s) + group - 1) // group) * group, "0")
    groups = [padded[i:i + group] for i in range(0, len(padded), group)]
    expl = (
        f"Group the bits in {group}s from the right: {' '.join(groups)}. "
        f"Each group is one base-{to_base} digit: "
        + ", ".join(f"{g}<sub>2</sub> = {fmt(int(g, 2), to_base)}" for g in groups)
        + f". So {notation(s, 2)} = {notation(result, to_base)}."
    )
    add(
        f"Convert {notation(s, 2)} to {'hexadecimal' if to_base == 16 else 'octal'}.",
        choices, answer, expl,
        f"Binary → {'hexadecimal' if to_base == 16 else 'octal'}",
    )

# ---------------------------------------------------------------- comparisons
def compare_question(cands, ask):
    """cands: list of (digits, base). ask: 'largest' | 'smallest' | 'ones'"""
    labels = [notation(s, b) for s, b in cands]
    values = [val(s, b) for s, b in cands]
    if ask == "ones":
        counts = [bin(v).count("1") for v in values]
        best = max(range(len(cands)), key=lambda i: counts[i])
        assert counts.count(counts[best]) == 1
        detail = "; ".join(
            f"{labels[i]} = {notation(fmt(values[i], 2), 2)} has {counts[i]} ones"
            for i in range(len(cands))
        )
        prompt = ("Which hexadecimal number has the most 1's in its binary representation?<br>"
                  + "&nbsp;&nbsp;".join(labels))
        expl = detail + f". So {labels[best]} has the most."
    else:
        best = (max if ask == "largest" else min)(range(len(cands)), key=lambda i: values[i])
        assert values.count(values[best]) == 1
        detail = "; ".join(f"{labels[i]} = {values[i]}<sub>10</sub>" for i in range(len(cands)))
        prompt = (f"Which of these numbers is the {ask}?<br>"
                  + "&nbsp;&nbsp;".join(labels))
        expl = f"Convert each to decimal: {detail}. The {ask} is {labels[best]}."
    add(prompt, labels, labels[best], expl, "Comparing mixed bases")


compare_question([("77", 8), ("111101", 2), ("44", 16), ("102", 8)], "largest")
compare_question([("35", 16), ("64", 8), ("110111", 2), ("57", 10)], "largest")
compare_question([("2A", 16), ("51", 8), ("101011", 2), ("44", 10)], "smallest")
compare_question([("2C4", 16), ("A6", 16), ("7D", 16), ("AB", 16)], "ones")

# Ordering: letters in order from smallest to largest.
order_cands = [("52", 16), ("124", 8), ("85", 10), ("1010001", 2)]
order_values = [val(s, b) for s, b in order_cands]
order = sorted(range(4), key=lambda i: order_values[i])
correct_seq = "".join("ABCD"[i] for i in order)
seqs = [correct_seq]
for i in range(3):  # adjacent swaps of the correct order
    lst = list(correct_seq)
    lst[i], lst[i + 1] = lst[i + 1], lst[i]
    seqs.append("".join(lst))
listing = "&nbsp;&nbsp;".join(
    f"{'ABCD'[i]}) {notation(s, b)}" for i, (s, b) in enumerate(order_cands)
)
detail = "; ".join(
    f"{'ABCD'[i]} = {order_values[i]}<sub>10</sub>" for i in range(4)
)
add(
    f"Arrange these numbers from smallest to largest and write their letters in that order.<br>{listing}",
    seqs, correct_seq,
    f"Convert each to decimal: {detail}. In increasing order that is {correct_seq}.",
    "Comparing mixed bases",
)

# ---------------------------------------------------------------- arithmetic
def arithmetic_question(terms, to_base, prompt_prefix="Evaluate and express the answer in"):
    """terms: list of (sign, digits, base)."""
    total = sum(sign * val(s, b) for sign, s, b in terms)
    assert total > 0
    expr = ""
    for i, (sign, s, b) in enumerate(terms):
        piece = notation(s, b)
        if i == 0:
            expr += ("− " if sign < 0 else "") + piece
        else:
            expr += (" + " if sign > 0 else " − ") + piece
    dec_expr = ""
    for i, (sign, s, b) in enumerate(terms):
        if i == 0:
            dec_expr += ("−" if sign < 0 else "") + str(val(s, b))
        else:
            dec_expr += (" + " if sign > 0 else " − ") + str(val(s, b))
    base_name = {2: "binary", 8: "octal", 10: "decimal", 16: "hexadecimal"}[to_base]
    result = fmt(total, to_base)
    errors = [val(swap_adjacent(result), to_base), total + to_base, total - 1, total + 1]
    choices, answer = make_choices(total, to_base, errors)
    conv = "; ".join(
        f"{notation(s, b)} = {val(s, b)}<sub>10</sub>" for _, s, b in terms if b != 10
    )
    expl = (
        (f"Convert each term to decimal: {conv}. " if conv else "")
        + f"Then {dec_expr} = {total}<sub>10</sub>"
        + (f" = {notation(result, to_base)}." if to_base != 10 else ".")
    )
    add(
        f"{prompt_prefix} {base_name}:<br>{expr}",
        choices, answer, expl, "Mixed-base arithmetic",
    )


arithmetic_question(
    [(1, "3A", 16), (1, "145", 8), (1, "1011", 2), (-1, "9", 16), (-1, "27", 8), (-1, "101", 2)],
    16,
)
arithmetic_question(
    [(1, "1023E", 16), (1, "2C9B", 16), (1, "8B5", 16), (1, "D4", 16), (1, "F", 16)],
    16,
    prompt_prefix="Add these hexadecimal numbers and express the sum in",
)
arithmetic_question([(1, "11010110", 2), (-1, "101011", 2)], 10,
                    prompt_prefix="Evaluate and express the answer in")
arithmetic_question([(1, "527", 8), (1, "1F", 16), (-1, "101101", 2)], 8)
arithmetic_question([(1, "B4", 16), (-1, "136", 8), (1, "1101", 2)], 2)
arithmetic_question([(1, "745", 8), (-1, "A9", 16), (-1, "110010", 2)], 10)

# ---------------------------------------------------------------- solve for X
def solve_x(known, known_base, total, total_base, x_base, x_first=False):
    known_v, total_v = val(known, known_base), val(total, total_base)
    x = total_v - known_v
    assert x > 0
    x_str = fmt(x, x_base)
    errors = [val(swap_adjacent(x_str), x_base), x + x_base, x - 1, x + 1]
    choices, answer = make_choices(x, x_base, errors)
    x_label = f"X<sub>{x_base}</sub>"
    if x_first:
        prompt = f"Solve for {x_label}:<br>{x_label} + {notation(known, known_base)} = {notation(total, total_base)}"
    else:
        prompt = f"Solve for {x_label}:<br>{notation(known, known_base)} + {x_label} = {notation(total, total_base)}"
    expl = (
        f"Convert to decimal: {notation(known, known_base)} = {known_v}<sub>10</sub> and "
        f"{notation(total, total_base)} = {total_v}<sub>10</sub>. "
        f"So X = {total_v} − {known_v} = {x}<sub>10</sub> = {notation(x_str, x_base)}."
    )
    add(prompt, choices, answer, expl, "Solve for X")


solve_x("100110", 2, "1101011010", 2, 16)
solve_x("3C", 16, "101101011", 2, 8, x_first=True)
solve_x("274", 8, "1F3", 16, 2)

# ---------------------------------------------------------------- verify+emit
assert len(QUESTIONS) == 50, len(QUESTIONS)
prompts = [q["prompt"] for q in QUESTIONS]
assert len(set(prompts)) == 50, "duplicate prompts"

out = Path(__file__).resolve().parent.parent / "data" / "number-systems.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(QUESTIONS, indent=2) + "\n")

from collections import Counter
print("questions:", len(QUESTIONS))
print(Counter(q["skill"] for q in QUESTIONS))
for q in QUESTIONS:
    print(q["id"], q["skill"], "|", q["prompt"].replace("<br>", " "), "| answer:", q["answer"],
          "| choices:", q["choices"])
