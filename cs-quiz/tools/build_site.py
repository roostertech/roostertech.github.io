#!/usr/bin/env python3
"""Build the single-file GitHub Pages site from the template + questions."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent.parent
topics = {}
for slug in ["number-systems", "recursive-functions", "branching",
             "prefix-infix-postfix", "bit-string-flicking", "wdtpd-looping",
             "boolean-algebra", "data-structures", "wdtpd-arrays",
             "graph-theory", "digital-electronics", "wdtpd-strings"]:
    questions = json.loads((root / "data" / f"{slug}.json").read_text())
    assert len(questions) == 50, slug
    for q in questions:
        assert len(q["choices"]) == 4 and len(set(q["choices"])) == 4
        assert q["answer"] in q["choices"]
        assert q["explanation"].strip()
    topics[slug] = questions

template = (root / "tools" / "template.html").read_text()
html = template.replace("__TOPICS_JSON__", json.dumps(topics))
assert "__TOPICS_JSON__" not in html
(root / "index.html").write_text(html)
print("built", root / "index.html", len(html), "bytes,",
      sum(len(v) for v in topics.values()), "questions in", len(topics), "topics")
