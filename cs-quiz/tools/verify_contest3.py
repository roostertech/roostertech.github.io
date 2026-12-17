#!/usr/bin/env python3
"""Independent verification for ACSL Junior Contest 3 topics.

Every answer is recomputed from the printed prompt text with code paths
separate from the generators:
- Boolean Algebra: a recursive-descent parser for the printed notation
  (overbar = NOT, juxtaposition = AND, + = OR), checked by truth tables.
- Data Structures: BST rebuilt with recursive tuple insertion
  (greater-or-equal goes right), stack/queue ops re-simulated from the
  printed PUSH/POP list, traversals reconstructed from the sequences.
- Arrays: the printed pseudocode program is parsed and executed by a
  small interpreter, using the array values printed in the prompt.
"""
import html
import itertools
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def structural(questions, name):
    assert len(questions) == 50, name
    prompts = [q["prompt"] for q in questions]
    assert len(set(prompts)) == 50, f"{name}: duplicate prompts"
    for q in questions:
        assert len(q["choices"]) == 4 and len(set(q["choices"])) == 4, q
        assert q["answer"] in q["choices"], q
        assert q["explanation"].strip(), q
        for field in [q["prompt"], q["explanation"]] + q["choices"]:
            stripped = re.sub(r"</?[a-z]+[^>]*>", "", field)
            assert "<" not in stripped, \
                f"{name} #{q['id']}: unescaped < in {field[:80]}"


# --------------------------------------------------------------- Boolean
def boolean_tokens(fragment):
    text = fragment.replace('<span style="text-decoration:overline">', "¬")
    text = re.sub(r"</?[a-z]+[^>]*>", "", text)
    text = html.unescape(text)
    return re.findall(r"[ABC01+()¬]", text)


class BooleanParser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def parse(self):
        expr = self.parse_or()
        assert self.pos == len(self.tokens), self.tokens
        return expr

    def parse_or(self):
        expr = self.parse_and()
        while self.peek() == "+":
            self.pos += 1
            expr = ("or", expr, self.parse_and())
        return expr

    def parse_and(self):
        expr = self.parse_factor()
        while self.peek() in ("A", "B", "C", "0", "1", "(", "¬"):
            expr = ("and", expr, self.parse_factor())
        return expr

    def parse_factor(self):
        tok = self.peek()
        self.pos += 1
        if tok == "¬":
            return ("not", self.parse_factor())
        if tok == "(":
            expr = self.parse_or()
            assert self.peek() == ")"
            self.pos += 1
            return expr
        assert tok in ("A", "B", "C", "0", "1"), tok
        return ("var", tok) if tok.isalpha() else ("const", int(tok))


def parse_boolean(fragment):
    return BooleanParser(boolean_tokens(fragment)).parse()


def bool_eval(expr, env):
    kind = expr[0]
    if kind == "var":
        return env[expr[1]]
    if kind == "const":
        return expr[1]
    if kind == "not":
        return 1 - bool_eval(expr[1], env)
    if kind == "and":
        return bool_eval(expr[1], env) & bool_eval(expr[2], env)
    return bool_eval(expr[1], env) | bool_eval(expr[2], env)


def bool_equivalent(a, b):
    return all(bool_eval(a, dict(zip("ABC", bits))) ==
               bool_eval(b, dict(zip("ABC", bits)))
               for bits in itertools.product([0, 1], repeat=3))


def verify_boolean(questions):
    for q in questions:
        skill = q["skill"]
        if "simplify" in skill:
            expr = parse_boolean(q["prompt"].split("<br>", 1)[1])
            answer = parse_boolean(q["answer"])
            assert bool_equivalent(expr, answer), q["id"]
            for choice in q["choices"]:
                if choice != q["answer"]:
                    assert not bool_equivalent(expr, parse_boolean(choice)), \
                        (q["id"], choice)
            # every equality in the worked chain must hold
            for line in q["explanation"].split("<br>"):
                if " = " in line and "simplifies" not in line:
                    left, right = line.split(" = ", 1)
                    assert bool_equivalent(parse_boolean(left),
                                           parse_boolean(right)), (q["id"], line)
        elif "count TRUE" in skill:
            vars_ = ["A", "B", "C"] if "triples" in q["prompt"] else ["A", "B"]
            expr = parse_boolean(q["prompt"].split("<br>", 1)[1])
            count = sum(bool_eval(expr, dict(zip(vars_, bits)))
                        for bits in itertools.product([0, 1], repeat=len(vars_)))
            assert str(count) == q["answer"], (q["id"], count, q["answer"])
        elif "which assignment" in skill:
            expr = parse_boolean(q["prompt"].split("<br>", 1)[1])
            want = 1 if "TRUE" in q["prompt"] else 0
            hits = [bits for bits in itertools.product([0, 1], repeat=2)
                    if bool_eval(expr, dict(zip("AB", bits))) == want]
            assert len(hits) == 1, q["id"]
            assert q["answer"] == f"({hits[0][0]}, {hits[0][1]})", q["id"]
        elif "evaluate" in skill:
            env = {v: int(n) for v, n in
                   re.findall(r"([ABC]) = ([01])", q["prompt"])}
            values = {c: bool_eval(parse_boolean(c), env) for c in q["choices"]}
            assert values[q["answer"]] == 1, q["id"]
            assert sum(values.values()) == 1, (q["id"], values)
        elif "equivalent" in skill:
            fragment = q["prompt"].split("equivalent to ", 1)[1].rstrip("?")
            expr = parse_boolean(fragment)
            assert bool_equivalent(expr, parse_boolean(q["answer"])), q["id"]
            for choice in q["choices"]:
                if choice != q["answer"]:
                    assert not bool_equivalent(expr, parse_boolean(choice)), \
                        (q["id"], choice)
        else:
            raise AssertionError(skill)
    print("Boolean Algebra: all 50 answers re-verified by parsing the "
          "printed expressions and checking truth tables.")


# --------------------------------------------------------------- Data Structures
# BST as nested tuples (value, left, right); equal goes right.
def bst_insert(tree, ch):
    if tree is None:
        return (ch, None, None)
    value, left, right = tree
    if ch < value:
        return (value, bst_insert(left, ch), right)
    return (value, left, bst_insert(right, ch))


def bst_build(word):
    tree = None
    for ch in word:
        tree = bst_insert(tree, ch)
    return tree


def bst_nodes(tree, depth=1, parent=None):
    if tree is None:
        return []
    value, left, right = tree
    return ([(value, depth, parent, left, right)] +
            bst_nodes(left, depth + 1, value) +
            bst_nodes(right, depth + 1, value))


def bst_traversal(tree, kind):
    if tree is None:
        return ""
    value, left, right = tree
    if kind == "inorder":
        return bst_traversal(left, kind) + value + bst_traversal(right, kind)
    if kind == "preorder":
        return value + bst_traversal(left, kind) + bst_traversal(right, kind)
    return bst_traversal(left, kind) + bst_traversal(right, kind) + value


def rebuild_postorder(pre, ino):
    if not pre:
        return ""
    root = pre[0]
    split = ino.index(root)
    left_in, right_in = ino[:split], ino[split + 1:]
    left_pre = pre[1:1 + len(left_in)]
    right_pre = pre[1 + len(left_in):]
    return (rebuild_postorder(left_pre, left_in) +
            rebuild_postorder(right_pre, right_in) + root)


def verify_data_structures(questions):
    for q in questions:
        prompt = q["prompt"]
        text = re.sub(r"<[^>]+>", " ", prompt)
        text = re.sub(r"\s+", " ", html.unescape(text))
        if "PUSH" in prompt:
            ops = re.findall(r'PUSH\("([A-Z])"\)|x = POP\(\)',
                             html.unescape(prompt))
            # findall with alternation: rebuild op list in order
            op_list = []
            for m in re.finditer(r'PUSH\("([A-Z])"\)|x = POP\(\)',
                                 html.unescape(prompt)):
                op_list.append(("PUSH", m.group(1)) if m.group(1)
                               else ("POP", None))

            def simulate(discipline):
                container, popped = [], []
                for op, ch in op_list:
                    if op == "PUSH":
                        container.append(ch)
                    elif discipline == "stack":
                        popped.append(container.pop())
                    else:
                        popped.append(container.pop(0))
                return container, popped

            if "both a stack and a queue" in text:
                stack, _ = simulate("stack")
                queue, _ = simulate("queue")
                expected = (f'stack top = "{stack[-1]}", '
                            f'queue front = "{queue[0]}"')
            else:
                discipline = "queue" if "empty queue" in text else "stack"
                final, popped = simulate(discipline)
                if "popped next" in text:
                    expected = final[0] if discipline == "queue" else final[-1]
                elif "rear to the front" in text or "top to the bottom" in text:
                    expected = " ".join(reversed(final))
                elif "value of x after the last POP" in text:
                    expected = popped[-1]
                else:
                    raise AssertionError(text)
            assert expected == q["answer"], (q["id"], expected, q["answer"])
            continue
        if "A binary tree has preorder traversal" in text:
            pre, ino = re.findall(r"traversal ([A-Z]+)", text)
            if "root" in text:
                expected = pre[0]
            else:
                expected = rebuild_postorder(pre, ino)
            assert expected == q["answer"], (q["id"], expected, q["answer"])
            continue
        if "inserted into a binary search tree in the order" in text:
            word = re.search(r"order ([A-Z]+)", text).group(1)
            expected = bst_traversal(bst_build(word), "inorder")
            assert expected == q["answer"], (q["id"], expected, q["answer"])
            continue
        word = re.search(r"binary search tree for:\s*([A-Z]+)", text).group(1)
        tree = bst_build(word)
        all_nodes = bst_nodes(tree)
        if "depth (number of levels)" in text:
            expected = str(max(d for _, d, *_ in all_nodes))
        elif "leaf nodes" in text:
            expected = str(sum(1 for _, _, _, l, r in all_nodes
                               if l is None and r is None))
        elif "only one child" in text:
            expected = str(sum(1 for _, _, _, l, r in all_nodes
                               if (l is None) != (r is None)))
        elif "two children" in text:
            expected = str(sum(1 for _, _, _, l, r in all_nodes
                               if l is not None and r is not None))
        elif "at a depth of" in text:
            depth = int(re.search(r"depth of (\d+)", text).group(1))
            # left-to-right = inorder position among nodes at that depth:
            # collect via a left-to-right walk tagging inorder index
            tagged = []

            def walk(t, d):
                if t is None:
                    return
                walk(t[1], d + 1)
                tagged.append((t[0], d))
                walk(t[2], d + 1)
            walk(tree, 1)
            expected = " ".join(v for v, d in tagged if d == depth)
        elif "traversal of the binary search tree" in text:
            kind = re.search(r"(inorder|preorder|postorder) traversal",
                             text).group(1)
            expected = bst_traversal(tree, kind)
        elif "parent node" in text:
            letter = re.search(r"node containing ([A-Z]) sits", text).group(1)
            depth = int(re.search(r"at depth (\d+)", text).group(1))
            parents = {parent for v, d, parent, *_ in all_nodes
                       if v == letter and d == depth}
            assert len(parents) == 1, q["id"]
            expected = parents.pop()
        else:
            raise AssertionError(text)
        assert expected == q["answer"], (q["id"], expected, q["answer"])
    print("Data Structures: all 50 answers re-verified (BST rebuilt from "
          "the word, PUSH/POP sequences re-simulated, traversals "
          "reconstructed).")


# --------------------------------------------------------------- Arrays
class ArrayInterpreter:
    def __init__(self, arrays):
        self.arrays = arrays          # name -> {(i,): v} or {(i, j): v}
        self.env = {}
        self.output = None

    def eval_expr(self, expr):
        def getter(name):
            def get(*idx):
                return self.arrays[name][tuple(idx)]
            return get
        namespace = dict(self.env)
        for name in self.arrays:
            namespace[name] = getter(name)
        value = eval(expr, {}, namespace)
        return value

    def assign(self, target, expr):
        value = self.eval_expr(expr)
        if isinstance(value, float):
            assert value.is_integer(), (target, expr, value)
            value = int(value)
        m = re.match(r"(\w+)\((.+)\)$", target)
        if m:
            name = m.group(1)
            idx = tuple(self.eval_expr(part) for part in m.group(2).split(","))
            self.arrays.setdefault(name, {})[idx] = value
        else:
            self.env[target] = value

    def run(self, lines):
        self.execute(lines, 0, len(lines))

    def execute(self, lines, start, end):
        i = start
        while i < end:
            line = lines[i].strip()
            if not line:
                i += 1
                continue
            m = re.match(r"for (\w+) = (.+) to (.+)$", line)
            if m:
                var, lo, hi = m.group(1), self.eval_expr(m.group(2)), \
                    self.eval_expr(m.group(3))
                depth, j = 1, i + 1
                while j < end:
                    inner = lines[j].strip()
                    if inner.startswith("for "):
                        depth += 1
                    elif inner.startswith("next "):
                        depth -= 1
                        if depth == 0:
                            break
                    j += 1
                assert j < end, "missing next"
                for value in range(lo, hi + 1):
                    self.env[var] = value
                    self.execute(lines, i + 1, j)
                i = j + 1
                continue
            m = re.match(r"if (.+) then$", line)
            if m:
                depth, j, else_at = 1, i + 1, None
                while j < end:
                    inner = lines[j].strip()
                    if re.match(r"if .+ then$", inner):
                        depth += 1
                    elif inner == "end if":
                        depth -= 1
                        if depth == 0:
                            break
                    elif inner == "else" and depth == 1:
                        else_at = j
                    j += 1
                assert j < end, "missing end if"
                if self.eval_expr(m.group(1)):
                    self.execute(lines, i + 1, else_at if else_at else j)
                elif else_at:
                    self.execute(lines, else_at + 1, j)
                i = j + 1
                continue
            m = re.match(r"if (.+) then (.+)$", line)
            if m:
                if self.eval_expr(m.group(1)):
                    self.execute([m.group(2)], 0, 1)
                i += 1
                continue
            if line.startswith("output "):
                value = self.eval_expr(line[len("output "):])
                if isinstance(value, float):
                    assert value.is_integer()
                    value = int(value)
                self.output = value
                i += 1
                continue
            m = re.match(r"(\w+(?:\(.+\))?) = (.+)$", line)
            assert m, line
            self.assign(m.group(1), m.group(2))
            i += 1


def parse_prompt_arrays(prompt):
    arrays = {}
    # 1D table: header name(i), one value row
    m = re.search(r'<table class="trace"><tr>((?:<th>\w+\(\d+\)</th>)+)</tr>'
                  r'<tr>((?:<td>-?\d+</td>)+)</tr></table>', prompt)
    if m:
        headers = re.findall(r"<th>(\w+)\((\d+)\)</th>", m.group(1))
        values = [int(v) for v in re.findall(r"<td>(-?\d+)</td>", m.group(2))]
        name = headers[0][0]
        arrays[name] = {(int(i),): v for (_, i), v in zip(headers, values)}
        return arrays
    # 2D table: row headers + cells
    m = re.search(r'<table class="trace">(.*?)</table>', prompt, re.S)
    if m and "row 0" in m.group(1):
        name = re.search(r"array (\w+)", prompt).group(1)
        grid = {}
        for row_idx, row_html in re.findall(
                r"<tr><th>row (\d+)</th>((?:<td>-?\d+</td>)+)</tr>",
                m.group(1)):
            values = [int(v) for v in
                      re.findall(r"<td>(-?\d+)</td>", row_html)]
            for col_idx, v in enumerate(values):
                grid[(int(row_idx), col_idx)] = v
        arrays[name] = grid
        return arrays
    if "Fibonacci" in prompt:
        fib = [0, 1]
        while len(fib) < 16:
            fib.append(fib[-1] + fib[-2])
        arrays["a"] = {(i, j): fib[i * 4 + j]
                       for i in range(4) for j in range(4)}
        return arrays
    return arrays


def verify_arrays(questions):
    for q in questions:
        m = re.search(r'<pre class="program">(.*?)</pre>', q["prompt"], re.S)
        assert m, q["id"]
        lines = html.unescape(m.group(1)).split("\n")
        arrays = parse_prompt_arrays(q["prompt"])
        # array names used in the program but not given start empty
        for name in set(re.findall(r"\b(arr|val|num|a)\(", "\n".join(lines))):
            arrays.setdefault(name, {})
        interp = ArrayInterpreter(arrays)
        interp.run(lines)
        if "how many elements in the array are not zero" in q["prompt"]:
            expected = str(sum(1 for v in arrays["a"].values() if v != 0))
        else:
            assert interp.output is not None, q["id"]
            expected = str(interp.output)
        assert expected == q["answer"], (q["id"], expected, q["answer"])
    print("Arrays: all 50 printed programs re-interpreted from the prompt "
          "text; outputs match the keys.")


def main():
    for slug, verifier in [("boolean-algebra", verify_boolean),
                           ("data-structures", verify_data_structures),
                           ("wdtpd-arrays", verify_arrays)]:
        questions = json.loads((ROOT / "data" / f"{slug}.json").read_text())
        structural(questions, slug)
        verifier(questions)


if __name__ == "__main__":
    main()
