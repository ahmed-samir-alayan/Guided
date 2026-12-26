# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""The questions that this case raises, one line each, with the lines they come from."""

if __name__ == "__main__":  # this file is a library, so point to the command
    print("Part of decide.py. Run: decide.py --help")
    raise SystemExit(0)

from comparelib.facts import budget_of, find_meeting, on_lines, other_estimates, paid_already, who_said, words_for
from comparelib.harvest import BINDS
from comparelib.reading import show

MAX_QUESTIONS = 18


def build(kind, found, deadlines, signers, has_rank):
    """Return the questions in the order in which a person would think. The least harmful go first when there are too many."""
    lines = lambda *kinds: [line for line, _ in on_lines(found, ".", kinds)][:6]  # noqa: E731
    has = {k for b in found["binds"] for k in b["kinds"]}
    paid, budget, meeting = paid_already(found), budget_of(found), find_meeting(found)
    early = [row for row in deadlines if row.get("early")]
    asked = []

    def ask(name, harm, text, where=(), page=True):
        asked.append({"name": name, "harm": harm, "ask": text, "lines": list(dict.fromkeys(where)), "page": page})

    if has_rank:
        ask("best set", 1, "Correct rank.json (value, must, needs, shared), then run the search command above. What is the best set, what does it bring, "
                           "what is the next best, and which of its assumptions is not true here?")
    if kind in ("choose", "continue") or paid:
        out = f", without the {show(paid['value'])} already paid" if paid else ""
        ask("money ahead", 1, f"What does each option still cost to the very end{out}: every payment, installation, delivery, exit charge, minus what comes back? "
                              "One sum for each option, on the same tax basis as the budget", lines("cost", "discount") + ([budget["line"]] if budget else []))
        ask("break-even", 2, "How many visits, meals, weeks, or pieces earn back the money STILL to spend, and how many are there today? Sum: money still to "
                             "spend / what one brings")
    ask("unlisted option", 1, "Which option did nobody list: a mix, a part of it, a smaller or later start, doing two things together, new terms? What would it cost or "
                              "bring, and why do you take it or leave it?", lines("shared"))
    first = min((row["safe"] for row in deadlines if "safe" in row), default=meeting[0] if meeting else None)
    ask("cheap test", 1 if "test" in has else 3, "Which open question could a free or cheap trial, a call, or a look settle" + (
        f" before {words_for(first)}" if first else "") + "? What result means yes, what has to be kept out of it, when does it end, and are borrowed things back a day "
        "before they stop being free?", lines("test", "average"))
    if "shared" in has:
        ask("sharing", 1, "What do these lines allow to be shared, moved, or changed, and does the best answer change when you use it?", lines("shared"))
    differ = other_estimates(found)
    if differ or "high" in has:
        pairs = "; ".join(f"{title}, {head}: {show(a)} or {show(b)} ({line})" for title, head, a, b, line in differ[:3])
        ask("estimates", 2, "Which number do you use where two differ, and why?" + (f" {pairs}" if pairs else ""), lines("high") if not pairs else [])
    if "average" in has:
        ask("average", 2, "Which average or month is not a normal one, and what is the number without it?", lines("average"))
    if {"must", "needs", "forbid"} & has:
        ask("duties", 1, "What does each of these lines oblige you to do, now or LATER, also when the answer is no or not yet? Name who does it", lines("must", "needs", "forbid"))
    if "silence" in has:
        ask("silence", 1, "What happens if nobody answers or acts, and from which day?", lines("silence"))
    if early:
        ask("before the meeting", 1, f"The meeting comes after the last safe moment ({words_for(early[0]['safe'], early[0]['hour'])}). Who acts before it, and what may "
                                     "that person do alone?", [row["line"] for row in early])
    for line, text in on_lines(found, BINDS["sent"], ("sent",))[:4]:
        who = who_said(found, line, found["lines"].get(line, text)) or "somebody"
        ask(f"the plan of {who}", 2, f"Why does {who}'s plan not work as sent, with its own number? Or say that it does", [line])
    if "claim" in has:
        ask("wrong claim", 2, "Who says something that the numbers do not support, and what is the right number?", lines("claim"))
    for line, text in on_lines(found, BINDS["promise"], ("promise",))[:3]:
        ask("promise", 1, "Does your answer break this promise? Who tells them, what, and by when?", [line])
    if signers:
        ask("signatures", 1, "Who signs each step, at which amount with tax? Is that inside what they may sign alone?", [line for _, _, line in signers])
    weighty = bool(deadlines or signers or len([a for a in found["amounts"] if a["money"]]) > 1)
    if weighty or has_rank:
        ask("what gives way", 2, "What goes first if work, cost, or time runs over, and how much room is left in the tightest limit?", lines("high") if has_rank else [])
    ask("what would change it", 3, "Which one number, that a person can watch, would change the answer? Where does it stand today, and where does the answer turn?")
    need = [row for row in deadlines if row.get("written")]
    if weighty:
        ask("message", 1 if need else 3, "Which message has to go out, to whom, and by when? Name what it needs: contract, clause, item, address, language. "
                                     "Write it as a file of its own", [row["line"] for row in need] + lines("notice"), page=False)
        ask("your request", 3, "Which cheaper or easier thing do you ask the other side for? The message has to ask it too", page=False)
    ask("first step", 1, "Who does what first, and by which day?")
    while len(asked) > MAX_QUESTIONS:
        asked.remove(max(asked, key=lambda q: (q["harm"], asked.index(q))))
    return [{**q, "number": n} for n, q in enumerate(asked, start=1)]


def text_of(asked):
    return [f"{q['number']}. [{q['name']}] {q['ask']}" + (f"  ({', '.join(q['lines'])})" if q["lines"] else "") for q in asked]
