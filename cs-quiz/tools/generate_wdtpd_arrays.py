#!/usr/bin/env python3
"""Generate ACSL Junior Contest 3 'What Does This Program Do? (Arrays)'.

Each question shows an array and a short pseudocode program in the style
of the sample papers (for/next, if/end if, output). Answers are computed
by simulating the template logic in Python; distractors come from
simulating plausible misreadings (<= instead of <, loop starting at 1,
rows/columns swapped, forgetting the final run-length update, ...).
The verifier re-interprets the printed program text independently.
"""
import json
import random
from pathlib import Path


def esc(text):
    return text.replace("<", "&lt;").replace(">", "&gt;")


def program_html(lines):
    return '<pre class="program">' + "\n".join(esc(l) for l in lines) + "</pre>"


def array1d_html(name, values):
    idx = "".join(f"<th>{name}({i})</th>" for i in range(len(values)))
    row = "".join(f"<td>{v}</td>" for v in values)
    return f'<table class="trace"><tr>{idx}</tr><tr>{row}</tr></table>'


def array2d_html(name, grid):
    cols = len(grid[0])
    header = "<th></th>" + "".join(f"<th>col {j}</th>" for j in range(cols))
    rows = ""
    for i, row in enumerate(grid):
        cells = "".join(f"<td>{v}</td>" for v in row)
        rows += f"<tr><th>row {i}</th>{cells}</tr>"
    return f'<table class="trace"><tr>{header}</tr>{rows}</table>'


def choices_from(rng, answer, variants):
    choices = [str(answer)]
    pool = []
    for v in variants:
        if v is not None and str(v) != str(answer) and str(v) not in pool:
            pool.append(str(v))
    pool = [v for v in pool
            if abs(int(v) - int(answer)) <= max(12, abs(int(answer)) * 0.75 + 5)]
    pool.sort(key=lambda s: abs(int(s) - int(answer)))
    for v in pool:
        choices.append(v)
        if len(choices) == 4:
            break
    for offset in (1, -1, 2, -2, 3, -3, 5, -5, 10, -10):
        if len(choices) == 4:
            break
        cand = str(int(answer) + offset)
        if cand not in choices:
            choices.append(cand)
    return choices if len(choices) == 4 else None


def make(skill, prompt, answer, variants, explanation, rng):
    choices = choices_from(rng, answer, variants)
    if choices is None:
        return None
    return {"skill": skill, "prompt": prompt, "choices": choices,
            "answer": choices[0], "explanation": explanation}


# --------------------------------------------------------------- 1D direct
def q_direct(rng):
    n = rng.choice([7, 8, 9])
    arr = [rng.randint(0, 9) for _ in range(n)]
    for _ in range(200):
        i, j, k, l = (rng.randrange(n) for _ in range(4))
        op1, op2 = rng.choice([("-", "+"), ("+", "-"), ("-", "-")])
        a = arr[i] - arr[j] if op1 == "-" else arr[i] + arr[j]
        b = arr[k] + arr[l] if op2 == "+" else arr[k] - arr[l]
        if 0 <= a < n and 0 <= b < n and a != b and i != j and k != l:
            break
    else:
        return None
    out_op = rng.choice(["*", "+", "-"])
    def combine(x, y):
        return {"*": x * y, "+": x + y, "-": x - y}[out_op]
    answer = combine(arr[a], arr[b])
    variants = [combine(arr[b], arr[a]),
                arr[a] + arr[b] if out_op == "*" else arr[a] * arr[b],
                combine(arr[min(a + 1, n - 1)], arr[b]),
                combine(arr[a], arr[max(b - 1, 0)]),
                combine(a, b)]
    lines = [f"a = arr({i}) {op1} arr({j})",
             f"b = arr({k}) {op2} arr({l})",
             f"output arr(a) {out_op} arr(b)"]
    prompt = (f"What is the output when the following program is run using "
              f"the following values of array arr? Note that arr(0) has a "
              f"value of {arr[0]}.<br>{array1d_html('arr', arr)}<br>"
              f"{program_html(lines)}")
    expl = (f"a = arr({i}) {op1} arr({j}) = {arr[i]} {op1} {arr[j]} = {a}<br>"
            f"b = arr({k}) {op2} arr({l}) = {arr[k]} {op2} {arr[l]} = {b}<br>"
            f"output arr({a}) {out_op} arr({b}) = {arr[a]} {out_op} {arr[b]} "
            f"= {answer}")
    return make("Arrays — index arithmetic", prompt, answer, variants, expl, rng)


# --------------------------------------------------------------- 1D loops
def q_loop1d(rng, kind):
    n = rng.choice([8, 9, 10])
    arr = [rng.randint(0, 9) for _ in range(n)]
    name = rng.choice(["arr", "val", "num"])
    head = (f"What is the output when the following program is run using "
            f"the following values of array {name}? Note that {name}(0) has "
            f"a value of {arr[0]}.<br>{array1d_html(name, arr)}<br>")
    if kind == "count_less_prev":
        answer = sum(1 for x in range(1, n) if arr[x] < arr[x - 1])
        variants = [sum(1 for x in range(1, n) if arr[x] <= arr[x - 1]),
                    sum(1 for x in range(1, n) if arr[x] > arr[x - 1]),
                    sum(1 for x in range(2, n) if arr[x] < arr[x - 1])]
        lines = ["s = 0", f"for x = 1 to {n - 1}",
                 f"    if {name}(x) < {name}(x-1) then",
                 "        s = s + 1", "    end if", "next x", "output s"]
        hits = [str(arr[x]) for x in range(1, n) if arr[x] < arr[x - 1]]
        expl = (f"The program counts values smaller than the one before "
                f"them. They are {', '.join(hits) if hits else 'none'}, "
                f"so s = {answer}.")
    elif kind in ("sum_even", "sum_odd"):
        parity = 0 if kind == "sum_even" else 1
        word = "even" if parity == 0 else "odd"
        answer = sum(v for v in arr if v % 2 == parity)
        variants = [sum(v for v in arr if v % 2 != parity),
                    sum(1 for v in arr if v % 2 == parity),
                    sum(v for v in arr[1:] if v % 2 == parity)]
        lines = ["s = 0", f"for x = 0 to {n - 1}",
                 f"    if {name}(x) % 2 == {parity} then",
                 f"        s = s + {name}(x)", "    end if", "next x",
                 "output s"]
        hits = [str(v) for v in arr if v % 2 == parity]
        expl = (f"The program adds the {word} values: "
                f"{' + '.join(hits) if hits else 'none'} = {answer}.")
    elif kind == "count_greater":
        k = rng.randint(3, 7)
        answer = sum(1 for v in arr if v > k)
        variants = [sum(1 for v in arr if v >= k),
                    sum(1 for v in arr if v < k),
                    sum(v for v in arr if v > k)]
        lines = ["s = 0", f"for x = 0 to {n - 1}",
                 f"    if {name}(x) > {k} then",
                 "        s = s + 1", "    end if", "next x", "output s"]
        hits = [str(v) for v in arr if v > k]
        expl = (f"The values greater than {k} are "
                f"{', '.join(hits) if hits else 'none'}: {answer} of them.")
    elif kind in ("max_value", "min_value", "index_of_max"):
        if kind == "min_value":
            answer = min(arr)
            cmp_op, init = "<", arr[0]
            variants = [max(arr), sorted(arr)[1], arr[-1]]
            what = "smallest"
        elif kind == "max_value":
            answer = max(arr)
            cmp_op, init = ">", arr[0]
            variants = [min(arr), sorted(arr)[-2], arr[-1]]
            what = "largest"
        else:
            answer = arr.index(max(arr))
            variants = [arr.index(min(arr)), max(arr),
                        len(arr) - 1 - arr[::-1].index(max(arr))]
            lines = ["m = 0", f"for x = 1 to {n - 1}",
                     f"    if {name}(x) > {name}(m) then",
                     "        m = x", "    end if", "next x", "output m"]
            expl = (f"The program remembers the index of the largest value "
                    f"seen so far. The largest value is {max(arr)}, first "
                    f"at index {answer}.")
            return make("Arrays — searching", head + program_html(lines),
                        answer, variants, expl, rng)
        lines = [f"m = {name}(0)", f"for x = 1 to {n - 1}",
                 f"    if {name}(x) {cmp_op} m then",
                 f"        m = {name}(x)", "    end if", "next x",
                 "output m"]
        expl = (f"The program keeps the {what} value seen so far in m. "
                f"The {what} value in the array is {answer}.")
    elif kind == "longest_run":
        best = cur = 1
        for x in range(1, n):
            cur = cur + 1 if arr[x] > arr[x - 1] else 1
            best = max(best, cur)
        answer = best
        # variant: forgetting to check the final run (sample-paper bug)
        m = t = 1
        for x in range(1, n):
            if arr[x] < arr[x - 1] or arr[x] == arr[x - 1]:
                m = max(m, t)
                t = 1
            else:
                t += 1
        variants = [m, best + 1, best - 1]
        lines = ["m = 1", "t = 1", f"for x = 1 to {n - 1}",
                 f"    if {name}(x) > {name}(x-1) then",
                 "        t = t + 1", "    else",
                 "        if t > m then", "            m = t",
                 "        end if", "        t = 1", "    end if",
                 "next x", "if t > m then", "    m = t", "end if",
                 "output m"]
        expl = (f"t tracks the length of the current increasing run and m "
                f"the longest run seen (including the final run, checked "
                f"after the loop). The longest increasing run has length "
                f"{answer}.")
    elif kind == "sum_even_indices":
        answer = sum(arr[x] for x in range(0, n, 2))
        variants = [sum(arr[x] for x in range(1, n, 2)),
                    sum(v for v in arr if v % 2 == 0),
                    sum(arr[x] for x in range(0, n - 1, 2))]
        lines = ["s = 0", f"for x = 0 to {n - 1}",
                 "    if x % 2 == 0 then",
                 f"        s = s + {name}(x)", "    end if", "next x",
                 "output s"]
        hits = [str(arr[x]) for x in range(0, n, 2)]
        expl = (f"The program adds the values at even indices 0, 2, 4, ...: "
                f"{' + '.join(hits)} = {answer}.")
    elif kind == "count_equal_first":
        answer = sum(1 for v in arr if v == arr[0])
        variants = [answer - 1, sum(1 for v in arr if v == arr[-1]),
                    sum(1 for v in arr if v != arr[0])]
        lines = ["s = 0", f"for x = 0 to {n - 1}",
                 f"    if {name}(x) == {name}(0) then",
                 "        s = s + 1", "    end if", "next x", "output s"]
        expl = (f"The program counts how many values equal {name}(0) = "
                f"{arr[0]}. There are {answer}.")
    else:
        raise ValueError(kind)
    return make("Arrays — one-dimensional loops", head + program_html(lines),
                answer, variants, expl, rng)


# --------------------------------------------------------------- 2D loops
def q_loop2d(rng, kind):
    rows = rng.choice([3, 4])
    cols = rng.choice([4, 5])
    grid = [[rng.randint(0, 9) for _ in range(cols)] for _ in range(rows)]
    name = "arr"
    head = (f"What is the output when the following program is run using "
            f"the following values of array {name}? Note that "
            f"{name}(0,0) has a value of {grid[0][0]}.<br>"
            f"{array2d_html(name, grid)}<br>")
    if kind == "count_less_above":
        answer = sum(1 for x in range(1, rows) for y in range(cols)
                     if grid[x][y] < grid[x - 1][y])
        variants = [sum(1 for x in range(1, rows) for y in range(cols)
                        if grid[x][y] <= grid[x - 1][y]),
                    sum(1 for x in range(1, rows) for y in range(cols)
                        if grid[x][y] > grid[x - 1][y]),
                    sum(1 for x in range(rows) for y in range(1, cols)
                        if grid[x][y] < grid[x][y - 1])]
        lines = ["s = 0", f"for x = 1 to {rows - 1}",
                 f"    for y = 0 to {cols - 1}",
                 f"        if {name}(x,y) < {name}(x-1,y) then",
                 "            s = s + 1", "        end if",
                 "    next y", "next x", "output s"]
        hits = [str(grid[x][y]) for x in range(1, rows) for y in range(cols)
                if grid[x][y] < grid[x - 1][y]]
        expl = (f"The program counts values in rows 1 to {rows - 1} that are "
                f"less than the value above them. They are "
                f"{', '.join(hits) if hits else 'none'}, so s = {answer}.")
    elif kind == "count_greater_left":
        answer = sum(1 for x in range(rows) for y in range(1, cols)
                     if grid[x][y] > grid[x][y - 1])
        variants = [sum(1 for x in range(rows) for y in range(1, cols)
                        if grid[x][y] >= grid[x][y - 1]),
                    sum(1 for x in range(rows) for y in range(1, cols)
                        if grid[x][y] < grid[x][y - 1]),
                    sum(1 for x in range(1, rows) for y in range(cols)
                        if grid[x][y] > grid[x - 1][y])]
        lines = ["s = 0", f"for x = 0 to {rows - 1}",
                 f"    for y = 1 to {cols - 1}",
                 f"        if {name}(x,y) > {name}(x,y-1) then",
                 "            s = s + 1", "        end if",
                 "    next y", "next x", "output s"]
        expl = (f"The program counts values greater than the value to "
                f"their left in the same row. There are {answer}.")
    elif kind in ("row_sum", "col_sum"):
        if kind == "row_sum":
            r = rng.randrange(rows)
            answer = sum(grid[r])
            variants = [sum(grid[(r + 1) % rows]),
                        sum(grid[x][r] for x in range(rows)) if r < cols else None,
                        sum(grid[r][1:])]
            lines = ["s = 0", f"for y = 0 to {cols - 1}",
                     f"    s = s + {name}({r},y)", "next y", "output s"]
            expl = (f"The program adds row {r}: "
                    f"{' + '.join(str(v) for v in grid[r])} = {answer}.")
        else:
            c = rng.randrange(cols)
            answer = sum(grid[x][c] for x in range(rows))
            variants = [sum(grid[x][(c + 1) % cols] for x in range(rows)),
                        sum(grid[c]) if c < rows else None,
                        sum(grid[x][c] for x in range(1, rows))]
            lines = ["s = 0", f"for x = 0 to {rows - 1}",
                     f"    s = s + {name}(x,{c})", "next x", "output s"]
            expl = (f"The program adds column {c}: "
                    f"{' + '.join(str(grid[x][c]) for x in range(rows))} "
                    f"= {answer}.")
    elif kind == "diagonal_sum":
        size = min(rows, cols)
        answer = sum(grid[i][i] for i in range(size))
        variants = [sum(grid[i][cols - 1 - i] for i in range(size)),
                    sum(grid[0]), sum(grid[i][i] for i in range(1, size))]
        lines = ["s = 0", f"for i = 0 to {size - 1}",
                 f"    s = s + {name}(i,i)", "next i", "output s"]
        expl = (f"The program adds the main diagonal: "
                f"{' + '.join(str(grid[i][i]) for i in range(size))} "
                f"= {answer}.")
    elif kind == "count_even_cells":
        answer = sum(1 for row in grid for v in row if v % 2 == 0)
        variants = [rows * cols - answer,
                    sum(v for row in grid for v in row if v % 2 == 0),
                    sum(1 for row in grid for v in row if v % 2 == 0 and v != 0)]
        lines = ["s = 0", f"for x = 0 to {rows - 1}",
                 f"    for y = 0 to {cols - 1}",
                 f"        if {name}(x,y) % 2 == 0 then",
                 "            s = s + 1", "        end if",
                 "    next y", "next x", "output s"]
        expl = f"Counting the even entries in the grid gives {answer}."
    elif kind == "max_row_sum":
        row_sums = [sum(row) for row in grid]
        answer = max(row_sums)
        variants = [min(row_sums),
                    max(sum(grid[x][y] for x in range(rows))
                        for y in range(cols)),
                    row_sums[-1]]
        lines = ["m = 0", f"for x = 0 to {rows - 1}",
                 "    s = 0", f"    for y = 0 to {cols - 1}",
                 f"        s = s + {name}(x,y)", "    next y",
                 "    if s > m then", "        m = s", "    end if",
                 "next x", "output m"]
        expl = (f"The row sums are {', '.join(str(s) for s in row_sums)}. "
                f"The largest is {answer}.")
    elif kind == "sum_greater":
        k = rng.randint(4, 7)
        answer = sum(v for row in grid for v in row if v > k)
        variants = [sum(v for row in grid for v in row if v >= k),
                    sum(1 for row in grid for v in row if v > k),
                    sum(v for row in grid for v in row if v < k)]
        lines = ["s = 0", f"for x = 0 to {rows - 1}",
                 f"    for y = 0 to {cols - 1}",
                 f"        if {name}(x,y) > {k} then",
                 f"            s = s + {name}(x,y)", "        end if",
                 "    next y", "next x", "output s"]
        expl = (f"The program adds every entry greater than {k}. "
                f"The total is {answer}.")
    else:
        raise ValueError(kind)
    return make("Arrays — two-dimensional loops", head + program_html(lines),
                answer, variants, expl, rng)


# --------------------------------------------------------------- fill + transform
def q_fill(rng, kind):
    if kind == "formula_transform":
        p, q, r = rng.choice([(2, 3, 0), (3, 2, 1), (1, 4, 0), (4, 1, 2),
                              (2, 2, 3), (3, 3, 0)])
        big, small = rng.choice([(10, 6), (12, 5), (9, 4), (15, 7)])
        grid = [[p * i + q * j + r for j in range(4)] for i in range(4)]
        original = [row[:] for row in grid]
        for i in range(4):
            for j in range(4):
                if grid[i][j] >= big:
                    grid[i][j] -= big
                if grid[i][j] < small:
                    grid[i][j] = 0
        ask = rng.choice(["nonzero", "sum", "element"])
        lines = ["for i = 0 to 3", "    for j = 0 to 3",
                 f"        a(i,j) = {p} * i + {q} * j" + (f" + {r}" if r else ""),
                 "    next j", "next i",
                 "for i = 0 to 3", "    for j = 0 to 3",
                 f"        if a(i,j) >= {big} then a(i,j) = a(i,j) - {big}",
                 f"        if a(i,j) < {small} then a(i,j) = 0",
                 "    next j", "next i"]
        grid_text = "<br>".join(" ".join(str(v) for v in row) for row in grid)
        orig_text = "<br>".join(" ".join(str(v) for v in row) for row in original)
        if ask == "nonzero":
            answer = sum(1 for row in grid for v in row if v != 0)
            variants = [16 - answer,
                        sum(1 for row in original for v in row if v != 0),
                        sum(1 for row in grid for v in row if v > small)]
            prompt = ("After the following program is executed, how many "
                      "elements in the array are not zero?<br>"
                      + program_html(lines))
            expl = (f"The first loops fill the array:<br>{orig_text}<br>"
                    f"Entries of at least {big} have {big} subtracted, then "
                    f"entries under {small} become 0:<br>{grid_text}<br>"
                    f"There are {answer} non-zero entries.")
        elif ask == "sum":
            answer = sum(v for row in grid for v in row)
            variants = [sum(v for row in original for v in row),
                        sum(v for row in grid for v in row if v > small)]
            lines = lines + ["t = 0", "for i = 0 to 3",
                             "    for j = 0 to 3",
                             "        t = t + a(i,j)", "    next j",
                             "next i", "output t"]
            prompt = ("What is printed when the following program is "
                      "executed?<br>" + program_html(lines))
            expl = (f"The filled array is:<br>{orig_text}<br>After the "
                    f"changes it is:<br>{grid_text}<br>The entries add to "
                    f"{answer}.")
        else:
            i, j = rng.randrange(4), rng.randrange(4)
            answer = grid[i][j]
            variants = [original[i][j], grid[j][i], original[j][i]]
            lines = lines + [f"output a({i},{j})"]
            prompt = ("What is printed when the following program is "
                      "executed?<br>" + program_html(lines))
            expl = (f"a({i},{j}) starts as {p}*{i} + {q}*{j}"
                    + (f" + {r}" if r else "") + f" = {original[i][j]}. "
                    f"After the two if statements it is {answer}.")
        return make("Arrays — filling and modifying", prompt, answer,
                    variants, expl, rng)
    if kind == "fibonacci_transform":
        fib = [0, 1]
        while len(fib) < 16:
            fib.append(fib[-1] + fib[-2])
        grid = [fib[i * 4:(i + 1) * 4] for i in range(4)]
        work = [row[:] for row in grid]
        for i in range(4):
            for j in range(4):
                if work[i][j] % 2 == 0:
                    work[i][j] //= 2
                if work[i][j] % 3 == 0:
                    work[i][j] //= 3
        total = sum(v % 10 for row in work for v in row)
        answer = total
        # variant: applying %10 before the divisions, or skipping %3 step
        variant1 = sum(v % 10 for row in grid for v in row)
        work2 = [row[:] for row in grid]
        for i in range(4):
            for j in range(4):
                if work2[i][j] % 2 == 0:
                    work2[i][j] //= 2
        variant2 = sum(v % 10 for row in work2 for v in row)
        lines = ["for i = 0 to 3", "    for j = 0 to 3",
                 "        if a(i,j) % 2 == 0 then a(i,j) = a(i,j) / 2",
                 "        if a(i,j) % 3 == 0 then a(i,j) = a(i,j) / 3",
                 "    next j", "next i", "t = 0",
                 "for i = 0 to 3", "    for j = 0 to 3",
                 "        a(i,j) = a(i,j) % 10",
                 "        t = t + a(i,j)", "    next j", "next i",
                 "output t"]
        prompt = ("A 4 x 4 array is filled in row-major order with the "
                  "first 16 terms of the Fibonacci sequence: "
                  "0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, "
                  "377, 610. For example, a(0,0) = 0 and a(3,2) = 377. "
                  "What is printed when the program is executed?<br>"
                  + program_html(lines))
        work_text = "<br>".join(" ".join(str(v) for v in row) for row in work)
        expl = (f"Each entry is halved if even, then divided by 3 if "
                f"divisible by 3, giving:<br>{work_text}<br>Keeping only "
                f"the units digit of each and adding gives {answer}.")
        return make("Arrays — filling and modifying", prompt, answer,
                    [variant1, variant2], expl, rng)
    if kind == "fill_1d":
        p, q = rng.choice([(3, 1), (2, 5), (4, 0), (5, 2), (3, 4)])
        n = 8
        arr = [p * i + q for i in range(n)]
        ask = rng.choice(["sum_even", "count_div3", "element"])
        lines = [f"for i = 0 to {n - 1}",
                 f"    a(i) = {p} * i" + (f" + {q}" if q else ""),
                 "next i"]
        if ask == "sum_even":
            answer = sum(v for v in arr if v % 2 == 0)
            variants = [sum(v for v in arr if v % 2 == 1), sum(arr)]
            lines += ["s = 0", f"for i = 0 to {n - 1}",
                      "    if a(i) % 2 == 0 then s = s + a(i)",
                      "next i", "output s"]
            expl = (f"The array is {', '.join(str(v) for v in arr)}. "
                    f"The even entries add to {answer}.")
        elif ask == "count_div3":
            answer = sum(1 for v in arr if v % 3 == 0)
            variants = [sum(1 for v in arr if v % 2 == 0), n - answer]
            lines += ["s = 0", f"for i = 0 to {n - 1}",
                      "    if a(i) % 3 == 0 then s = s + 1",
                      "next i", "output s"]
            expl = (f"The array is {', '.join(str(v) for v in arr)}. "
                    f"{answer} entries are divisible by 3.")
        else:
            i = rng.randrange(n)
            answer = arr[i]
            variants = [p * (i + 1) + q, p * i, arr[(i + 1) % n]]
            lines += [f"output a({i})"]
            expl = f"a({i}) = {p}*{i}" + (f" + {q}" if q else "") + \
                   f" = {answer}."
        prompt = ("What is printed when the following program is "
                  "executed?<br>" + program_html(lines))
        return make("Arrays — filling and modifying", prompt, answer,
                    variants, expl, rng)
    raise ValueError(kind)


def main():
    plan = ([("direct", None)] * 9 +
            [("loop1d", k) for k in
             ["count_less_prev"] * 3 + ["sum_even", "sum_odd"] +
             ["count_greater"] * 2 + ["max_value", "min_value",
                                       "index_of_max"] +
             ["longest_run"] * 2 + ["sum_even_indices"] * 2 +
             ["count_equal_first"]] +
            [("loop2d", k) for k in
             ["count_less_above"] * 3 + ["count_greater_left"] * 2 +
             ["row_sum"] * 2 + ["col_sum"] * 2 + ["diagonal_sum"] * 2 +
             ["count_even_cells"] * 2 + ["max_row_sum"] * 2 +
             ["sum_greater"]] +
            [("fill", k) for k in
             ["formula_transform"] * 7 + ["fibonacci_transform"] +
             ["fill_1d"] * 2])
    assert len(plan) == 50, len(plan)
    rng = random.Random(20261216)
    questions, seen = [], set()
    for group, kind in plan:
        for _ in range(10000):
            if group == "direct":
                q = q_direct(rng)
            elif group == "loop1d":
                q = q_loop1d(rng, kind)
            elif group == "loop2d":
                q = q_loop2d(rng, kind)
            else:
                q = q_fill(rng, kind)
            if q is None or q["prompt"] in seen:
                continue
            seen.add(q["prompt"])
            questions.append({"id": len(questions) + 1, **q})
            break
        else:
            raise AssertionError((group, kind))
    assert len(questions) == 50
    out = Path(__file__).resolve().parent.parent / "data" / "wdtpd-arrays.json"
    out.write_text(json.dumps(questions, indent=2) + "\n")
    from collections import Counter
    print("questions:", len(questions))
    print(Counter(q["skill"] for q in questions))
    import re
    for q in questions:
        prompt = re.sub(r"<[^>]+>", " ", q["prompt"])
        prompt = re.sub(r"\s+", " ", prompt)
        print(q["id"], q["skill"], "|", prompt[:130], "| answer:", q["answer"],
              "| choices:", q["choices"])


if __name__ == "__main__":
    main()
