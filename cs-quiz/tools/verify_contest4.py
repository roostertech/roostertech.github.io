#!/usr/bin/env python3
"""Independent verification for ACSL Junior Contest 4 topics.

Graph Theory: edges are recovered from the SVG diagram geometry
(vertex circles, arrow lines) and every answer recomputed.
Digital Electronics: the circuit is reconstructed from gate/wire
connectivity in the SVG; Boolean expressions in prompts/choices are
parsed and truth-tabled. The key must be equivalent to the circuit and
every distractor must not be.
Strings: the printed pseudocode program is transpiled and re-run.
"""
import html
import itertools
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LETTERS = "ABCDEF"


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


def prompt_text(q):
    return html.unescape(re.sub(r"<[^>]+>", " ", q["prompt"]))


# --------------------------------------------------------------- graph theory
def parse_graph_svg(prompt):
    circles = re.findall(r'<circle cx="([\d.]+)" cy="([\d.]+)"', prompt)
    labels = re.findall(r'<text[^>]*>([A-F])</text>', prompt)
    assert len(circles) == len(labels) and circles, "graph vertices"
    pos = {label: (float(x), float(y))
           for label, (x, y) in zip(labels, circles)}

    def nearest(x, y):
        return min(pos, key=lambda v: math.hypot(pos[v][0] - x, pos[v][1] - y))

    edges = []
    for x1, y1, x2, y2 in re.findall(
            r'<line x1="([\d.]+)" y1="([\d.]+)" x2="([\d.]+)" y2="([\d.]+)"',
            prompt):
        a = nearest(float(x1), float(y1))
        b = nearest(float(x2), float(y2))
        assert a != b
        edges.append((a, b))
    assert len(edges) == len(set(edges)), "duplicate edges parsed"
    return labels, edges


def parse_matrix(prompt):
    rows = re.findall(r"<tr>(.*?)</tr>", prompt, re.S)
    matrix = []
    for row in rows[1:]:
        cells = re.findall(r"<td>(\d)</td>", row)
        matrix.append([int(c) for c in cells])
    n = len(matrix)
    edges = [(LETTERS[i], LETTERS[j]) for i in range(n) for j in range(n)
             if matrix[i][j]]
    return [LETTERS[i] for i in range(n)], edges, matrix


def count_cycles(vertices, edges, start=None):
    adj = {v: [b for a, b in edges if a == v] for v in vertices}
    found = set()

    def dfs(origin, node, path):
        for nxt in adj[node]:
            if nxt == origin and len(path) >= 2:
                # Canonical form: rotate so smallest vertex is first.
                cyc = path[:]
                k = cyc.index(min(cyc))
                found.add(tuple(cyc[k:] + cyc[:k]))
            elif nxt not in path:
                dfs(origin, nxt, path + [nxt])

    for v in ([start] if start else vertices):
        dfs(v, v, [v])
    if start:
        return len([c for c in found if start in c])
    return len(found)


def count_paths(vertices, edges, length, src=None, dst=None):
    adj = {v: [b for a, b in edges if a == v] for v in vertices}
    total = 0
    reached = set()

    def walk(node, depth, origin):
        nonlocal total
        if depth == length:
            if dst is None or node == dst:
                total += 1
                reached.add((origin, node))
            return
        for nxt in adj[node]:
            walk(nxt, depth + 1, origin)

    for v in ([src] if src else vertices):
        walk(v, 0, v)
    return total, reached


def verify_graph(questions):
    for q in questions:
        text = prompt_text(q)
        if "<svg" in q["prompt"]:
            vertices, edges = parse_graph_svg(q["prompt"])
            matrix = None
        else:
            vertices, edges, matrix = parse_matrix(q["prompt"])
        n = len(vertices)
        if "How many 1s are in the adjacency matrix" in text:
            expected = len(edges)
        elif "How many cycles are there from vertex A" in text:
            expected = count_cycles(vertices, edges, "A")
        elif "How many cycles are there" in text:
            expected = count_cycles(vertices, edges)
        elif "do not have a path of length 2" in text:
            _, reached = count_paths(vertices, edges, 2)
            expected = n * n - len(reached)
        elif "How many paths of length 2" in text:
            expected, _ = count_paths(vertices, edges, 2)
        elif m := re.search(r"paths of length 3 are there from ([A-F]) to ([A-F])", text):
            expected, _ = count_paths(vertices, edges, 3, m.group(1), m.group(2))
        elif m := re.search(r"out-degree minus\s+in-degree", text):
            v = re.search(r"For vertex ([A-F])", text).group(1)
            expected = (sum(1 for a, _ in edges if a == v)
                        - sum(1 for _, b in edges if b == v))
        elif m := re.search(r"(out|in)-degree of vertex ([A-F])", text):
            v = m.group(2)
            expected = (sum(1 for a, _ in edges if a == v) if m.group(1) == "out"
                        else sum(1 for _, b in edges if b == v))
        elif "How many edges does the graph have" in text:
            expected = len(edges)
        elif m := re.search(r"edge from ([A-F]) to ([A-F])", text):
            expected = 1 if (m.group(1), m.group(2)) in edges else 0
        else:
            raise AssertionError(f"unrecognized graph question #{q['id']}: {text[:120]}")
        assert str(expected) == q["answer"], (q["id"], expected, q["answer"])
    print("Graph Theory: all 50 answers recomputed from the printed "
          "diagrams/matrices; keys match.")


# --------------------------------------------------------------- digital
def parse_circuit(prompt):
    """Reconstruct the gate tree from SVG connectivity."""
    terminals = []  # (point, var)
    for x, y, var in re.findall(
            r'<text class="terminal" x="([\d.]+)" y="([\d.]+)"[^>]*>([A-D])</text>',
            prompt):
        terminals.append(((30.0, float(y) - 5), var))
    gates = []
    for kind, in_attr, out_attr in re.findall(
            r'data-gate="(\w+)" data-in="([^"]+)" data-out="([^"]+)"', prompt):
        in_ports = [tuple(float(c) for c in p.split(","))
                    for p in in_attr.split(";")]
        out_port = tuple(float(c) for c in out_attr.split(","))
        gates.append({"kind": kind, "in": in_ports, "out": out_port})
    wires = []
    for points in re.findall(r'<polyline points="([^"]+)"', prompt):
        pts = [tuple(float(c) for c in p.split(",")) for p in points.split()]
        wires.append((pts[0], pts[-1]))
    assert gates and terminals and wires

    # Union-find over connection points (wire endpoints).
    parent = {}

    def find(p):
        parent.setdefault(p, p)
        while parent[p] != p:
            parent[p] = parent[parent[p]]
            p = parent[p]
        return p

    def union(a, b):
        parent[find(a)] = find(b)

    def key(p):
        return (round(p[0], 1), round(p[1], 1))

    for a, b in wires:
        union(key(a), key(b))

    sources = {}  # component -> expression tree
    for point, var in terminals:
        sources[find(key(point))] = ("var", var)
    gate_by_out = {find(key(g["out"])): g for g in gates}

    def expr_of(component, seen):
        if component in sources:
            return sources[component]
        gate = gate_by_out[component]
        assert id(gate) not in seen, "circuit loop"
        seen = seen | {id(gate)}
        inputs = [expr_of(find(key(p)), seen) for p in gate["in"]]
        if gate["kind"] == "not":
            return ("not", inputs[0])
        return (gate["kind"], inputs[0], inputs[1])

    # Root gate: its output does not feed another gate input.
    fed = {find(key(p)) for g in gates for p in g["in"]}
    roots = [g for g in gates if find(key(g["out"])) not in fed]
    assert len(roots) == 1, f"{len(roots)} root gates"
    return expr_of(find(key(roots[0]["out"])), set())


def tokenize_expr(html_text):
    text = html_text
    text = text.replace('<span style="text-decoration:overline">', "NOT(")
    text = text.replace("</span>", ")")
    text = html.unescape(re.sub(r"<[^>]+>", "", text))
    tokens = re.findall(r"NOT|⊕|\+|\(|\)|[A-D]|[01]", text)
    return tokens


class ExprParser:
    def __init__(self, tokens):
        self.tokens, self.i = tokens, 0

    def peek(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else None

    def next(self):
        tok = self.peek()
        self.i += 1
        return tok

    def parse(self):
        expr = self.parse_or()
        assert self.i == len(self.tokens), self.tokens
        return expr

    def parse_or(self):
        expr = self.parse_xor()
        while self.peek() == "+":
            self.next()
            expr = ("or", expr, self.parse_xor())
        return expr

    def parse_xor(self):
        expr = self.parse_and()
        while self.peek() == "⊕":
            self.next()
            expr = ("xor", expr, self.parse_and())
        return expr

    def parse_and(self):
        expr = self.parse_factor()
        while self.peek() in ("NOT", "(", "A", "B", "C", "D"):
            expr = ("and", expr, self.parse_factor())
        return expr

    def parse_factor(self):
        tok = self.next()
        if tok == "NOT":
            assert self.next() == "("
            inner = self.parse_or()
            assert self.next() == ")"
            return ("not", inner)
        if tok == "(":
            inner = self.parse_or()
            assert self.next() == ")"
            return inner
        if tok in ("0", "1"):
            return ("const", int(tok))
        assert tok in ("A", "B", "C", "D"), tok
        return ("var", tok)


def parse_expr_html(html_text):
    return ExprParser(tokenize_expr(html_text)).parse()


def eval_expr(e, env):
    kind = e[0]
    if kind == "var":
        return env[e[1]]
    if kind == "const":
        return bool(e[1])
    if kind == "not":
        return not eval_expr(e[1], env)
    a, b = eval_expr(e[1], env), eval_expr(e[2], env)
    return {"and": a and b, "or": a or b, "nand": not (a and b),
            "nor": not (a or b), "xor": a != b}[kind]


def expr_vars(e):
    if e[0] == "var":
        return {e[1]}
    if e[0] == "const":
        return set()
    if e[0] == "not":
        return expr_vars(e[1])
    return expr_vars(e[1]) | expr_vars(e[2])


def equivalent(e1, e2, vars_):
    return all(eval_expr(e1, dict(zip(vars_, bits))) ==
               eval_expr(e2, dict(zip(vars_, bits)))
               for bits in itertools.product([0, 1], repeat=len(vars_)))


def verify_digital(questions):
    for q in questions:
        text = prompt_text(q)
        if "<svg" in q["prompt"]:
            circuit = parse_circuit(q["prompt"])
            vars_ = sorted(expr_vars(circuit))
            # Ordered triples/quadruples imply the full variable set.
            if "quadruples" in text:
                vars_ = ["A", "B", "C", "D"]
            elif "triples" in text or "triple" in text:
                vars_ = ["A", "B", "C"]
            target = circuit
        else:
            # Expression is the tail of the prompt after the verb phrase.
            m = re.search(r"(?:Simplify the Boolean expression|expression) "
                          r"(.+?)(?: TRUE\?|\.)$", q["prompt"], re.S)
            assert m, q["prompt"]
            target = parse_expr_html(m.group(1))
            vars_ = ["A", "B", "C"]
        if "How many ordered" in text:
            want = 1 if " TRUE" in text else 0
            expected = sum(
                1 for bits in itertools.product([0, 1], repeat=len(vars_))
                if eval_expr(target, dict(zip(vars_, bits))) == bool(want))
            assert str(expected) == q["answer"], (q["id"], expected, q["answer"])
        elif "Which ordered triple" in text:
            results = {}
            for choice in q["choices"]:
                env = {v: int(b) for v, b in
                       re.findall(r"([A-D])=([01])", choice)}
                results[choice] = eval_expr(target, env)
            assert results[q["answer"]] == True, q["id"]
            assert sum(results.values()) == 1, (q["id"], results)
        else:  # translate / simplify: key equivalent, distractors not
            for choice in q["choices"]:
                choice_expr = parse_expr_html(choice)
                equiv = equivalent(choice_expr, target, vars_)
                if choice == q["answer"]:
                    assert equiv, (q["id"], "key not equivalent", choice)
                else:
                    assert not equiv, (q["id"], "distractor equivalent", choice)
    print("Digital Electronics: all 50 circuits/expressions re-evaluated; "
          "keys equivalent and distractors non-equivalent where applicable.")


# --------------------------------------------------------------- strings
def transpile(lines):
    out, indent = [], 0
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if line.startswith("for "):
            m = re.match(r"for (\w+) = (.+) to (.+)$", line)
            assert m, line
            var, lo, hi = m.groups()
            out.append("    " * indent +
                       f"for {var} in range({translate(lo)}, "
                       f"{translate(hi)} + 1):")
            indent += 1
        elif line.startswith("next "):
            indent -= 1
        elif line.startswith("if ") and line.endswith(" then"):
            cond = line[3:-5]
            out.append("    " * indent + f"if {translate(cond)}:")
            indent += 1
        elif line == "else":
            out.append("    " * (indent - 1) + "else:")
        elif line == "end if":
            indent -= 1
        elif line.startswith("output "):
            out.append("    " * indent +
                       f"__output = {translate(line[7:])}")
        elif line.startswith("print "):
            out.append("    " * indent +
                       f"__output = {translate(line[6:])}")
        else:
            out.append("    " * indent + translate(line))
    assert indent == 0, "unbalanced blocks"
    return "\n".join(out)


def translate(text):
    text = text.replace("&&", " and ").replace("||", " or ")
    text = re.sub(r"\bval\(", "int(", text)
    # Integer division outside string literals (literals contain no /).
    text = text.replace(" / ", " // ")
    return text


def verify_strings(questions):
    for q in questions:
        m = re.search(r'<pre class="program">(.*?)</pre>', q["prompt"], re.S)
        assert m, q["id"]
        lines = html.unescape(m.group(1)).split("\n")
        code = transpile(lines)
        env = {"__output": None}
        exec(code, {"__builtins__": {"len": len, "int": int, "str": str,
                                     "range": range}}, env)
        output = env["__output"]
        text = prompt_text(q)
        if "final length" in text:
            expected = str(len(output))
        elif "unique letters" in text:
            expected = str(len(set(output)))
        else:
            expected = str(output)
        assert expected == q["answer"], (q["id"], expected, q["answer"], code)
    print("Strings: all 50 programs re-interpreted from prompt text; "
          "keys match.")


def main():
    for slug, verifier in [("graph-theory", verify_graph),
                           ("digital-electronics", verify_digital),
                           ("wdtpd-strings", verify_strings)]:
        questions = json.loads((ROOT / "data" / f"{slug}.json").read_text())
        structural(questions, slug)
        verifier(questions)


if __name__ == "__main__":
    main()
