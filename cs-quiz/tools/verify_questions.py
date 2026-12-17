#!/usr/bin/env python3
"""Independently verify data/number-systems.json by re-parsing each prompt and
recomputing the correct answer, without reusing the generator's logic."""
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parent.parent
questions = json.loads((root / "data" / "number-systems.json").read_text())
BASE_NAME = {"binary": 2, "octal": 8, "decimal": 10, "hexadecimal": 16}


def parse_notation(html):
    """'2F<sub>16</sub>' -> (47, 16); plain '45' -> (45, 10)."""
    m = re.fullmatch(r"([0-9A-F]+)<sub>(\d+)</sub>", html.strip())
    if m:
        return int(m.group(1), int(m.group(2))), int(m.group(2))
    return int(html.strip()), 10


def strip(html):
    return re.sub(r"<[^>]+>", "", html).replace("&nbsp;", " ")


errors = []
for q in questions:
    prompt, answer, choices = q["prompt"], q["answer"], q["choices"]
    try:
        if len(choices) != 4 or len(set(choices)) != 4:
            raise ValueError("need 4 distinct choices")
        if answer not in choices:
            raise ValueError("answer not among choices")
        if not q["explanation"].strip():
            raise ValueError("empty explanation")

        m = re.match(r"Convert (.+?) to (binary|octal|decimal|hexadecimal)\.", prompt)
        if m:
            value, _ = parse_notation(m.group(1))
            ans_value, ans_base = parse_notation(answer)
            if ans_base != BASE_NAME[m.group(2)] or ans_value != value:
                raise ValueError(f"conversion mismatch: {value} vs {answer}")
            continue

        if ("largest" in prompt or "smallest" in prompt) and not prompt.startswith("Arrange"):
            vals = [parse_notation(c)[0] for c in choices]
            want = max(vals) if "largest" in prompt else min(vals)
            if vals.count(want) != 1 or parse_notation(answer)[0] != want:
                raise ValueError("largest/smallest mismatch")
            continue

        if "most 1's" in prompt:
            counts = [bin(parse_notation(c)[0]).count("1") for c in choices]
            if counts.count(max(counts)) != 1:
                raise ValueError("tie for most ones")
            if bin(parse_notation(answer)[0]).count("1") != max(counts):
                raise ValueError("most-ones mismatch")
            continue

        if prompt.startswith("Arrange"):
            cands = re.findall(r"([A-D])\) ([0-9A-F]+(?:<sub>\d+</sub>)?)", prompt)
            vals = {letter: parse_notation(n)[0] for letter, n in cands}
            want = "".join(sorted(vals, key=vals.get))
            if answer != want:
                raise ValueError(f"order mismatch: {answer} vs {want}")
            continue

        if "Solve for" in prompt:
            equation = prompt.split("<br>")[1]
            lhs, rhs = equation.split(" = ")
            total, _ = parse_notation(rhs)
            known = [t for t in lhs.split(" + ") if not t.startswith("X")]
            x_base = int(re.search(r"X<sub>(\d+)</sub>", lhs).group(1))
            want = total - sum(parse_notation(t)[0] for t in known)
            ans_value, ans_base = parse_notation(answer)
            if ans_base != x_base or ans_value != want:
                raise ValueError(f"solve-for-X mismatch: {want} vs {answer}")
            continue

        # Arithmetic: "Evaluate/Add ... in <base>:<br>expr"
        m = re.match(r".*? in (binary|octal|decimal|hexadecimal):<br>(.*)", prompt, re.S)
        if m:
            expr = m.group(2)
            total = 0
            for sign, term in re.findall(r"([+−-]?)\s*([0-9A-F]+(?:<sub>\d+</sub>)?)", expr):
                if not term:
                    continue
                v, _ = parse_notation(term)
                total += -v if sign in ("−", "-") else v
            ans_value, ans_base = parse_notation(answer)
            if ans_base != BASE_NAME[m.group(1)] or ans_value != total:
                raise ValueError(f"arithmetic mismatch: {total} vs {answer}")
            continue

        raise ValueError("unrecognized prompt shape: " + strip(prompt)[:80])
    except Exception as e:  # noqa: BLE001 - report every bad question
        errors.append(f"Q{q['id']}: {e}")

if errors:
    print("\n".join(errors))
    raise SystemExit(1)
print(f"All {len(questions)} questions verified: answers recomputed from prompts match.")
