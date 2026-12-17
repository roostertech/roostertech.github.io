#!/usr/bin/env python3
"""Independent verification for Recursive Functions and Branching.

Branching: parse the printed BASIC program out of each prompt and run it
with a separate interpreter; the printed/final result must match the key.
Recursive: every equation in the worked solution is re-evaluated
arithmetically (substituting the values of the calls it references), and
the outermost value must match the key. Growth/sequence answers are
recomputed from the prompt numbers.
"""
import html
import json
import re
from fractions import Fraction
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
        assert "<" not in re.sub(r"</?[a-z]+[^>]*>", "", q["prompt"]), \
            f"{name} #{q['id']}: unescaped < in prompt"


# --------------------------------------------------------------- branching
def translate_expr(text):
    return text.replace("−", "-").replace("×", "*")


def translate_cond(text):
    text = translate_expr(text)
    text = text.replace("≥", ">=").replace("≤", "<=").replace("≠", "!=")
    text = re.sub(r"(?<![<>=!])=(?!=)", "==", text)
    text = re.sub(r"\bAND\b", "and", text)
    text = re.sub(r"\bOR\b", "or", text)
    return text


def run_program(lines):
    env = {}
    printed = None
    for line in lines:
        line = line.strip()
        if not line or line == "END":
            continue
        if line.startswith("IF "):
            m = re.match(r"IF (.+) THEN (.+) ELSE (.+)$", line)
            assert m, line
            cond, then_part, else_part = m.groups()
            taken = eval(translate_cond(cond), {}, dict(env))
            branch = then_part if taken else else_part
            if branch.startswith("PRINT"):
                assert branch.endswith(": END"), branch
                names = branch[len("PRINT "):-len(": END")].split(",")
                return env, [env[n.strip()] for n in names]
            for assign in branch.split(": "):
                var, expr = assign.split(" = ", 1)
                value = eval(translate_expr(expr), {}, dict(env))
                assert Fraction(value).denominator == 1, (line, value)
                env[var.strip()] = int(value)
        elif line.startswith("PRINT "):
            printed = eval(translate_expr(line[len("PRINT "):]), {}, dict(env))
            assert Fraction(printed).denominator == 1
            printed = int(printed)
        else:
            for assign in line.split(": "):
                var, expr = assign.split(" = ", 1)
                value = eval(translate_expr(expr), {}, dict(env))
                assert Fraction(value).denominator == 1, (line, value)
                env[var.strip()] = int(value)
    return env, printed


def verify_branching(questions):
    for q in questions:
        m = re.search(r'<pre class="program">(.*?)</pre>', q["prompt"], re.S)
        assert m, q["id"]
        lines = html.unescape(m.group(1)).split("\n")
        env, printed = run_program(lines)
        if isinstance(printed, list):
            names = [n.strip() for n in
                     re.search(r"PRINT ([A-E,]+): END", "\n".join(lines)).group(1).split(",")]
            expected = ", ".join(f"{n} = {v}" for n, v in zip(names, printed))
        elif printed is not None:
            expected = str(printed)
        else:
            expected = ", ".join(f"{v} = {env[v]}" for v in sorted(env))
        assert expected == q["answer"], (q["id"], expected, q["answer"])
    print("Branching: all 50 programs re-interpreted from prompt text; keys match.")


# --------------------------------------------------------------- recursive
def eval_rhs(rhs, call_values):
    """Evaluate an explanation RHS like 'f(17) + 2', '2f(7, 7) - 2',
    '(5)<sup>2</sup> - (5)', 'f([482/10]) + 7' given known call values."""
    text = html.unescape(rhs)
    text = text.replace("<sup>2</sup>", "**2").replace("\u2212", "-")
    text = text.replace("\u00d7", "*").replace("\u00b7", "*")
    text = re.sub(r"\[(-?\d+)/(\d+)\]", r"(\1//\2)", text)
    # implicit multiplication: 2(5), 2f(...), )( etc.
    text = re.sub(r"(\d)\(", r"\1*(", text)
    text = re.sub(r"(\d)f\(", r"\1*f(", text)
    text = re.sub(r"\)\(", ")*(", text)
    text = re.sub(r"\)(\d)", r")*\1", text)

    def f(*args):
        args = tuple(int(a) if float(a).is_integer() else a for a in args)
        key = "f(" + ", ".join(str(a) for a in args) + ")"
        assert key in call_values, f"unknown call {key} in {rhs}"
        return call_values[key]

    return eval(text, {}, {"f": f})


def verify_recursive(questions):
    checked = 0
    for q in questions:
        skill = q["skill"]
        if "growth" in skill:
            prompt = re.sub(r"<[^>]+>", "", q["prompt"])
            target = int(re.search(r"at least (\d+)", prompt).group(1))
            factor = 3 if "triples" in prompt else 2
            count, steps = 1, 0
            while count < target:
                count *= factor
                steps += 1
            if "amoeba" in prompt:
                expected = steps / 2
            elif "bacteria" in prompt:
                expected = steps * 3
            else:
                expected = steps
            assert float(q["answer"]) == expected, (q["id"], expected, q["answer"])
            checked += 1
            continue
        if "sequences" in skill:
            prompt = html.unescape(re.sub(r"<[^>]+>", "", q["prompt"]))
            f1 = int(re.search(r"f\(1\) = (\d+)", prompt).group(1))
            f2 = int(re.search(r"f\(2\) = (\d+)", prompt).group(1))
            n = int(re.search(r"Find f\((\d+)\)", prompt).group(1))
            mult = 2 if "2·f(n" in prompt else 1
            seq = [f1, f2]
            while len(seq) < n:
                seq.append(mult * seq[-1] + seq[-2])
            assert str(seq[n - 1]) == q["answer"], q["id"]
            checked += 1
            continue
        # Equation-by-equation check of the worked solution.
        expl = q["explanation"]
        call_values = {}
        equations = re.findall(r"(f\([^()]*\)) = ([^=]+?) = (-?\d+)(?:<br>|$|;)", expl)
        assert equations, q["id"]
        # Evaluate innermost-first: repeat until all resolve.
        pending = list(equations)
        for _ in range(len(equations) + 2):
            progress = False
            for eq in list(pending):
                call, rhs, value = eq
                try:
                    computed = eval_rhs(rhs.strip(), call_values)
                except AssertionError:
                    continue
                assert computed == int(value), (q["id"], eq, computed)
                call_values[call] = int(value)
                pending.remove(eq)
                progress = True
            if not pending:
                break
            assert progress, (q["id"], pending)
        assert not pending, (q["id"], pending)
        # The asked-for call must be present and equal the key, except the
        # triple-nested floor questions whose key is the last f(...) value.
        prompt_text = html.unescape(re.sub(r"<[^>]+>", " ", q["prompt"]))
        ask = re.search(r"Find (f\(.*?\))\.", prompt_text)
        if ask and ask.group(1) in call_values:
            assert str(call_values[ask.group(1)]) == q["answer"], q["id"]
        else:
            assert q["answer"] in {str(v) for v in call_values.values()}, q["id"]
            # and it must be the final substitution value in the explanation
            assert expl.rstrip().endswith(q["answer"] + ".") or \
                f"= {q['answer']}" in expl, q["id"]
        checked += 1
    print(f"Recursive Functions: all {checked} answers re-verified "
          "(equations re-evaluated / growth & sequences recomputed).")


def main():
    for slug, verifier in [("recursive-functions", verify_recursive),
                           ("branching", verify_branching)]:
        questions = json.loads((ROOT / "data" / f"{slug}.json").read_text())
        structural(questions, slug)
        verifier(questions)


if __name__ == "__main__":
    main()
