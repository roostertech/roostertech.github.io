# CS Quiz

ACSL Junior Division practice quizzes, modeled on past contest papers.
Pick a contest and topic, answer in random order, and get a worked
solution after each question.

Currently available:

- **Contest #1 — Computer Number Systems** (50 questions): conversions
  between binary, octal, decimal and hexadecimal, hex↔octal via binary
  grouping, comparing mixed-base numbers, mixed-base arithmetic, and
  solve-for-X.

Coming after feedback: Recursive Functions and What Does This Program
Do? (Branching), then Contests #2–#4.

## Rebuilding

Questions are generated (and every answer computed) by
`tools/generate_questions.py` into `data/questions.json`, then
`tools/build_site.py` inlines them into the single-file `index.html`
served by GitHub Pages.

```sh
python3 tools/generate_questions.py
python3 tools/build_site.py
```
