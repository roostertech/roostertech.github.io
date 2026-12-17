#!/usr/bin/env python3
"""Generate ACSL Junior Contest 3 Data Structures questions.

Binary search trees are built from a word exactly as in the sample
papers: letters are inserted one at a time, smaller goes left, and a
letter greater than OR EQUAL TO a node goes right (duplicates are kept).
Stack/queue questions simulate PUSH/POP sequences; distractors come from
using the wrong discipline or stopping one operation early/late.
"""
import json
import random
from collections import deque
from pathlib import Path

WORDS = [
    "EQUESTRIAN", "DODGECARAVAN", "TOKYOOLYMPICS", "SPACESHUTTLE",
    "COMPUTERSCIENCE", "BASKETBALL", "SKATEBOARD", "WATERMELON",
    "STRAWBERRY", "BLUEBERRY", "PINEAPPLE", "CHOCOLATE", "ADVENTURE",
    "BUTTERFLY", "DRAGONFLY", "FIREWORKS", "SNOWFLAKE", "LIGHTNING",
    "RAINBOW", "MOUNTAIN", "RIVERBANK", "SUNSHINE", "MOONLIGHT",
    "STARLIGHT", "KEYBOARD", "NOTEBOOK", "BACKPACK", "UMBRELLA",
    "ELEPHANT", "GIRAFFE", "PENGUIN", "DOLPHIN", "OCTOPUS",
    "VOLCANO", "GLACIER", "DESERT", "JUNGLE", "ISLAND",
    "HARBOR", "CASTLE", "BRIDGE", "TUNNEL", "GARDEN",
    "MARKET", "SCHOOL", "LIBRARY", "MUSEUM", "THEATER",
    "ORCHESTRA", "SYMPHONY", "MELODY", "HARMONY", "RHYTHM",
    "PUZZLE", "MYSTERY", "TREASURE", "JOURNEY", "VOYAGE",
    "CAPTAIN", "SAILOR", "PIRATE", "KNIGHT", "WIZARD",
    "ROCKET", "PLANET", "GALAXY", "COMET", "METEOR",
    "TORNADO", "HURRICANE", "THUNDER", "BREEZE", "FROST",
]


class Node:
    __slots__ = ("value", "left", "right", "parent", "depth")

    def __init__(self, value, parent=None, depth=1):
        self.value = value
        self.left = None
        self.right = None
        self.parent = parent
        self.depth = depth


def build_bst(word, equal_right=True, ignore_duplicates=False):
    root = None
    for ch in word:
        if root is None:
            root = Node(ch)
            continue
        node = root
        while True:
            if ignore_duplicates and ch == node.value:
                break
            go_right = ch > node.value or (equal_right and ch == node.value)
            if go_right:
                if node.right is None:
                    node.right = Node(ch, node, node.depth + 1)
                    break
                node = node.right
            else:
                if node.left is None:
                    node.left = Node(ch, node, node.depth + 1)
                    break
                node = node.left
    return root


def nodes(root):
    if root is None:
        return []
    return [root] + nodes(root.left) + nodes(root.right)


def levels(root):
    out = {}
    for node in nodes(root):
        out.setdefault(node.depth, []).append(node)
    # left-to-right within a level = inorder position
    order = {id(n): i for i, n in enumerate(inorder_nodes(root))}
    for depth in out:
        out[depth].sort(key=lambda n: order[id(n)])
    return out


def inorder_nodes(root):
    if root is None:
        return []
    return inorder_nodes(root.left) + [root] + inorder_nodes(root.right)


def preorder(root):
    if root is None:
        return ""
    return root.value + preorder(root.left) + preorder(root.right)


def postorder(root):
    if root is None:
        return ""
    return postorder(root.left) + postorder(root.right) + root.value


def inorder(root):
    return "".join(n.value for n in inorder_nodes(root))


def tree_depth(root):
    return max(n.depth for n in nodes(root))


def count_children(root, k):
    return sum(1 for n in nodes(root)
               if (n.left is not None) + (n.right is not None) == k)


def levels_html(root):
    lv = levels(root)
    rows = "".join(
        f"<tr><td>{d}</td><td>{' '.join(n.value for n in lv[d])}</td></tr>"
        for d in sorted(lv))
    return ('Inserting the letters one at a time (smaller goes left, '
            'greater-or-equal goes right) gives, level by level:'
            f'<table class="trace"><tr><th>depth</th><th>nodes left to right</th></tr>{rows}</table>')


def numeric_choices(rng, answer, variants, lo=0):
    choices = [str(answer)]
    pool = [v for v in variants if v != answer and v >= lo]
    pool += [answer + o for o in (1, -1, 2, -2, 3)]
    rng.shuffle(pool)
    # prefer variant-derived (plausible) values, then near offsets
    ordered = [v for v in variants if v != answer and v >= lo] + \
              [answer + o for o in (1, -1, 2, -2)]
    for v in ordered:
        if str(v) not in choices:
            choices.append(str(v))
        if len(choices) == 4:
            break
    return choices if len(choices) == 4 else None


# --------------------------------------------------------------- BST questions
def q_bst(rng, kind):
    word = rng.choice(WORDS)
    root = build_bst(word)
    alt_ignore = build_bst(word, ignore_duplicates=True)
    alt_left = build_bst(word, equal_right=False)
    expl = levels_html(root)
    if kind == "depth":
        answer = tree_depth(root)
        variants = [tree_depth(alt_ignore), tree_depth(alt_left)]
        choices = numeric_choices(rng, answer, variants, lo=1)
        if not choices:
            return None
        prompt = (f"Find the depth (number of levels) of the binary search "
                  f"tree for:<br>{word}")
        expl += f"<br>The deepest level is {answer}, so the depth is {answer}."
        skill = "Data Structures — BST depth"
    elif kind in ("leaves", "one_child", "two_children"):
        k = {"leaves": 0, "one_child": 1, "two_children": 2}[kind]
        answer = count_children(root, k)
        variants = [count_children(alt_ignore, k), count_children(alt_left, k),
                    count_children(root, (k + 1) % 3)]
        choices = numeric_choices(rng, answer, variants)
        if not choices:
            return None
        label = {0: "leaf nodes (no children)", 1: "nodes that have only one child",
                 2: "nodes that have two children"}[k]
        prompt = (f"How many {label} are in the binary search tree "
                  f"for:<br>{word}")
        named = " ".join(n.value for n in inorder_nodes(root)
                         if (n.left is not None) + (n.right is not None) == k)
        expl += f"<br>Those nodes are: {named}. There are {answer}."
        skill = "Data Structures — BST node counts"
    elif kind == "at_depth":
        lv = levels(root)
        depths = [d for d in sorted(lv) if 2 <= d <= tree_depth(root)]
        if not depths:
            return None
        d = rng.choice(depths)
        answer = " ".join(n.value for n in lv[d])
        variants = []
        for alt in (alt_ignore, alt_left):
            alt_lv = levels(alt)
            if d in alt_lv:
                variants.append(" ".join(n.value for n in alt_lv[d]))
        for other in (d - 1, d + 1):
            if other in lv:
                variants.append(" ".join(n.value for n in lv[other]))
        choices = [answer]
        for v in variants:
            if v not in choices:
                choices.append(v)
            if len(choices) == 4:
                break
        if len(choices) < 4:
            return None
        prompt = (f"What nodes (listed left to right) are at a depth of {d} "
                  f"in the binary search tree for:<br>{word}")
        expl += f"<br>At depth {d}: {answer}."
        skill = "Data Structures — BST levels"
    elif kind in ("inorder", "preorder", "postorder"):
        fn = {"inorder": inorder, "preorder": preorder,
              "postorder": postorder}[kind]
        answer = fn(root)
        variants = [fn(alt_ignore), fn(alt_left),
                    inorder(root) if kind != "inorder" else preorder(root),
                    postorder(root) if kind != "postorder" else preorder(root),
                    answer[::-1]]
        choices = [answer]
        for v in variants:
            if v not in choices and len(v) == len(answer):
                choices.append(v)
            if len(choices) == 4:
                break
        if len(choices) < 4:
            return None
        prompt = (f"What is the {kind} traversal of the binary search tree "
                  f"for:<br>{word}")
        expl += f"<br>The {kind} traversal is {answer}."
        skill = "Data Structures — BST traversals"
    elif kind == "parent":
        candidates = [n for n in nodes(root) if n.parent is not None]
        node = rng.choice(candidates)
        answer = node.parent.value
        pool = [n.value for n in nodes(root)
                if n.value != answer]
        rng.shuffle(pool)
        choices = [answer]
        for v in pool:
            if v not in choices:
                choices.append(v)
            if len(choices) == 4:
                break
        if len(choices) < 4:
            return None
        prompt = (f"In the binary search tree for:<br>{word}<br>"
                  f"a node containing {node.value} sits at depth {node.depth}. "
                  f"What letter is in its parent node?")
        # Ambiguity guard: all nodes with that letter+depth share the parent letter
        same = [n for n in nodes(root)
                if n.value == node.value and n.depth == node.depth]
        if len({n.parent.value for n in same}) != 1:
            return None
        expl += (f"<br>The {node.value} at depth {node.depth} was inserted "
                 f"under {answer}.")
        skill = "Data Structures — BST structure"
    else:
        raise ValueError(kind)
    return {"skill": skill, "prompt": prompt, "choices": choices,
            "answer": choices[0], "explanation": expl}


# --------------------------------------------------------------- stack / queue
def make_ops(rng, word):
    """PUSH letters of word interleaved with POPs; never pop empty."""
    ops, size = [], 0
    letters = list(word)
    rng.shuffle(letters)
    for ch in letters:
        ops.append(("PUSH", ch))
        size += 1
        while size > 1 and rng.random() < 0.45:
            ops.append(("POP", None))
            size -= 1
    if size == 0:
        ops.append(("PUSH", rng.choice(word)))
    return ops


def simulate_ops(ops, discipline):
    """Return (final list front/bottom..rear/top, popped list, states)."""
    container = deque()
    popped, states = [], []
    for op, ch in ops:
        if op == "PUSH":
            container.append(ch)
        else:
            if discipline == "stack":
                popped.append(container.pop())
            else:
                popped.append(container.popleft())
        states.append("".join(container) or "(empty)")
    return list(container), popped, states


def ops_html(ops):
    lines = [f'PUSH("{ch}")' if op == "PUSH" else "x = POP()"
             for op, ch in ops]
    return '<pre class="program">' + "\n".join(lines) + "</pre>"


def q_stack_queue(rng, kind):
    word = rng.choice([w for w in WORDS if 6 <= len(w) <= 10])
    ops = make_ops(rng, word)
    if sum(1 for op, _ in ops if op == "POP") < 2:
        return None
    if kind == "both":
        stack_final, _, stack_states = simulate_ops(ops, "stack")
        queue_final, _, queue_states = simulate_ops(ops, "queue")
        if not stack_final or not queue_final:
            return None
        answer = (f'stack top = "{stack_final[-1]}", '
                  f'queue front = "{queue_final[0]}"')
        variants = [
            f'stack top = "{queue_final[-1]}", queue front = "{stack_final[0]}"',
            f'stack top = "{stack_final[0]}", queue front = "{queue_final[-1]}"',
            f'stack top = "{stack_final[-1]}", queue front = "{queue_final[-1]}"',
            f'stack top = "{stack_final[0]}", queue front = "{queue_final[0]}"',
        ]
        choices = [answer]
        for v in variants:
            if v not in choices:
                choices.append(v)
            if len(choices) == 4:
                break
        if len(choices) < 4:
            return None
        prompt = ("If the following operations are done on both a stack and "
                  "a queue (each starting empty), what is the top of the "
                  "stack and the front of the queue at the end?"
                  f"<br>{ops_html(ops)}")
        expl = (f"The stack (LIFO) evolves as: {' '.join(stack_states)}<br>"
                f"The queue (FIFO) evolves as: {' '.join(queue_states)}<br>"
                f"So the {answer}.")
        skill = "Data Structures — stack and queue"
    else:
        discipline = "queue" if kind.startswith("queue") else "stack"
        other = "stack" if discipline == "queue" else "queue"
        final, popped, states = simulate_ops(ops, discipline)
        other_final, other_popped, _ = simulate_ops(ops, other)
        if not final:
            return None
        if kind.endswith("next"):
            answer = final[0] if discipline == "queue" else final[-1]
            variants = [other_final[0] if other == "queue" else other_final[-1],
                        final[-1] if discipline == "queue" else final[0],
                        popped[-1] if popped else "?", final[len(final) // 2]]
            choices = [answer]
            for v in variants:
                if v not in choices:
                    choices.append(v)
                if len(choices) == 4:
                    break
            if len(choices) < 4:
                return None
            prompt = (f"Given an initially empty {discipline} and the "
                      f"following commands, what item will be popped next?"
                      f"<br>{ops_html(ops)}")
            expl = (f"The {discipline} evolves as: {' '.join(states)}<br>"
                    f"The next item popped is {answer}.")
        elif kind.endswith("contents"):
            if discipline == "queue":
                answer = " ".join(reversed(final))  # rear to front
                label = "from the rear to the front of the queue"
                variants = [" ".join(final),
                            " ".join(reversed(other_final)),
                            " ".join(other_final)]
            else:
                answer = " ".join(reversed(final))  # top to bottom
                label = "from the top to the bottom of the stack"
                variants = [" ".join(final),
                            " ".join(reversed(other_final)),
                            " ".join(other_final)]
            if len(final) < 2:
                return None
            choices = [answer]
            for v in variants:
                if v not in choices:
                    choices.append(v)
                if len(choices) == 4:
                    break
            if len(choices) < 4:
                return None
            prompt = (f"Given an initially empty {discipline} and the "
                      f"following commands, what items are left {label}?"
                      f"<br>{ops_html(ops)}")
            expl = (f"The {discipline} evolves as: {' '.join(states)}<br>"
                    f"Left {label}: {answer}.")
        elif kind.endswith("last_popped"):
            if not popped:
                return None
            answer = popped[-1]
            variants = [other_popped[-1] if other_popped else "?",
                        popped[0], final[0], final[-1]]
            choices = [answer]
            for v in variants:
                if v not in choices:
                    choices.append(v)
                if len(choices) == 4:
                    break
            if len(choices) < 4:
                return None
            prompt = (f"Given an initially empty {discipline} and the "
                      f"following commands, what is the value of x after "
                      f"the last POP?<br>{ops_html(ops)}")
            expl = (f"The {discipline} evolves as: {' '.join(states)}<br>"
                    f"The popped items are {' '.join(popped)}, so the last "
                    f"x is {answer}.")
        else:
            raise ValueError(kind)
        skill = f"Data Structures — {discipline}"
    return {"skill": skill, "prompt": prompt, "choices": choices,
            "answer": choices[0], "explanation": expl}


# --------------------------------------------------------------- traversals
def random_tree(rng, letters):
    """Random binary tree shape over distinct letters; returns Node root."""
    if not letters:
        return None
    root = Node(letters[0])
    rest = letters[1:]
    split = rng.randint(0, len(rest))
    root.left = random_tree(rng, rest[:split])
    root.right = random_tree(rng, rest[split:])
    return root


def q_traversal_reconstruct(rng, kind):
    letters = rng.sample("ABCDEFGHJKLMNPRSTUVXYZ", rng.choice([5, 6, 7]))
    root = random_tree(rng, letters)
    pre, ino, post = preorder(root), inorder(root), postorder(root)
    if kind == "root_from":
        answer = pre[0]
        pool = [c for c in ino if c != answer]
        rng.shuffle(pool)
        choices = [answer] + pool[:3]
        prompt = (f"A binary tree has preorder traversal {pre} and inorder "
                  f"traversal {ino}. What letter is at the root?")
        expl = (f"The root is visited first in preorder, so the root is "
                f"{answer}. (In the inorder traversal it splits the tree "
                f"into left subtree {ino.split(answer)[0] or '(empty)'} and "
                f"right subtree {ino.split(answer)[1] or '(empty)'}.)")
    elif kind == "post_from":
        answer = post
        variants = [pre, ino, post[::-1], pre[::-1]]
        choices = [answer]
        for v in variants:
            if v not in choices:
                choices.append(v)
            if len(choices) == 4:
                break
        if len(choices) < 4:
            return None
        prompt = (f"A binary tree has preorder traversal {pre} and inorder "
                  f"traversal {ino}. What is its postorder traversal?")
        expl = (f"Rebuilding the tree from the two traversals (root "
                f"{pre[0]}, then splitting the inorder sequence) and "
                f"visiting left, right, root gives {post}.")
    else:  # inorder of BST = sorted
        word = "".join(letters)
        bst = build_bst(word)
        answer = inorder(bst)
        variants = [preorder(bst), postorder(bst), answer[::-1], word]
        choices = [answer]
        for v in variants:
            if v not in choices:
                choices.append(v)
            if len(choices) == 4:
                break
        if len(choices) < 4:
            return None
        prompt = (f"Letters are inserted into a binary search tree in the "
                  f"order {word}. What is the inorder traversal?")
        expl = (f"An inorder traversal of a binary search tree visits the "
                f"letters in alphabetical order: {answer}.")
    return {"skill": "Data Structures — tree traversals", "prompt": prompt,
            "choices": choices, "answer": choices[0], "explanation": expl}


def main():
    plan = ([("bst", k) for k in
             ["depth"] * 5 + ["leaves"] * 3 + ["one_child"] * 4 +
             ["two_children"] * 3 + ["at_depth"] * 4 +
             ["inorder", "preorder", "postorder"] * 1 +
             ["parent"] * 2] +
            [("sq", k) for k in
             ["queue_next"] * 4 + ["stack_next"] * 3 +
             ["queue_contents"] * 4 + ["stack_contents"] * 3 +
             ["queue_last_popped"] * 2 + ["stack_last_popped"] * 2 +
             ["both"] * 2] +
            [("trav", k) for k in
             ["root_from"] * 2 + ["post_from"] * 2 + ["bst_inorder"] * 2])
    assert len(plan) == 50, len(plan)
    rng = random.Random(20261216)
    questions, seen = [], set()
    for group, kind in plan:
        for _ in range(10000):
            if group == "bst":
                q = q_bst(rng, kind)
            elif group == "sq":
                q = q_stack_queue(rng, kind)
            else:
                q = q_traversal_reconstruct(rng, kind)
            if q is None or q["prompt"] in seen:
                continue
            seen.add(q["prompt"])
            questions.append({"id": len(questions) + 1, **q})
            break
        else:
            raise AssertionError((group, kind))
    assert len(questions) == 50
    out = Path(__file__).resolve().parent.parent / "data" / "data-structures.json"
    out.write_text(json.dumps(questions, indent=2) + "\n")
    from collections import Counter
    print("questions:", len(questions))
    print(Counter(q["skill"] for q in questions))
    import re
    for q in questions:
        prompt = re.sub(r"<[^>]+>", " ", q["prompt"])
        prompt = re.sub(r"\s+", " ", prompt)
        print(q["id"], q["skill"], "|", prompt[:120], "| answer:", q["answer"])


if __name__ == "__main__":
    main()
