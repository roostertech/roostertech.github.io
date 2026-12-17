#!/usr/bin/env python3
"""Independent verification for ACSL Junior Contest 2 topics.

Every answer is recomputed from the printed prompt text with parsers
written separately from the generators:
- Prefix/Infix/Postfix: stack evaluation and precedence-climbing infix
  parsing.
- Bit-String Flicking: recursive-descent parser (NOT/shifts > AND >
  XOR > OR) evaluated with integer bit operations.
- Looping: the printed pseudocode program is parsed and re-executed.
Plus structural checks on all three files.
"""
import html
import json
import re
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OPS = "+-*/^"


def structural(questions, name):
    assert len(questions) == 50, name
    prompts = [q["prompt"] for q in questions]
    assert len(set(prompts)) == 50, f"{name}: duplicate prompts"
    for q in questions:
        assert len(q["choices"]) == 4 and len(set(q["choices"])) == 4, q
        assert q["answer"] in q["choices"], q
        assert q["explanation"].strip(), q
        assert "<" not in re.sub(r"</?[a-z]+[^>]*>", "", q["prompt"]), \
            f"{name} #{q['id']}: unescaped < in prompt"


def code_of(prompt):
    m = re.search(r"<code>(.*?)</code>", prompt, re.S)
    assert m, prompt
    return html.unescape(m.group(1)).strip()


# --------------------------------------------------------------- notation
def apply_op(op, a, b):
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "/":
        return a / b
    if op == "^":
        return a ** int(b)
    raise ValueError(op)


def eval_prefix(expr):
    stack = []
    for ch in reversed(expr):
        if ch in OPS:
            a, b = stack.pop(), stack.pop()
            stack.append(apply_op(ch, a, b))
        else:
            stack.append(Fraction(int(ch)))
    assert len(stack) == 1
    return stack[0]


def eval_postfix(expr):
    stack = []
    for ch in expr:
        if ch in OPS:
            b, a = stack.pop(), stack.pop()
            stack.append(apply_op(ch, a, b))
        else:
            stack.append(Fraction(int(ch)))
    assert len(stack) == 1
    return stack[0]


# infix parsing via precedence climbing -> nested tuples
PREC = {"+": 1, "-": 1, "*": 2, "/": 2, "^": 3}


def tokenize_infix(text):
    return re.findall(r"[A-Za-z0-9]|[+\-*/^()]", text)


def parse_infix(text):
    tokens = tokenize_infix(text)
    pos = [0]

    def peek():
        return tokens[pos[0]] if pos[0] < len(tokens) else None

    def parse_expr(min_prec):
        left = parse_atom()
        while peek() in PREC and PREC[peek()] >= min_prec:
            op = peek()
            pos[0] += 1
            next_min = PREC[op] if op == "^" else PREC[op] + 1
            right = parse_expr(next_min)
            left = (op, left, right)
        return left

    def parse_atom():
        tok = peek()
        pos[0] += 1
        if tok == "(":
            node = parse_expr(1)
            assert peek() == ")", text
            pos[0] += 1
            return node
        assert tok is not None and tok.isalnum(), text
        return tok

    tree = parse_expr(1)
    assert pos[0] == len(tokens), text
    return tree


def tree_prefix(tree):
    if isinstance(tree, str):
        return tree
    return tree[0] + tree_prefix(tree[1]) + tree_prefix(tree[2])


def tree_postfix(tree):
    if isinstance(tree, str):
        return tree
    return tree_postfix(tree[1]) + tree_postfix(tree[2]) + tree[0]


def tree_infix_full(tree):
    if isinstance(tree, str):
        return tree
    return f"({tree_infix_full(tree[1])} {tree[0]} {tree_infix_full(tree[2])})"


def parse_notation(expr, notation):
    """Parse prefix/postfix string into a tree."""
    if notation == "prefix":
        pos = [0]

        def rec():
            ch = expr[pos[0]]
            pos[0] += 1
            if ch in OPS:
                return (ch, rec(), rec())
            return ch

        tree = rec()
        assert pos[0] == len(expr)
        return tree
    stack = []
    for ch in expr:
        if ch in OPS:
            b, a = stack.pop(), stack.pop()
            stack.append((ch, a, b))
        else:
            stack.append(ch)
    assert len(stack) == 1
    return stack[0]


def verify_notation(questions):
    for q in questions:
        expr = code_of(q["prompt"])
        prompt = q["prompt"]
        if "Evaluate the following prefix" in prompt:
            value = eval_prefix(expr)
            expected = str(int(value))
        elif "Evaluate the following postfix" in prompt:
            value = eval_postfix(expr)
            expected = str(int(value))
        elif "infix expression to prefix" in prompt:
            expected = tree_prefix(parse_infix(expr))
        elif "infix expression to postfix" in prompt:
            expected = tree_postfix(parse_infix(expr))
        elif "prefix expression to infix" in prompt:
            expected = tree_infix_full(parse_notation(expr, "prefix"))
        elif "postfix expression to infix" in prompt:
            expected = tree_infix_full(parse_notation(expr, "postfix"))
        else:
            raise AssertionError(prompt)
        assert expected == q["answer"], (q["id"], expr, expected, q["answer"])
    print("Prefix/Infix/Postfix: all 50 answers recomputed from prompts match.")


# --------------------------------------------------------------- bit strings
TOKEN_RE = re.compile(r"\s*(LSHIFT|RSHIFT|LCIRC|RCIRC|NOT|AND|XOR|OR|"
                      r"[01]{2,}|-\d+|\(|\))")


def tokenize_bits(text):
    tokens, pos = [], 0
    while pos < len(text):
        m = TOKEN_RE.match(text, pos)
        assert m, (text, pos)
        tokens.append(m.group(1))
        pos = m.end()
    return tokens


def eval_bit_expr(text):
    tokens = tokenize_bits(text)
    pos = [0]
    width = [len(next(t for t in tokens if re.fullmatch(r"[01]{2,}", t)))]

    def peek():
        return tokens[pos[0]] if pos[0] < len(tokens) else None

    def take(expected=None):
        tok = peek()
        if expected:
            assert tok == expected, (text, tok, expected)
        pos[0] += 1
        return tok

    def parse_or():
        value = parse_xor()
        while peek() == "OR":
            take()
            value = value | parse_xor()
        return value

    def parse_xor():
        value = parse_and()
        while peek() == "XOR":
            take()
            value = value ^ parse_and()
        return value

    def parse_and():
        value = parse_unary()
        while peek() == "AND":
            take()
            value = value & parse_unary()
        return value

    def parse_unary():
        tok = peek()
        if tok == "NOT":
            take()
            mask = (1 << width[0]) - 1
            return mask ^ parse_unary()
        if tok == "(" and pos[0] + 1 < len(tokens) and \
                tokens[pos[0] + 1] in ("LSHIFT", "RSHIFT", "LCIRC", "RCIRC"):
            take("(")
            kind = take()
            n = -int(take())  # token is like -2
            value = parse_or()
            take(")")
            w = width[0]
            mask = (1 << w) - 1
            n %= w
            if kind == "LSHIFT":
                return (value << n) & mask
            if kind == "RSHIFT":
                return value >> n
            if kind == "LCIRC":
                return ((value << n) | (value >> (w - n))) & mask if n else value
            return ((value >> n) | (value << (w - n))) & mask if n else value
        if tok == "(":
            take("(")
            value = parse_or()
            take(")")
            return value
        assert re.fullmatch(r"[01]{2,}", tok or ""), (text, tok)
        take()
        if width[0] is None:
            width[0] = len(tok)
        assert len(tok) == width[0], (text, tok)
        return int(tok, 2)

    value = parse_or()
    assert pos[0] == len(tokens), text
    return format(value, f"0{width[0]}b")


def verify_bits(questions):
    for q in questions:
        expr = code_of(q["prompt"])
        expected = eval_bit_expr(expr)
        assert expected == q["answer"], (q["id"], expr, expected, q["answer"])
        assert all(len(c) == len(expected) and set(c) <= {"0", "1"}
                   for c in q["choices"]), q["id"]
    print("Bit-String Flicking: all 50 answers recomputed from prompts match.")


# --------------------------------------------------------------- looping
def translate(text):
    text = text.replace("^", "**").replace("&&", " and ").replace("||", " or ")
    return text


def run_pseudocode(lines):
    env = {}
    output = [None]
    steps = [0]

    def ev(text):
        return eval(translate(text), {}, dict(env))

    def run_block(start, terminators):
        i = start
        while i < len(lines):
            line = lines[i].strip()
            if any(line == t or line.startswith(t + " ") for t in terminators):
                return i
            steps[0] += 1
            assert steps[0] < 100000, "runaway program"
            if line.startswith("for "):
                m = re.match(r"for (\w+) = (-?\d+) to (-?\d+)(?: step (-?\d+))?$",
                             line)
                assert m, line
                var_name, lo, hi = m.group(1), int(m.group(2)), int(m.group(3))
                step = int(m.group(4)) if m.group(4) else 1
                body_start = i + 1
                # find matching next, accounting for nesting
                depth, j = 1, body_start
                while depth:
                    inner = lines[j].strip()
                    if inner.startswith("for "):
                        depth += 1
                    elif inner.startswith("next "):
                        depth -= 1
                    j += 1
                env[var_name] = Fraction(lo)
                while (env[var_name] <= hi) if step > 0 else (env[var_name] >= hi):
                    run_block(body_start, ["next"])
                    env[var_name] += step
                i = j
            elif line.startswith("while "):
                cond = line[len("while "):]
                body_start = i + 1
                depth, j = 1, body_start
                while depth:
                    inner = lines[j].strip()
                    if inner.startswith("while "):
                        depth += 1
                    elif inner == "end while":
                        depth -= 1
                    j += 1
                while ev(cond):
                    run_block(body_start, ["end while"])
                    steps[0] += 1
                    assert steps[0] < 100000, "runaway program"
                i = j
            elif line.startswith("if "):
                m = re.match(r"if (.+) then (.+)$", line)
                assert m, line
                if ev(m.group(1)):
                    run_block_lines([m.group(2)])
                i += 1
            elif line.startswith("output "):
                output[0] = ev(line[len("output "):])
                i += 1
            else:
                m = re.match(r"(\w+) = (.+)$", line)
                assert m, line
                env[m.group(1)] = Fraction(ev(m.group(2)))
                i += 1
        return i

    def run_block_lines(single):
        nonlocal lines
        saved = lines
        lines = single
        try:
            run_block(0, [])
        finally:
            lines = saved

    run_block(0, [])
    return env, output[0]


def verify_looping(questions):
    for q in questions:
        m = re.search(r'<pre class="program">(.*?)</pre>', q["prompt"], re.S)
        assert m, q["id"]
        lines = html.unescape(m.group(1)).split("\n")
        env, output = run_pseudocode(lines)
        ask = re.search(r"final value of (\w+)", q["prompt"])
        value = env[ask.group(1)] if ask else output
        assert value is not None and Fraction(value).denominator == 1, q["id"]
        assert str(int(value)) == q["answer"], (q["id"], value, q["answer"])
    print("Looping: all 50 programs re-interpreted from prompt text; keys match.")


def main():
    for slug, verifier in [("prefix-infix-postfix", verify_notation),
                           ("bit-string-flicking", verify_bits),
                           ("wdtpd-looping", verify_looping)]:
        questions = json.loads((ROOT / "data" / f"{slug}.json").read_text())
        structural(questions, slug)
        verifier(questions)


if __name__ == "__main__":
    main()
