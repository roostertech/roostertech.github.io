# CS Quiz

ACSL Junior Division practice quizzes, modeled on past contest papers.
Pick a contest and topic, answer in random order, and get a worked
solution after each question.

Currently available — all of **Contest #1**, 50 questions per topic:

- **Computer Number Systems**: conversions between binary, octal, decimal
  and hexadecimal, hex↔octal via binary grouping, comparing mixed-base
  numbers, mixed-base arithmetic, and solve-for-X.
- **Recursive Functions**: one- and two-variable piecewise definitions,
  nested calls with floor, even/odd/prime cases, digit recursion, growth
  problems, and Fibonacci-style sequences.
- **What Does This Program Do? Branching**: trace BASIC-style IF/ELSE
  programs (including AND/OR conditions and early PRINT/END) to final
  variable values or printed output.

Coming later: Contests #2–#4.

## Rebuilding

Questions are generated (and every answer computed) by the scripts in
`tools/` into `data/*.json`, then `tools/build_site.py` inlines them into
the single-file `index.html` served by GitHub Pages. The verify scripts
independently recompute every answer from the printed prompts.

```sh
python3 tools/generate_questions.py
python3 tools/generate_recursive.py
python3 tools/generate_branching.py
python3 tools/verify_questions.py
python3 tools/verify_topics.py
python3 tools/build_site.py
```
