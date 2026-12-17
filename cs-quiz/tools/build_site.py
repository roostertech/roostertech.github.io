#!/usr/bin/env python3
"""Build the single-file GitHub Pages site from the template + questions."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent.parent
questions = json.loads((root / "data" / "questions.json").read_text())
assert len(questions) == 50
for q in questions:
    assert len(q["choices"]) == 4 and len(set(q["choices"])) == 4
    assert q["answer"] in q["choices"]
    assert q["explanation"].strip()

template = (root / "tools" / "template.html").read_text()
html = template.replace("__QUESTIONS_JSON__", json.dumps(questions))
assert "__QUESTIONS_JSON__" not in html
(root / "index.html").write_text(html)
print("built", root / "index.html", len(html), "bytes,", len(questions), "questions")
