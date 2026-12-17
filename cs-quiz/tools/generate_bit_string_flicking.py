#!/usr/bin/env python3
"""Generate ACSL Junior Contest 2 Bit-String Flicking questions.

Expressions are built as trees over bit strings with NOT/AND/XOR/OR and
LSHIFT/RSHIFT/LCIRC/RCIRC. Precedence (per sample solutions):
NOT and shifts bind tightest, then AND, then XOR, then OR.
Answers are computed by evaluating the tree; distractors come from
wrong-precedence evaluation, flipped shift direction, shift/circ
confusion, and dropped NOTs. Explanations reduce step by step.
"""
import json
import random
from pathlib import Path

PREC = {"OR": 1, "XOR": 2, "AND": 3}
SHIFTS = ["LSHIFT", "RSHIFT", "LCIRC", "RCIRC"]


class Node:
    def __init__(self, kind, value=None, left=None, right=None, n=None):
        self.kind, self.value = kind, value
        self.left, self.right, self.n = left, right, n

    def clone(self):
        return Node(self.kind, self.value,
                    self.left.clone() if self.left else None,
                    self.right.clone() if self.right else None, self.n)


def bits_not(s):
    return "".join("1" if c == "0" else "0" for c in s)


def bits_bin(op, a, b):
    out = []
    for x, y in zip(a, b):
        if op == "AND":
            out.append("1" if x == y == "1" else "0")
        elif op == "OR":
            out.append("1" if "1" in (x, y) else "0")
        elif op == "XOR":
            out.append("1" if x != y else "0")
    return "".join(out)


def bits_shift(kind, s, n):
    n %= len(s)
    if kind == "LSHIFT":
        return s[n:] + "0" * n
    if kind == "RSHIFT":
        return "0" * n + s[:len(s) - n]
    if kind == "LCIRC":
        return s[n:] + s[:n]
    if kind == "RCIRC":
        return s[len(s) - n:] + s[:len(s) - n] if n else s
    raise ValueError(kind)


def evaluate(node):
    if node.kind == "bits":
        return node.value
    if node.kind == "NOT":
        return bits_not(evaluate(node.left))
    if node.kind == "shift":
        return bits_shift(node.value, evaluate(node.left), node.n)
    return bits_bin(node.kind, evaluate(node.left), evaluate(node.right))


def render(node, parent_prec=0):
    if node.kind == "bits":
        return node.value
    if node.kind == "NOT":
        inner = render(node.left, 4)
        if node.left.kind in PREC:
            inner = f"({render(node.left)})"
        return f"NOT {inner}"
    if node.kind == "shift":
        inner = render(node.left, 4)
        if node.left.kind in PREC:
            inner = f"({render(node.left)})"
        return f"({node.value}-{node.n} {inner})"
    prec = PREC[node.kind]
    text = f"{render(node.left, prec)} {node.kind} {render(node.right, prec + 1)}"
    return f"({text})" if prec < parent_prec else text


def subtrees(node, acc=None):
    acc = [] if acc is None else acc
    acc.append(node)
    if node.left:
        subtrees(node.left, acc)
    if node.right:
        subtrees(node.right, acc)
    return acc


# --------------------------------------------------------------- generation
def rand_bits(rng, width):
    # avoid all-0 / all-1 strings, which make questions trivial
    while True:
        s = "".join(rng.choice("01") for _ in range(width))
        if 1 < s.count("1") < width - 1:
            return s


def leaf(rng, width):
    return Node("bits", value=rand_bits(rng, width))


def maybe_not(rng, node, p=0.25):
    return Node("NOT", left=node) if rng.random() < p else node


def shifted(rng, node, width):
    return Node("shift", value=rng.choice(SHIFTS), left=node,
                n=rng.randint(1, width - 2))


def build(rng, kind, width):
    if kind == "simple":
        # one or two logic ops, maybe a NOT
        left = maybe_not(rng, leaf(rng, width), 0.35)
        node = Node(rng.choice(["AND", "OR", "XOR"]), left=left,
                    right=maybe_not(rng, leaf(rng, width), 0.2))
        if rng.random() < 0.4:
            node = Node(rng.choice(["AND", "OR", "XOR"]), left=node,
                        right=leaf(rng, width))
        return node
    if kind == "precedence":
        # chain mixing precedence levels, rendered without full parens
        ops = rng.choice([["OR", "XOR"], ["OR", "AND"], ["XOR", "AND"],
                          ["OR", "AND", "XOR"], ["XOR", "OR", "AND"]])
        operands = [maybe_not(rng, leaf(rng, width), 0.15)
                    for _ in range(len(ops) + 1)]
        # right-nested so rendering is a flat chain and precedence decides
        node = operands[-1]
        for op, operand in zip(reversed(ops), reversed(operands[:-1])):
            node = Node(op, left=operand, right=node)
        return node
    if kind == "shifts":
        parts = [shifted(rng, leaf(rng, width), width) for _ in range(2)]
        if rng.random() < 0.6:
            parts.append(shifted(rng, leaf(rng, width), width))
        node = parts[0]
        for part in parts[1:]:
            node = Node(rng.choice(["AND", "OR", "XOR"]), left=node, right=part)
        return node
    if kind == "nested":
        inner = Node(rng.choice(["AND", "OR", "XOR"]),
                     left=maybe_not(rng, leaf(rng, width), 0.3),
                     right=leaf(rng, width))
        node = shifted(rng, inner, width)
        if rng.random() < 0.5:
            node = Node("NOT", left=node)
        if rng.random() < 0.6:
            node = Node(rng.choice(["AND", "OR"]), left=node,
                        right=maybe_not(rng, leaf(rng, width), 0.2))
        return node
    raise ValueError(kind)


# --------------------------------------------------------------- distractors
FLIP_SHIFT = {"LSHIFT": "RSHIFT", "RSHIFT": "LSHIFT",
              "LCIRC": "RCIRC", "RCIRC": "LCIRC"}
CONFUSE_SHIFT = {"LSHIFT": "LCIRC", "LCIRC": "LSHIFT",
                 "RSHIFT": "RCIRC", "RCIRC": "RSHIFT"}


def mutant_values(tree, answer):
    """Evaluate plausible wrong versions of the expression."""
    out = []

    def add(node):
        try:
            v = evaluate(node)
        except Exception:
            return
        if v != answer and v not in out:
            out.append(v)

    for i, sub in enumerate(subtrees(tree)):
        if sub.kind == "shift":
            for table in (FLIP_SHIFT, CONFUSE_SHIFT):
                clone = tree.clone()
                target = subtrees(clone)[i]
                target.value = table[target.value]
                add(clone)
            clone = tree.clone()
            target = subtrees(clone)[i]
            target.n = target.n + 1 if target.n > 1 else target.n + 2
            add(clone)
        if sub.kind == "NOT":
            clone = tree.clone()
            target_parent = subtrees(clone)[i]
            # replace NOT x with x by copying x's fields up
            inner = target_parent.left
            target_parent.kind, target_parent.value = inner.kind, inner.value
            target_parent.left, target_parent.right = inner.left, inner.right
            target_parent.n = inner.n
            add(clone)
        if sub.kind in PREC:
            for other in PREC:
                if other != sub.kind:
                    clone = tree.clone()
                    subtrees(clone)[i].kind = other
                    add(clone)
    # wrong precedence: evaluate a flat chain strictly left to right is
    # already covered by operator swaps in most cases; add bit flips last
    flips = []
    for i in range(len(answer)):
        flipped = answer[:i] + ("1" if answer[i] == "0" else "0") + answer[i + 1:]
        if flipped not in out and flipped not in flips:
            flips.append(flipped)
    out.sort(key=lambda v: sum(a != b for a, b in zip(v, answer)))
    return out + flips


# --------------------------------------------------------------- explanation
def reduction_steps(tree):
    work = tree.clone()
    lines = [render(work)]

    def find_reducible(node):
        # innermost unary/binary whose operands are literal bit strings
        if node.kind == "bits":
            return None
        if node.kind in ("NOT", "shift") and node.left.kind == "bits":
            return node
        if node.kind in PREC and node.left.kind == "bits" \
                and node.right.kind == "bits":
            return node
        for child in (node.left, node.right):
            if child:
                found = find_reducible(child)
                if found:
                    return found
        return None

    while work.kind != "bits":
        target = find_reducible(work)
        value = evaluate(target)
        target.kind, target.value = "bits", value
        target.left = target.right = None
        lines.append(render(work))
    return lines


def main():
    rng = random.Random(20261218)
    plan = (["simple"] * 14 + ["precedence"] * 12 +
            ["shifts"] * 16 + ["nested"] * 8)
    skill_names = {
        "simple": "Bit-String Flicking — AND / OR / XOR / NOT",
        "precedence": "Bit-String Flicking — precedence",
        "shifts": "Bit-String Flicking — shifts and circulates",
        "nested": "Bit-String Flicking — nested operations",
    }
    questions, seen = [], set()
    for kind in plan:
        for _ in range(500):
            width = rng.choice([5, 5, 5, 6])
            tree = build(rng, kind, width)
            leaves = [n.value for n in subtrees(tree) if n.kind == "bits"]
            if len(set(leaves)) != len(leaves):
                continue
            answer = evaluate(tree)
            if set(answer) == {"0"} or set(answer) == {"1"}:
                continue
            prompt = f"Evaluate:<br><code>{render(tree)}</code>"
            if prompt in seen:
                continue
            distract = mutant_values(tree, answer)
            if len(distract) < 3:
                continue
            seen.add(prompt)
            questions.append({
                "id": len(questions) + 1,
                "skill": skill_names[kind],
                "prompt": prompt,
                "choices": [answer] + distract[:3],
                "answer": answer,
                "explanation": "<br>".join(
                    f"= {line}" for line in reduction_steps(tree)),
            })
            break
        else:
            raise RuntimeError(f"could not make {kind}")
    assert len(questions) == 50
    out = Path(__file__).resolve().parent.parent / "data" / "bit-string-flicking.json"
    out.write_text(json.dumps(questions, indent=2) + "\n")
    from collections import Counter
    print("questions:", len(questions))
    print(Counter(q["skill"] for q in questions))
    for q in questions:
        print(q["id"], q["prompt"].replace("<br>", " "), "| answer:", q["answer"],
              "| choices:", q["choices"])


if __name__ == "__main__":
    main()
