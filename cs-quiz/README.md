# CS Quiz

ACSL Junior Division practice quizzes, modeled on past contest papers.
Pick a contest and topic, answer in random order, and get a worked
solution after each question.

Currently available — all four contests, 50 questions per topic (600 total):

- **Contest #1**: Computer Number Systems, Recursive Functions,
  What Does This Program Do? Branching
- **Contest #2**: Prefix / Infix / Postfix Notation, Bit-String Flicking,
  What Does This Program Do? Looping
- **Contest #3**: Boolean Algebra, Data Structures,
  What Does This Program Do? Arrays
- **Contest #4**: Graph Theory, Digital Electronics,
  What Does This Program Do? Strings

## Rebuilding

Questions are generated (and every answer computed) by the scripts in
`tools/` into `data/*.json`, then `tools/build_site.py` inlines them into
the single-file `index.html` served by GitHub Pages. The verify scripts
independently recompute every answer from the printed prompts.

```sh
for g in tools/generate_*.py; do python3 "$g"; done
for v in tools/verify_*.py; do python3 "$v"; done
python3 tools/build_site.py
```
