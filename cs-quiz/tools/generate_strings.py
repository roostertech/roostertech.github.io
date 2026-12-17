#!/usr/bin/env python3
"""Generate ACSL Junior Contest 4 'What Does This Program Do? (Strings)'.

Programs are written in the pseudocode style of the sample papers
(slicing, for loops, if/then/else, val/str). Each template executes the
program in Python to get the answer; distractors come from executing
error variants (off-by-one slice, flipped comparison, append instead of
prepend). Explanations show the intermediate strings, sample style.
"""
import json
import random
from pathlib import Path

WORDS = ["HARTFORD", "INSURANCE", "CAPITAL",
         "HURRICANES", "OLDMANINTHEMOUNTAIN", "COMPUTERSCIENCE", "ALGORITHM",
         "PROGRAMMING", "BASKETBALL", "CHOCOLATE", "STRAWBERRY", "PINEAPPLE",
         "WATERMELON", "BUTTERFLY", "ADVENTURE", "MOUNTAINEER", "LIGHTHOUSE",
         "THUNDERSTORM", "SNOWFLAKES", "RAINBOWS", "KEYBOARD", "NOTEBOOK",
         "ELEPHANT", "GIRAFFES", "PENGUINS", "DOLPHINS", "OCTOPUS", "SEASHELL",
         "FIREWORKS", "BIRTHDAY", "HOLIDAYS", "VACATION", "JOURNEY", "MYSTERY",
         "TREASURE", "DIAMONDS", "SAPPHIRE", "EMERALD", "TOPAZGEM", "QUARTZ"]
LOWER = ["programming", "adventure", "butterfly", "chocolate", "strawberry",
         "pineapple", "watermelon", "lighthouse", "thunderstorm", "snowflakes",
         "elephant", "penguins", "dolphins", "fireworks", "birthday",
         "vacation", "mystery", "treasure", "diamonds", "sapphire"]


def esc(text):
    return text.replace("<", "&lt;").replace(">", "&gt;")


def program_html(lines):
    return '<pre class="program">' + esc("\n".join(lines)) + "</pre>"


def finish(rng, skill, ask, lines, answer, variant_answers, explanation):
    choices = [str(answer)]
    for v in variant_answers:
        v = str(v)
        if v not in choices and v != "":
            choices.append(v)
        if len(choices) == 4:
            break
    if len(choices) < 4:
        return None
    return {"skill": skill,
            "prompt": f"{ask}<br>{program_html(lines)}",
            "choices": choices, "answer": choices[0],
            "explanation": explanation}


def ask_transform(rng, output, variants, noun="output"):
    """Choose ask type: the output itself, its length, or unique letters."""
    kind = rng.choice(["output", "output", "output", "length", "unique"])
    if kind == "length":
        return (f"What is the final length of the {noun}?",
                len(output), [len(v) for v in variants])
    if kind == "unique":
        return (f"How many unique letters are in the {noun}?",
                len(set(output)), [len(set(v)) for v in variants])
    return ("What will be the output for the following program?",
            output, variants)


# --------------------------------------------------------------- templates
def t_slice(rng):
    w1, w2 = rng.sample(WORDS, 2)
    s = w1 + w2
    a = len(w1) + rng.randint(1, 3)
    b = len(w1)
    c = b + rng.randint(3, len(w2))
    lines = [f's = "{s}"', f"ans1 = s[{a}:]", f"ans2 = s[{b}:{c}]",
             f"ans3 = s[:{b}]", "output ans2 + ans1 + ans3"]
    out = s[b:c] + s[a:] + s[:b]
    variants = [s[a:] + s[b:c] + s[:b], s[b:c + 1] + s[a:] + s[:b],
                s[b:c] + s[a + 1:] + s[:b], s[b:c] + s[a:] + s[:b - 1],
                s[b - 1:c] + s[a:] + s[:b]]
    expl = (f'ans1 = s[{a}:] = "{s[a:]}", ans2 = s[{b}:{c}] = "{s[b:c]}", '
            f'ans3 = s[:{b}] = "{s[:b]}". Joining ans2 + ans1 + ans3 '
            f'gives "{out}".')
    return finish(rng, "Strings — slicing",
                  "What will be the output for the following program?",
                  lines, out, variants, expl)


def t_filter_threshold(rng):
    s = rng.choice(WORDS) + rng.choice(WORDS)
    lo = rng.choice("FGHJK")
    hi = rng.choice("PQRST")
    lines = [f's = "{s}"', 'b = ""', 'c = ""',
             "for x = 0 to len(s) - 1",
             f'    if s[x] <= "{lo}" then',
             "        b = b + s[x]",
             "    end if",
             f'    if s[x] >= "{hi}" then',
             "        c = c + s[x]",
             "    end if",
             "next x", "output b + c"]
    b = "".join(ch for ch in s if ch <= lo)
    c = "".join(ch for ch in s if ch >= hi)
    out = b + c
    variants = [c + b,
                "".join(ch for ch in s if ch < lo) + c,
                b + "".join(ch for ch in s if ch > hi),
                "".join(ch for ch in s if ch <= lo or ch >= hi)]
    ask, answer, var_answers = ask_transform(rng, out, variants)
    expl = (f'The loop collects letters up to "{lo}" into b = "{b}" and '
            f'letters from "{hi}" on into c = "{c}", so the output is '
            f'b + c = "{out}".')
    if ask.startswith("What is the final length"):
        expl += f' Its length is {len(out)}.'
    elif ask.startswith("How many unique"):
        expl += f' It has {len(set(out))} unique letters.'
    return finish(rng, "Strings — filtering letters", ask, lines, answer,
                  var_answers, expl)


def t_filter_range(rng):
    s = rng.choice(WORDS) + rng.choice(WORDS)
    lo, hi = rng.choice([("E", "N"), ("C", "M"), ("G", "S"), ("D", "P")])
    lines = [f's = "{s}"', 'ans = ""',
             "for x = 0 to len(s) - 1",
             f'    if s[x] >= "{lo}" && s[x] <= "{hi}" then',
             "        ans = ans + s[x]",
             "    end if",
             "next x", "output ans"]
    out = "".join(ch for ch in s if lo <= ch <= hi)
    variants = ["".join(ch for ch in s if lo < ch < hi),
                "".join(ch for ch in s if not (lo <= ch <= hi)),
                "".join(ch for ch in s if ch <= hi),
                "".join(ch for ch in s if ch >= lo)]
    if len(out) < 4:
        return None
    ask, answer, var_answers = ask_transform(rng, out, variants)
    expl = (f'Only letters from "{lo}" to "{hi}" are kept, in order: '
            f'"{out}".')
    if ask.startswith("What is the final length"):
        expl += f' Its length is {len(out)}.'
    elif ask.startswith("How many unique"):
        expl += f' It has {len(set(out))} unique letters.'
    return finish(rng, "Strings — filtering letters", ask, lines, answer,
                  var_answers, expl)


def t_digit_transform(rng):
    s = "".join(rng.choice("0123456789") for _ in range(rng.randint(10, 14)))
    threshold = rng.choice([4, 5, 6])
    prepend = rng.random() < 0.6
    build = "ans = str(v) + ans" if prepend else "ans = ans + str(v)"

    def run(thr, pre, double=True):
        ans = ""
        for ch in s:
            v = int(ch)
            if v < thr:
                v = v * 2 if double else v + 2
            else:
                v = v // 2
            ans = str(v) + ans if pre else ans + str(v)
        return ans

    lines = [f's = "{s}"', 'ans = ""',
             "for x = 0 to len(s) - 1",
             "    v = val(s[x])",
             f"    if v < {threshold} then",
             "        v = v * 2",
             "    else",
             "        v = int(v / 2)",
             "    end if",
             f"    {build}",
             "next x", "output ans"]
    out = run(threshold, prepend)
    variants = [run(threshold, not prepend), run(threshold + 1, prepend),
                run(threshold, prepend, double=False),
                run(threshold - 1, prepend)]
    where = "prepended (so the order reverses)" if prepend else "appended"
    expl = (f"Each digit below {threshold} is doubled; each digit "
            f"{threshold} or more is halved with integer division. The "
            f'results are {where} to ans, giving "{out}".')
    return finish(rng, "Strings — digit transformation",
                  "What will be the output for the following program?",
                  lines, out, variants, expl)


def t_mirror(rng):
    s = rng.choice(LOWER)
    if len(s) % 2:
        s = s + rng.choice("abcdefghijklmnopqrstuvwxyz")
    smaller = rng.random() < 0.6
    cmp_op = "<" if smaller else ">"
    lines = [f's = "{s}"', 'ans = ""',
             "for x = 0 to len(s) / 2 - 1",
             "    y = len(s) - x - 1",
             f"    if s[x] {cmp_op} s[y] then",
             "        ans = ans + s[x]",
             "    else",
             "        ans = ans + s[y]",
             "    end if",
             "next x", "output ans"]

    def run(pick_smaller, full=False):
        ans = ""
        n = len(s) if full else len(s) // 2
        for x in range(n):
            y = len(s) - x - 1
            take_x = s[x] < s[y] if pick_smaller else s[x] > s[y]
            ans += s[x] if take_x else s[y]
        return ans

    out = run(smaller)
    variants = [run(not smaller), run(smaller, full=True),
                s[:len(s) // 2], s[len(s) // 2:][::-1]]
    which = "smaller" if smaller else "larger"
    pairs = ", ".join(f"({s[x]},{s[len(s) - x - 1]})"
                      for x in range(len(s) // 2))
    expl = (f"The loop pairs the first half with the reversed second half: "
            f'{pairs}. Taking the {which} letter of each pair gives "{out}".')
    return finish(rng, "Strings — mirror comparison",
                  "What will be the output for the following program?",
                  lines, out, variants, expl)


def t_unique_once(rng):
    s = rng.choice(WORDS) + rng.choice(WORDS)
    lines = [f's = "{s}"', 'c = ""',
             "for x = 0 to len(s) - 1",
             "    b = 0",
             "    for y = 0 to len(s) - 1",
             "        if s[x] == s[y] && x != y then",
             "            b = b + 1",
             "        end if",
             "    next y",
             "    if b == 0 then",
             "        c = c + s[x]",
             "    end if",
             "next x", "output c"]
    out = "".join(ch for ch in s if s.count(ch) == 1)
    if len(out) < 2:
        return None
    seen = []
    for ch in s:
        if ch not in seen:
            seen.append(ch)
    variants = ["".join(seen),
                "".join(sorted(set(s))),
                out[::-1],
                "".join(ch for ch in s if s.count(ch) <= 2)]
    ask, answer, var_answers = ask_transform(rng, out, variants)
    expl = (f"The inner loop counts how many other positions hold the same "
            f'letter. Only letters occurring exactly once are kept: "{out}".')
    if ask.startswith("What is the final length"):
        expl += f' Its length is {len(out)}.'
    elif ask.startswith("How many unique"):
        expl += f' It has {len(set(out))} unique letters.'
    return finish(rng, "Strings — unique letters", ask, lines, answer,
                  var_answers, expl)


def t_two_stage(rng):
    s = rng.choice(WORDS) + rng.choice(WORDS)
    cut = rng.choice("LMNOP")
    drop = rng.sample("AEIOU", 2)
    cond = " && ".join(f'b[x] != "{d}"' for d in drop)
    lines = [f's = "{s}"', 'b = ""', 'c = ""',
             "for x = 0 to len(s) - 1",
             f'    if s[x] < "{cut}" then',
             "        b = b + s[x]",
             "    end if",
             "next x",
             "for x = 0 to len(b) - 1",
             f"    if {cond} then",
             "        c = c + b[x]",
             "    end if",
             "next x", "output c"]
    b = "".join(ch for ch in s if ch < cut)
    out = "".join(ch for ch in b if ch not in drop)
    if len(out) < 4:
        return None
    variants = [b,
                "".join(ch for ch in s if ch < cut and ch not in "AEIOU"),
                "".join(ch for ch in s if ch >= cut and ch not in drop),
                "".join(ch for ch in s if ch <= cut and ch not in drop)]
    ask, answer, var_answers = ask_transform(rng, out, variants)
    expl = (f'First b collects letters before "{cut}": b = "{b}". Then '
            f'{" and ".join(drop)} are removed from b, leaving c = "{out}".')
    if ask.startswith("What is the final length"):
        expl += f' Its length is {len(out)}.'
    elif ask.startswith("How many unique"):
        expl += f' It has {len(set(out))} unique letters.'
    return finish(rng, "Strings — multi-stage filtering", ask, lines, answer,
                  var_answers, expl)


def t_interleave(rng):
    s = rng.choice(WORDS) + rng.choice(WORDS)
    lo, hi = rng.choice([("H", "P"), ("G", "Q"), ("J", "R")])
    lines = [f's = "{s}"', 'b = ""', 'c = ""', 'f = ""',
             "for x = 0 to len(s) - 1",
             f'    if s[x] <= "{lo}" then',
             "        b = b + s[x]",
             "    end if",
             f'    if s[x] >= "{hi}" then',
             "        c = c + s[x]",
             "    end if",
             "next x",
             "if len(b) <= len(c) then",
             "    for x = 0 to len(b) - 1",
             "        f = f + b[x] + c[x]",
             "    next x",
             "else",
             "    for x = 0 to len(c) - 1",
             "        f = f + b[x] + c[x]",
             "    next x",
             "end if", "output f"]
    b = "".join(ch for ch in s if ch <= lo)
    c = "".join(ch for ch in s if ch >= hi)
    n = min(len(b), len(c))
    out = "".join(b[i] + c[i] for i in range(n))
    if len(out) < 4:
        return None
    variants = ["".join(c[i] + b[i] for i in range(n)),
                b[:n] + c[:n],
                "".join(b[i] + c[i] for i in range(max(len(b), len(c))))
                if len(b) == len(c) else out + (b[n:] or c[n:]),
                b + c]
    ask, answer, var_answers = ask_transform(rng, out, variants)
    expl = (f'b collects letters up to "{lo}": b = "{b}". c collects '
            f'letters from "{hi}" on: c = "{c}". Interleaving them up to '
            f'the shorter length gives f = "{out}".')
    if ask.startswith("What is the final length"):
        expl += f' Its length is {len(out)}.'
    elif ask.startswith("How many unique"):
        expl += f' It has {len(set(out))} unique letters.'
    return finish(rng, "Strings — interleaving", ask, lines, answer,
                  var_answers, expl)


def t_reverse(rng):
    s = rng.choice(WORDS) + rng.choice(WORDS)
    mode = rng.choice(["reverse", "every_other", "ends"])
    if mode == "reverse":
        lines = [f's = "{s}"', 'ans = ""',
                 "for x = 0 to len(s) - 1",
                 "    ans = s[x] + ans",
                 "next x", "output ans"]
        out = s[::-1]
        variants = [s, s[1:][::-1], s[:-1][::-1], out[1:] + out[:1]]
        expl = (f'Each letter is placed in front of ans, so ans ends up '
                f'the reverse of s: "{out}".')
    elif mode == "every_other":
        lines = [f's = "{s}"', 'ans = ""',
                 "for x = 0 to len(s) - 1",
                 "    if x % 2 == 0 then",
                 "        ans = ans + s[x]",
                 "    end if",
                 "next x", "output ans"]
        out = s[::2]
        variants = [s[1::2], s[::2][::-1], s[:len(s) // 2], s[::3]]
        expl = (f'Only even positions (0, 2, 4, …) are kept: "{out}".')
    else:
        lines = [f's = "{s}"', 'ans = ""',
                 "for x = 0 to len(s) / 2 - 1",
                 "    ans = ans + s[x] + s[len(s) - x - 1]",
                 "next x", "output ans"]
        half = len(s) // 2
        out = "".join(s[x] + s[len(s) - x - 1] for x in range(half))
        variants = ["".join(s[len(s) - x - 1] + s[x] for x in range(half)),
                    s[:half] + s[half:][::-1], s[::-1], s]
        expl = (f'Letters are taken alternately from the front and the '
                f'back of s: "{out}".')
    return finish(rng, "Strings — building strings",
                  "What will be the output for the following program?",
                  lines, out, variants, expl)


def t_pattern(rng):
    s = rng.choice(WORDS) + rng.choice(WORDS)
    # Pick a 2-letter pattern that occurs at least twice.
    pats = [s[i:i + 2] for i in range(len(s) - 1)]
    good = [p for p in set(pats) if pats.count(p) >= 2]
    if not good:
        return None
    pat = rng.choice(good)
    lines = [f's = "{s}"', "count = 0",
             "for x = 0 to len(s) - 2",
             f'    if s[x:x+2] == "{pat}" then',
             "        count = count + 1",
             "    end if",
             "next x", "output count"]
    out = sum(1 for i in range(len(s) - 1) if s[i:i + 2] == pat)
    variants = [out + 1, out - 1, s.count(pat[0]), s.count(pat[1])]
    positions = [str(i) for i in range(len(s) - 1) if s[i:i + 2] == pat]
    expl = (f'The loop checks every adjacent pair. "{pat}" starts at '
            f'positions {", ".join(positions)}, so count = {out}.')
    return finish(rng, "Strings — counting patterns",
                  "What will be the output for the following program?",
                  lines, out, variants, expl)


TEMPLATES = [(t_slice, 8), (t_filter_threshold, 6), (t_filter_range, 5),
             (t_digit_transform, 6), (t_mirror, 5), (t_unique_once, 6),
             (t_two_stage, 5), (t_interleave, 4), (t_reverse, 3),
             (t_pattern, 2)]


def main():
    rng = random.Random(20261218)
    questions, seen = [], set()
    for template, quota in TEMPLATES:
        made, attempts = 0, 0
        while made < quota:
            attempts += 1
            assert attempts < 5000, template.__name__
            q = template(rng)
            if q is None or q["prompt"] in seen:
                continue
            # String answers should not be trivially distinguishable by
            # length alone: at least two choices within 2 chars of the key.
            if isinstance(q["answer"], str) and not q["answer"].isdigit():
                close = sum(1 for c in q["choices"]
                            if abs(len(c) - len(q["answer"])) <= 2)
                far = any(abs(len(c) - len(q["answer"])) >
                          max(4, len(q["answer"]) // 2)
                          for c in q["choices"])
                if close < 3 or far:
                    continue
            seen.add(q["prompt"])
            questions.append({"id": len(questions) + 1, **q})
            made += 1
    assert len(questions) == 50
    out = Path(__file__).resolve().parent.parent / "data" / "wdtpd-strings.json"
    out.write_text(json.dumps(questions, indent=2) + "\n")
    from collections import Counter
    print("questions:", len(questions))
    print(Counter(q["skill"] for q in questions))
    for q in questions:
        print(q["id"], q["skill"], "| answer:", q["answer"],
              "| choices:", q["choices"])


if __name__ == "__main__":
    main()
