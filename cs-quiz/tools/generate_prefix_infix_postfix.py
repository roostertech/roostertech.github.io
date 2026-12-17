#!/usr/bin/env python3
"""Generate ACSL Junior Contest 2 Prefix/Infix/Postfix Notation questions.

Expressions are built as trees; the answer (value or converted form) is
computed from the tree, and the worked solution reduces/converts it step
by step like the sample-paper solutions. Distractors come from mutated
trees: swapped operands, reassociated (wrong-precedence) groupings.
"""
import json
import random
from fractions import Fraction
from pathlib import Path

OPS = ["+", "-", "*", "/", "^"]
PREC = {"+": 1, "-": 1, "*": 2, "/": 2, "^": 3}
RIGHT_ASSOC = {"^"}


class Node:
    def __init__(self, op=None, left=None, right=None, leaf=None):
        self.op, self.left, self.right, self.leaf = op, left, right, leaf

    def is_leaf(self):
        return self.op is None

    def clone(self):
        if self.is_leaf():
            return Node(leaf=self.leaf)
        return Node(self.op, self.left.clone(), self.right.clone())


def apply_op(op, a, b):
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
    if op == "^":
        if b < 0 or b > 4 or abs(a) > 9:
            raise ValueError("exponent too big")
        return a ** int(b)
    raise ValueError(op)


def evaluate(node):
    if node.is_leaf():
        return Fraction(int(node.leaf))
    return apply_op(node.op, evaluate(node.left), evaluate(node.right))


def to_prefix(node):
    if node.is_leaf():
        return node.leaf
    return node.op + to_prefix(node.left) + to_prefix(node.right)


def to_postfix(node):
    if node.is_leaf():
        return node.leaf
    return to_postfix(node.left) + to_postfix(node.right) + node.op


def to_infix(node, parent_prec=0, is_right=False, parent_op=None):
    if node.is_leaf():
        return node.leaf
    prec = PREC[node.op]
    left = to_infix(node.left, prec, False, node.op)
    right = to_infix(node.right, prec, True, node.op)
    text = f"{left} {node.op} {right}"
    need_parens = prec < parent_prec or (
        prec == parent_prec and (
            (is_right and parent_op not in RIGHT_ASSOC) or
            (not is_right and parent_op in RIGHT_ASSOC)))
    return f"({text})" if need_parens else text


def to_infix_full(node):
    if node.is_leaf():
        return node.leaf
    return f"({to_infix_full(node.left)} {node.op} {to_infix_full(node.right)})"


def subtrees(node, acc=None):
    acc = [] if acc is None else acc
    if not node.is_leaf():
        acc.append(node)
        subtrees(node.left, acc)
        subtrees(node.right, acc)
    return acc


# --------------------------------------------------------------- generation
def rand_numeric_tree(rng, depth):
    """Tree over single digits whose value is a moderate integer."""
    for _ in range(200):
        tree = _rand_tree(rng, depth, [str(d) for d in range(1, 10)])
        try:
            value = evaluate(tree)
        except (ZeroDivisionError, ValueError):
            continue
        if value.denominator == 1 and -60 <= value <= 120:
            # every subexpression must also stay tame and integral-ish
            ok = True
            for sub in subtrees(tree):
                try:
                    v = evaluate(sub)
                except (ZeroDivisionError, ValueError):
                    ok = False
                    break
                if abs(v) > 200:
                    ok = False
                    break
            if ok:
                return tree
    raise RuntimeError("could not build numeric tree")


def _rand_tree(rng, depth, leaves):
    if depth == 0 or (depth < 3 and rng.random() < 0.25):
        return Node(leaf=rng.choice(leaves))
    op = rng.choice(OPS if depth <= 2 else ["+", "-", "*", "/"])
    left = _rand_tree(rng, depth - 1, leaves)
    if op == "^":
        right = Node(leaf=rng.choice(["2", "3"]))
        if left.is_leaf() and left.leaf.isdigit() and int(left.leaf) > 5:
            left = Node(leaf=rng.choice(["2", "3", "4", "5"]))
    else:
        right = _rand_tree(rng, depth - 1, leaves)
    return Node(op, left, right)


def rand_var_tree(rng, depth):
    leaves = ["A", "B", "C", "D", "2", "3"]
    for _ in range(200):
        tree = _rand_tree(rng, depth, leaves)
        # want at least two distinct variables and one digit somewhere
        text = to_prefix(tree)
        if len({c for c in text if c.isalpha()}) >= 2:
            return tree
    raise RuntimeError("could not build variable tree")


def _paths(node, path=()):
    if node.is_leaf():
        return []
    return [path] + _paths(node.left, path + ("L",)) + _paths(node.right, path + ("R",))


def _replace_at(node, path, new_sub):
    if not path:
        return new_sub
    clone = node.clone()
    target = clone
    for step in path[:-1]:
        target = target.left if step == "L" else target.right
    if path[-1] == "L":
        target.left = new_sub
    else:
        target.right = new_sub
    return clone


def _at(node, path):
    for step in path:
        node = node.left if step == "L" else node.right
    return node


def mutations(tree):
    """Plausible wrong trees: swap children at one node, or reassociate
    a chain of two operators (the classic wrong-precedence grouping)."""
    out = []
    for path in _paths(tree):
        sub = _at(tree, path)
        swapped = Node(sub.op, sub.right.clone(), sub.left.clone())
        out.append(_replace_at(tree, path, swapped))
        if not sub.left.is_leaf():
            inner = sub.left
            # (a op1 b) op2 c  ->  a op1 (b op2 c)
            alt = Node(inner.op, inner.left.clone(),
                       Node(sub.op, inner.right.clone(), sub.right.clone()))
            out.append(_replace_at(tree, path, alt))
        if not sub.right.is_leaf():
            inner = sub.right
            # a op1 (b op2 c)  ->  (a op1 b) op2 c
            alt = Node(inner.op,
                       Node(sub.op, sub.left.clone(), inner.left.clone()),
                       inner.right.clone())
            out.append(_replace_at(tree, path, alt))
    return out


def distractors_from_mutations(tree, render, answer):
    seen, out = {answer}, []
    for mutant in mutations(tree):
        try:
            text = render(mutant)
        except (ZeroDivisionError, ValueError):
            continue
        if text not in seen:
            seen.add(text)
            out.append(text)
    return out


# --------------------------------------------------------------- explanations
def reduction_steps(tree, notation):
    """Step-by-step reduction like the sample solutions: repeatedly replace
    the innermost operator whose operands are both numbers."""
    work = tree.clone()
    base_render = to_prefix if notation == "prefix" else to_postfix

    def render(node):
        # space-separated tokens so multi-digit intermediates stay readable
        if node.is_leaf():
            return node.leaf
        if notation == "prefix":
            return f"{node.op} {render(node.left)} {render(node.right)}"
        return f"{render(node.left)} {render(node.right)} {node.op}"

    lines = [render(work)]

    def find_reducible(node):
        if node.is_leaf():
            return None
        if node.left.is_leaf() and node.right.is_leaf():
            return node
        return find_reducible(node.left) or find_reducible(node.right)

    while not work.is_leaf():
        target = find_reducible(work)
        value = apply_op(target.op, Fraction(int(target.left.leaf)),
                         Fraction(int(target.right.leaf)))
        assert value.denominator == 1, "non-integer intermediate"
        target.op, target.left, target.right = None, None, None
        target.leaf = str(int(value))
        lines.append(render(work))
    return lines


def conversion_steps(tree, notation):
    """Show full parenthesization, then convert bottom-up."""
    render = to_prefix if notation == "prefix" else to_postfix
    lines = [f"Group by precedence: {to_infix_full(tree)}"]
    # bottom-up: smallest subtrees first
    subs = sorted(subtrees(tree), key=lambda n: len(to_prefix(n)))
    shown = []
    for sub in subs:
        if sub is tree:
            continue
        text = f"{to_infix_full(sub)} → {render(sub)}"
        if text not in shown:
            shown.append(text)
    if shown:
        lines.append("Convert the inner pieces: " + "; ".join(shown))
    lines.append(f"Putting it together: {render(tree)}")
    return lines


# --------------------------------------------------------------- questions
def make_evaluate(rng, notation):
    tree = rand_numeric_tree(rng, rng.choice([3, 3, 4]))
    value = int(evaluate(tree))
    expr = to_prefix(tree) if notation == "prefix" else to_postfix(tree)
    candidates = []
    for mutant in mutations(tree):
        try:
            v = evaluate(mutant)
        except (ZeroDivisionError, ValueError):
            continue
        if v.denominator == 1 and int(v) != value and abs(int(v)) <= 200:
            candidates.append(str(int(v)))
    candidates = [c for c in candidates
                  if abs(int(c)) <= max(60, abs(value) * 2)]
    candidates.sort(key=lambda c: abs(int(c) - value))
    candidates += [str(value + d) for d in (1, -1, 2, -2, 10, -10)]
    choices = [str(value)]
    for c in candidates:
        if c not in choices:
            choices.append(c)
        if len(choices) == 4:
            break
    assert len(choices) == 4
    steps = reduction_steps(tree, notation)
    return {
        "skill": f"Prefix/Infix/Postfix — evaluate {notation}",
        "prompt": (f"Evaluate the following {notation} expression if all "
                   f"numbers are single digits:<br><code>{expr}</code>"),
        "choices": choices,
        "answer": str(value),
        "explanation": "<br>".join(f"= {s}" for s in steps),
    }


def make_convert(rng, target):
    tree = rand_var_tree(rng, rng.choice([2, 3, 3])) if rng.random() < 0.7 \
        else rand_numeric_tree(rng, 3)
    assert len(to_prefix(tree)) <= 11, "tree too big"
    render = to_prefix if target == "prefix" else to_postfix
    answer = render(tree)
    distract = distractors_from_mutations(tree, render, answer)
    assert len(distract) >= 3, (answer, distract)
    return {
        "skill": f"Prefix/Infix/Postfix — infix to {target}",
        "prompt": (f"Convert the following infix expression to {target}:"
                   f"<br><code>{to_infix(tree)}</code>"),
        "choices": [answer] + distract[:3],
        "answer": answer,
        "explanation": "<br>".join(conversion_steps(tree, target)),
    }


def make_to_infix(rng, source):
    tree = rand_var_tree(rng, rng.choice([2, 3]))
    assert len(to_prefix(tree)) <= 9, "tree too big"
    expr = to_prefix(tree) if source == "prefix" else to_postfix(tree)
    answer = to_infix_full(tree)
    distract = distractors_from_mutations(tree, to_infix_full, answer)
    assert len(distract) >= 3, (answer, distract)
    render = to_prefix if source == "prefix" else to_postfix
    subs = sorted(subtrees(tree), key=lambda n: len(to_prefix(n)))
    shown = []
    for sub in subs:
        if sub is tree:
            continue
        text = f"{render(sub)} → {to_infix_full(sub)}"
        if text not in shown:
            shown.append(text)
    lines = []
    if shown:
        lines.append("Convert the inner pieces: " + "; ".join(shown))
    lines.append(f"Putting it together: {answer}")
    return {
        "skill": f"Prefix/Infix/Postfix — {source} to infix",
        "prompt": (f"Convert the following {source} expression to infix "
                   f"(fully parenthesized):<br><code>{expr}</code>"),
        "choices": [answer] + distract[:3],
        "answer": answer,
        "explanation": "<br>".join(lines),
    }


def main():
    rng = random.Random(20261217)
    plan = ([("eval", "prefix")] * 12 + [("eval", "postfix")] * 12 +
            [("convert", "prefix")] * 9 + [("convert", "postfix")] * 9 +
            [("to_infix", "prefix")] * 4 + [("to_infix", "postfix")] * 4)
    questions, seen = [], set()
    for kind, arg in plan:
        for _ in range(500):
            try:
                if kind == "eval":
                    q = make_evaluate(rng, arg)
                elif kind == "convert":
                    q = make_convert(rng, arg)
                else:
                    q = make_to_infix(rng, arg)
            except AssertionError:
                continue
            if q["prompt"] in seen:
                continue
            seen.add(q["prompt"])
            questions.append({"id": len(questions) + 1, **q})
            break
        else:
            raise RuntimeError(f"could not make {kind} {arg}")
    assert len(questions) == 50
    out = Path(__file__).resolve().parent.parent / "data" / "prefix-infix-postfix.json"
    out.write_text(json.dumps(questions, indent=2) + "\n")
    from collections import Counter
    print("questions:", len(questions))
    print(Counter(q["skill"] for q in questions))
    for q in questions:
        print(q["id"], q["skill"], "| answer:", q["answer"], "| choices:", q["choices"])


if __name__ == "__main__":
    main()
