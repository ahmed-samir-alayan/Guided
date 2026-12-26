# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Turn a comparison into facts for the answer, a report, and JSON."""

if __name__ == "__main__":  # this file is a library, so point to the command
    print("Part of compare.py. Run: compare.py --help")
    raise SystemExit(0)

from fractions import Fraction
import math

from comparelib.approval import check_approval
from comparelib.finding import (MAX_RANGED, analyze, domain, gain, limit_key, measure_value,
                                pick, requirement_state, used_keys)
from comparelib.mixing import find_mix, find_mix_if, mix_turns
from comparelib.outlook import joint_flips, outlook, swings
from comparelib.reading import (LIMIT, InputError, Key, UndefinedValue, evaluate, key_name, names, show,
                                unit_text)

SHOWN_FLIPS = 6
ANSWER_HEAD = "FOR THE ANSWER. Take the facts that answer the question, in the user's language. Leave out the rest"


# ---------- output ----------

def with_unit(model, number, name):
    unit = unit_text(model.units[name]) if model.units.get(name) else ""
    return f"{show(number)} {unit}".strip()


def choice_text(choice):
    return " and ".join(choice) + (" (tie)" if len(choice) > 1 else "") if choice else "no passing option"


def unit_name(key):
    return key.name.rsplit(" ", 1)[0] if key.scope == LIMIT else key.name


def roughly(where):
    """'at 909 or less' becomes 'at about 909 or less'."""
    first, _, rest = where.partition(" ")
    return f"{first} about {rest}"


def flip_text(model, item):
    key, value = item["key"], model.values[item["key"]]
    amount = with_unit(model, item["at"], unit_name(key))
    side = "or more" if item["up"] else "or less"
    where = f"at {amount} {side}" if item["inclusive"] else f"{'above' if item['up'] else 'below'} {amount}"
    where = where if item["exact"] else roughly(where)
    if item["distance"]:
        where = f"{where}, {show(Fraction(round(item['distance'] * 1000), 10))}% {'up' if item['up'] else 'down'}"
    if item["tie_at"] is not None:
        where = f"{where} (tie at {show(item['tie_at'])})"
    marks = []
    if value.low is not None:
        marks.append(f"{'INSIDE' if item['inside'] else 'outside'} its range {show(value.low)} to {show(value.high)}")
    if key.scope != LIMIT:
        marks.append(value.evidence or "evidence not marked")
    note = f" [{'; '.join(marks)}]" if marks else ""
    return f"- {key_name(key)}: now {show(value.base)}. {where[0].upper()}{where[1:]} -> {choice_text(item['to'])}{note}"


def table(model, result):
    limits = {}
    for req in model.requirements:
        limit = req.limit if req.kind == "must" else (req.limit or show(model.values[Key(LIMIT, req.label)].base))
        text = f"must be {show(limit)}" if req.kind == "must" else f"{req.kind} {limit}"
        limits[req.measure] = ", ".join(filter(None, [limits.get(req.measure), text]))
    heads = []
    for measure in model.measures:
        unit = unit_text(model.units[measure]) if model.units[measure] else ""
        detail = ", ".join(filter(None, [unit, limits.get(measure)]))
        heads.append(f"{measure} ({detail})" if detail else measure)
    rows = [["Option"] + heads + ["Result"], ["---"] * (len(heads) + 2)]
    ordered = result["passing"] + [o for o in model.options if o not in result["passing"]]
    for option in ordered:
        cells = [show(measure_value(model, result["values"], option, measure)) for measure in model.measures]
        rows.append([option] + cells + [row_result(model, result, option)])
    return ["| " + " | ".join(cell.replace("|", "/") for cell in row) + " |" for row in rows]


def row_result(model, result, option):
    if result["states"][option] == "pass":
        mixed = result.get("mix") and result["mix"]["declared"]
        return ("best alone" if mixed else "PICK") if result["pick"] == (option,) else ("tie" if option in result["pick"] else "passes")
    wanted = result["states"][option]
    found = [req.measure for req in model.requirements
             if requirement_state(model, result["values"], option, req) == wanted]
    if wanted == "unknown" and measure_value(model, result["values"], option, model.goal) is None:
        found = [model.goal] + found
    return f"{'fails' if wanted == 'fail' else 'unproven'}: {', '.join(dict.fromkeys(found))}"


def range_text(model, item):
    name, texts = item["key"].name, []
    for start, start_in, end, end_in in item["ranges"]:
        if name in model.whole:
            start = Fraction(math.ceil(start) if start_in else math.floor(start) + 1)
            end = None if end is None else Fraction(math.floor(end) if end_in else math.ceil(end) - 1)
            start_in = end_in = True
            if end is not None and end < start:
                continue
        low = f"{show(start)} or more" if start_in else f"above {show(start)}"
        high = "" if end is None else (f"{show(end)} or less" if end_in else f"below {show(end)}")
        floor = domain(model, item["key"], None)[0]
        texts.append((high or "any value") if start == floor else (f"{low} and {high}" if high else low))
    return " or ".join(texts)


def unknown_text(model, item, result=None):
    waiting = result and result["mix_if"] and item["option"] in result["mix_if"]["pair"]
    head = f"- {item['option']}: {names(item['missing'])} unknown. "
    if item["ranges"]:
        unit = unit_text(model.units[item["key"].name]) if model.units[item["key"].name] else ""
        return f"{head}It wins if {item['key'].name} is {range_text(model, item)} {unit}".rstrip()
    if not item["could_win"] and waiting:
        return head + "Alone it does not win, but a better mix waits for it"
    if not item["could_win"]:
        return head + "It cannot become the pick, so do not spend time on it"
    if item["ranges"] is None and item["saves"] is not None:
        return f"{head}If confirmed it wins, better by {with_unit(model, item['saves'], model.goal)}"
    numbers = [key for key in item["missing"] if not any(
        req.kind == "must" and req.measure == key.name for req in model.requirements)]
    if not numbers:
        return head + "If confirmed it wins"
    return head + "Cannot solve for this yet. Give all but one of the numbers, or a base with low and high"


def rechosen_text(item):
    return (f"- {item['option']}, {item['measure']}: {item['step']} goes from {show(item['low'])} to "
            f"{show(item['high'])} across the ranges. If it is decided up front, make it an input with one number "
            "per option, and add what a shortage costs. If it can change as you go, set \"adjusts\" on the measure")


def cost_text(model, cost):
    line = f"- {cost['requirement'].label}: without it the pick is {choice_text(cost['to'])}"
    if cost["saves"] is not None:
        line += f", better by {with_unit(model, cost['saves'], model.goal)}"
    return line


def headline(model, result):
    mix = result["mix"]
    if mix and mix["declared"]:
        return [f"Pick: a mix, {mix_text(model, mix, result['values'])}, {model.want} {model.goal}"]
    if not result["pick"]:
        return ["Pick: none. No option is proven to pass every requirement"]
    if len(result["pick"]) > 1:
        return [f"Pick: tie between {' and '.join(result['pick'])}. Decide on something other than {model.goal}"]
    choice = result["pick"][0]
    lines = [f"Pick: {choice}, {model.want} {model.goal} among options that pass"]
    if len(result["passing"]) > 1:
        second = result["passing"][1]
        margin = gain(model, result["values"], choice, second)
        other = abs(measure_value(model, result["values"], second, model.goal))
        share = f" ({show(Fraction(round(margin / other * 1000), 10))}%)" if other else ""
        lines.append(f"Margin: {with_unit(model, margin, model.goal)}{share} better than {second}")
    else:
        lines.append("Margin: none to report. It is the only option that passes")
    return lines


def corner_lines(model, result):
    corners = result["corners"]
    if corners["ranged"] > MAX_RANGED:
        return [f"Low/high combinations skipped: more than {MAX_RANGED} ranges"]
    if not corners["checked"]:
        return []
    line = (f"Low/high combinations (not odds): {result['pick'][0]} is best in "
            f"{corners['leads']} of {corners['checked']}")
    if corners["fails"]:
        line += f", and breaks a requirement in {corners['fails']}"
    if corners["spread"][0] != corners["spread"][1]:
        low, high = corners["spread"]
        line += f". Its {model.goal} runs from {show(low)} to {with_unit(model, high, model.goal)}"
    if corners["worst"]:
        worst = corners["worst"]
        spot = ", ".join(f"{key_name(key)} {show(number)}" for key, number in worst["at"].items())
        line += f". Worst case {with_unit(model, worst['loss'], model.goal)} behind {worst['best']} ({spot})"
    return [line]


def evidence_line(model):
    given = [(key, model.values[key]) for key in used_keys(model) if key.scope != LIMIT]
    known = [(key, value) for key, value in given if value.base is not None]
    groups = {mark: [key for key, value in known if value.evidence == mark] for mark in ("observed", "inferred", "")}
    line = (f"Evidence: {len(groups['observed'])} observed, {len(groups['inferred'])} inferred, "
            f"{len(groups[''])} not marked, {len(given) - len(known)} unknown")
    return [line]


# ---------- facts for the answer ----------

def versus(model, amount, other):
    """'1,116 USD less than Other' for a positive lead on a lowest goal."""
    better = "less" if model.want == "lowest" else "more"
    return f"{with_unit(model, amount, model.goal)} {better} than {other}"


def misses(model, values, option):
    """Say by how much an option breaks each requirement."""
    found = []
    for req in model.requirements:
        if requirement_state(model, values, option, req) != "fail":
            continue
        value = measure_value(model, values, option, req.measure)
        if req.kind == "must":
            found.append(f"{req.measure} is {show(value)} but must be {show(req.limit)}")
        else:
            limit = values[limit_key(model, option, req)]
            side = "over the maximum" if req.kind == "max" else "under the minimum"
            found.append(f"{req.measure} is {with_unit(model, value, req.measure)}, "
                         f"{show(abs(value - limit))} {side} of {show(limit)}")
    return found


def main_flip(model, result):
    """The flip a reader should hear about: inside a range, then a ranged input, then a shared one."""
    usable = [f for f in result["flips"] if f["key"].scope != LIMIT]
    order = sorted(usable, key=lambda f: (not f["inside"], model.values[f["key"]].low is None,
                                          f["key"].scope is not None, f["distance"] is None, f["distance"] or 0))
    return order[0] if order else None


def sentence(text):
    return text[:1].upper() + text[1:]


def mix_turn_facts(model, result):
    mix, lines = result["mix"], []
    key = mix["key"]
    for turn in result["mix_turns"]:
        unit = with_unit(model, turn["at"], key.name)
        lines.append(f"Where it turns: {key.name} is expected at {show(result['values'][key])}. "
                     f"Going {'up' if turn['up'] else 'down'}, {turn['to']} becomes better at "
                     f"{'' if turn['exact'] else 'about '}{unit}"
                     + (". That is INSIDE the given range" if turn["inside"] else ""))
    return lines or [f"The mix stays ahead at every {key.name} tried, up to 3 times the expected value"]


def flip_fact(model, result):
    found = main_flip(model, result)
    if not found:
        return ["No single number in this file changes the pick. Say that it is not a close call"]
    key, choice = found["key"], result["pick"][0]
    now = result["values"][key]
    unit = unit_name(key)
    edge = "or more" if found["up"] else "or less"
    point = (f"at {with_unit(model, found['at'], unit)} {edge}" if found["inclusive"] else
             f"{'above' if found['up'] else 'below'} {with_unit(model, found['at'], unit)}")
    point = point if found["exact"] else roughly(point)
    far = f", {show(Fraction(round(found['distance'] * 1000), 10))}%" if found["distance"] else ""
    gap = with_unit(model, abs(found["at"] - now), unit)
    line = (f"Where it turns: {key_name(key)} is expected at {with_unit(model, now, unit)}, on the side of {choice}. "
            f"{sentence(point)} the answer becomes {choice_text(found['to'])}. That is {gap} away{far}")
    value = model.values[key]
    if value.low is not None:
        line += (f". The turn is {'INSIDE' if found['inside'] else 'outside'} the given range "
                 f"({show(value.low)} to {show(value.high)})")
    lines = [line]
    if found["inside"]:
        end = value.high if found["up"] else value.low
        trial = {**result["values"], key: end}
        behind = gain(model, trial, choice, found["to"][0]) if found["to"] else None
        at_end = pick(model, trial)
        if at_end and at_end != found["to"] and choice not in at_end:
            lines[0] += f". Further on it changes again: at {show(end)} the best is {choice_text(at_end)}"
            behind = gain(model, trial, choice, at_end[0])
            found = {**found, "to": at_end}
        if behind is not None and behind < 0:
            lines.append(f"If {key_name(key)} is {show(end)}, {choice} ends "
                         f"{with_unit(model, -behind, model.goal)} worse than {found['to'][0]}")
        other = next((f for f in result["flips"] if f["key"] == key and f["up"] != found["up"] and f["inside"]), None)
        if other:
            lines.append(f"It also turns on the other side: at {with_unit(model, other['at'], unit)} "
                         f"{'or more' if other['up'] else 'or less'} the answer becomes {choice_text(other['to'])}")
    return lines


def excluded_facts(model, result):
    """Options that would win on the goal but break a requirement."""
    values, lines = result["values"], []
    if not result["pick"]:
        for option in model.options:
            missed = misses(model, values, option)
            if missed:
                lines.append(f"{option} is out: {'; '.join(missed)}")
        return lines
    choice = result["pick"][0]
    mix = result["mix"] if result["mix"] and result["mix"]["declared"] else None
    near = {model.family.get(option) for option in (mix["pair"] if mix else (choice,))}
    for option in model.options:
        if model.family.get(option) in near and model.family.get(option) != option:
            continue  # another size of the same offer
        lead = gain(model, values, option, choice)
        missed = misses(model, values, option)
        if missed and lead is not None and lead > 0:
            lines.append(f"{option} would be {versus(model, lead, choice)}, but it is out: {'; '.join(missed)}. "
                         "Anyone who asks for it anyway must say that it breaks this")
    return lines


def approval_fact(model, result):
    found = result["approval"]
    if not result["pick"] and not (result["mix"] and result["mix"]["declared"]):
        return []
    amount = f"{found['option']} at {with_unit(model, result['amount'], model.goal)}"
    if not found["known"]:
        return [f"Approval: not in the file. Say who must approve {amount}, or ask who does"]
    if found["covered"]:
        on_file = found["on_file"]
        line = f"Approval: the yes from {on_file['by']} covers {amount}"
        if on_file["covers"]:
            line += f". Check that the scope is still the same: {on_file['covers']}"
    else:
        reasons = [reason if isinstance(reason, str) else
                   f"{show(reason[1])} over the approved limit of {with_unit(model, reason[2], model.goal)}"
                   for reason in found["reasons"]]
        who = " and ".join(found["who"]) or ("nobody in the file may approve this amount" if found["nobody"]
                                             else "the person who controls this spending")
        line = f"Approval: {amount} is NOT approved. It needs a new yes from {who}, because {'; '.join(reasons)}"
    if found["watch"]:
        line += (f". At the high end it reaches {with_unit(model, found['high'], model.goal)}, "
                 f"which needs {found['watch']}")
    return [line]


def mix_text(model, mix, values):
    first, second = mix["pair"]
    rest = values[mix["key"]] - mix["amount"]
    return (f"{with_unit(model, mix['amount'], mix['key'].name)} with {first} and "
            f"{with_unit(model, rest, mix['key'].name)} with {second}")


def mix_fact(model, result):
    mix = result["mix"]
    if not mix:
        return []
    text = f"{mix_text(model, mix, result['values'])}: {with_unit(model, mix['total'], model.goal)}"
    saves = "" if mix["better_by"] is None else f", {versus(model, mix['better_by'], result['pick'][0] + ' alone')}"
    if mix["declared"]:
        return [f"The best answer is a mix: {text}{saves}"]
    return [f"An option nobody listed: {text}{saves}. Use it only if {mix['key'].name} can be divided"]


def mix_if_fact(model, result):
    mix = result["mix_if"]
    if not mix:
        return []
    best = result["mix"]["total"] if result["mix"] else (
        measure_value(model, result["values"], result["pick"][0], model.goal) if result["pick"] else None)
    gain_text = "" if best is None else (
        f", {with_unit(model, abs(best - mix['total']), model.goal)} better than the best confirmed answer")
    divided = "" if mix["declared"] else f", and only if {mix['key'].name} can be divided"
    return [f"Not confirmed yet, but better: {mix_text(model, mix, result['values'])}: "
            f"{with_unit(model, mix['total'], model.goal)}{gain_text}. It waits for {names(mix['missing'])}{divided}. "
            "Ask for that before signing anything else"]


def scenario_facts(model, result):
    view = result["outlook"]
    if not view:
        return []
    lines = []
    shown = lambda option: "the mix" if option is None else option  # noqa: E731
    if view["average"] and view["leader"]:
        best = view["leader"][0]
        lines.append(f"With the chances given, {shown(best)} is best on average: "
                     f"{with_unit(model, view['average'][best], model.goal)}")
    if len(view["safest"]) == 1 and len(view["worst"]) > 1:
        safe = view["safest"][0]
        gap = view["worst"][safe]
        line = f"Smallest worst case: {shown(safe)}. " + (
            f"In no scenario is it more than {with_unit(model, gap, model.goal)} behind the best choice" if gap else
            "It is the best choice in every scenario")
        mixed = result["mix"] and result["mix"]["declared"]
        rival = None if mixed else (result["pick"][0] if result["pick"] else safe)  # None stands for the mix
        if rival in view["worst"] and rival != safe:
            line += f" ({shown(rival)}: up to {with_unit(model, view['worst'][rival], model.goal)} behind)"
        lines.append(line)
    return lines


def answer_facts(model, result):
    lines = []
    declared = result["mix"] and result["mix"]["declared"]
    if len(result["pick"]) == 1:
        choice = result["pick"][0]
        line = f"{choice}: {with_unit(model, measure_value(model, result['values'], choice, model.goal), model.goal)}"
        if len(result["passing"]) > 1:
            second = result["passing"][1]
            line += f", {versus(model, gain(model, result['values'], choice, second), second)}, the next best"
        else:
            line += ". It is the only option that passes every requirement"
        if not declared:
            lines.append(line)
    elif not result["pick"]:
        lines.append("No option is proven to pass every requirement")
    lines = mix_fact(model, result) + lines if declared else lines + mix_fact(model, result)
    lines += mix_if_fact(model, result)
    if declared:
        lines += mix_turn_facts(model, result)
    elif len(result["pick"]) == 1:
        lines += flip_fact(model, result)
    lines += scenario_facts(model, result) + excluded_facts(model, result) + approval_fact(model, result)
    lines.append("Never in a message to an outside party: limits, budget, approval, the other options, their prices, "
                 "or how pressed you are")
    return lines


# ---------- the whole report ----------

def swing_lines(model, result):
    if not result["swings"]:
        return []
    lines = ["", "Which range matters most (lead of the pick when one input moves)"]
    for item in result["swings"]:
        low, high = (("breaks a requirement or has no rival" if value is None else show(value))
                     for value in item["lead"])
        lines.append(f"- {key_name(item['key'])} {show(item['low'])} to {show(item['high'])}: "
                     f"lead goes from {low} to {high}")
    return lines


def scenario_lines(model, result):
    view = result["outlook"]
    if not view:
        return []
    chances = [f" ({show(case.chance * 100)}%)" if case.chance is not None else "" for case in view["cases"]]
    heads = [case.name + chance for case, chance in zip(view["cases"], chances)]
    extra = (["average"] if view["average"] else []) + ["worst gap to the best"]
    rows = [["Scenario: " + model.goal] + heads + extra, ["---"] * (len(heads) + 1 + len(extra))]
    for option, cells in view["rows"].items():
        shown = [show(score) if state == "pass" else ("unproven" if state == "unknown" else f"breaks {', '.join(broken)}")
                 for state, score, broken in cells]
        tail = [show(view["average"].get(option))] if view["average"] else []
        tail.append(show(view["worst"][option]) if option in view["worst"] else "not safe in all")
        rows.append(["Mix" if option is None else option] + shown + tail)
    return ["", *("| " + " | ".join(cell.replace("|", "/") for cell in row) + " |" for row in rows)]


def joint_lines(model, result):
    joint = result["joint"]
    if not joint:
        return []
    name, other = key_name(joint["key"]), key_name(joint["other"])
    lines = ["", f"Two inputs together: where {name} flips the pick, when {other} changes"]
    for row in joint["rows"]:
        found = row["flip"]
        text = (f"{'from' if found['inclusive'] else ('above' if found['up'] else 'below')} {show(found['at'])}"
                f" to {choice_text(found['to'])}") if found else "no flip"
        lines.append(f"- {other} {show(row['at'])}: pick {choice_text(row['pick'])}, {text}")
    return lines


def side_lines(model, result):
    if not result["side"]:
        return []
    lines = ["", "Side sums"]
    for name, unit, numbers in result["side"]:
        each = ", ".join(f"{option} {show(number)}" for option, number in numbers.items())
        lines.append(f"- {name} ({unit_text(unit)}): {each}")
    return lines


def study(model):
    """Run every part of the comparison once."""
    result = analyze(model)
    values, single = result["values"], len(result["pick"]) == 1
    swing = swings(model, values, result["pick"][0]) if single else []
    mix = find_mix(model, values, result["pick"])
    result = {**result, "swings": swing, "mix": mix, "mix_if": find_mix_if(model, values, result["pick"], mix), "outlook": outlook(model, values, mix, swing),
              "mix_turns": mix_turns(model, values, mix) if mix and mix["declared"] else [],
              "joint": joint_flips(model, values, result["flips"], swing) if single else None,
              "side": side_sums(model, values)}
    if mix and mix["declared"]:
        label, amount, high = f"the mix of {' and '.join(mix['pair'])}", mix["total"], None
        scores = [cells[1] for cells in result["outlook"]["rows"].get(None, []) if cells[1] is not None] \
            if result["outlook"] else []
        high = max(scores) if scores else None
    elif result["pick"]:
        label = result["pick"][0]
        amount = measure_value(model, values, label, model.goal)
        high = result["corners"].get("spread", (None, None))[1]
    else:
        label, amount, high = "", None, None
    approval = check_approval(model.approval, label, amount, high)
    extra = []
    if mix and not mix["declared"]:
        extra.append(f"a mix of {' and '.join(mix['pair'])} would be better. Set split to \"{mix['key'].name}\" if it "
                     "can be divided, or to false")
    if result["mix_if"]:
        waiting = result["mix_if"]
        extra.append(f"a better mix of {' and '.join(waiting['pair'])} waits for {names(waiting['missing'])}")
    if mix and mix["declared"]:
        result = {**result, "open": [reason for reason in result["open"] if "own range" not in reason
                                     and "combinations" not in reason]}
        extra += [f"inside its own range, {mix['key'].name} can make {turn['to']} better"
                  for turn in result["mix_turns"] if turn["inside"]]
    return {**result, "approval": approval, "amount": amount, "open": result["open"] + extra}


def side_sums(model, values):
    found = []
    for name, node, unit in model.side:
        numbers = {}
        for option in model.options:
            def lookup(used, option=option):
                if used in model.measures:
                    return measure_value(model, values, option, used)
                return values[Key(None if used in model.shared else option, used)]
            try:
                numbers[option] = evaluate(node, lookup)
            except UndefinedValue as exc:
                raise InputError(f"side.{name}, {option}: {exc}") from exc
        found.append((name, unit, numbers))
    return found


def render(model, result, show_all):
    lines = [f"Decision: {model.decision}"] + headline(model, result)
    reasons = result["open"]
    lines.append("Settled: yes" if not reasons else "Settled: no, because " + "; ".join(reasons))
    lines += ["", ANSWER_HEAD]
    lines += [f"{number}. {text}" for number, text in enumerate(answer_facts(model, result), start=1)]
    lines += ["", "DETAILS. Do not paste", *table(model, result)]
    if result["rechosen"]:
        lines += ["", "Decided now, or adjusted as you go?"] + [rechosen_text(item) for item in result["rechosen"]]
    if result["unknowns"]:
        lines += ["", "Unknowns"] + [unknown_text(model, item, result) for item in result["unknowns"]]
    lines += scenario_lines(model, result) + swing_lines(model, result)
    if len(result["pick"]) == 1:
        shown = result["flips"] if show_all else result["flips"][:SHOWN_FLIPS]
        lines += ["", f"What flips the {'best single option' if result['mix'] and result['mix']['declared'] else 'pick'} (one change at a time)"] + [flip_text(model, f) for f in shown]
        hidden = len(result["flips"]) - len(shown)
        if hidden:
            lines.append(f"- {hidden} more, further away. Use --all")
        if result["steady"] and show_all:
            lines.append(f"- No flip found from: {names(result['steady'])}")
        elif result["steady"]:
            lines.append(f"- No flip found from the other {len(result['steady'])} value(s)")
    lines += joint_lines(model, result)
    if result["costs"]:
        lines += ["", "What each hard requirement costs"] + [cost_text(model, cost) for cost in result["costs"]]
    lines += side_lines(model, result)
    lines += [""] + corner_lines(model, result) + evidence_line(model)
    return "\n".join(lines + [f"Note: {note}" for note in model.notes])


def plain(number):
    if number is None or isinstance(number, bool):
        return number
    return number.numerator if number.denominator == 1 else float(number)


def as_json(model, result):
    values = result["values"]
    return {
        "decision": model.decision,
        "goal": {"measure": model.goal, "want": model.want, "unit": unit_text(model.units[model.goal])},
        "pick": list(result["pick"]),
        "settled": not result["open"],
        "why_not_settled": result["open"],
        "options": {option: {
            "state": result["states"][option], "result": row_result(model, result, option),
            "measures": {m: plain(measure_value(model, values, option, m)) for m in model.measures},
        } for option in model.options},
        "unknowns": [{"option": u["option"], "missing": [key_name(k) for k in u["missing"]],
                      "could_win": u["could_win"], "says": unknown_text(model, u, result)[2:]} for u in result["unknowns"]],
        "flips": [{"input": key_name(f["key"]), "now": plain(values[f["key"]]), "at": plain(f["at"]),
                   "direction": "up" if f["up"] else "down", "inclusive": f["inclusive"], "to": list(f["to"]),
                   "distance": plain(f["distance"]), "inside_range": f["inside"], "exact": f["exact"]} for f in result["flips"]],
        "rechosen": [{**item, "low": plain(item["low"]), "high": plain(item["high"])} for item in result["rechosen"]],
        "no_flip": [key_name(key) for key in result["steady"]],
        "requirement_costs": [{"requirement": c["requirement"].label, "to": list(c["to"]),
                               "better_by": plain(c["saves"])} for c in result["costs"]],
        "combinations": {**{name: result["corners"].get(name) for name in ("checked", "leads", "fails")},
                         "pick_spread": [plain(n) for n in result["corners"].get("spread", ())]},
        "facts": answer_facts(model, result),
        "mix": mix_json(model, result, result["mix"]),
        "mix_if_confirmed": mix_json(model, result, result["mix_if"]),
        "scenarios": scenarios_json(model, result),
        "swings": [{"input": key_name(i["key"]), "low": plain(i["low"]), "high": plain(i["high"]),
                    "lead": [plain(n) for n in i["lead"]]} for i in result["swings"]],
        "side": {name: {option: plain(n) for option, n in numbers.items()} for name, _, numbers in result["side"]},
        "approval": {name: result["approval"].get(name) for name in ("known", "covered", "who", "watch")},
        "notes": list(model.notes),
    }


def mix_json(model, result, mix):
    if not mix:
        return None
    rest = result["values"][mix["key"]] - mix["amount"]
    waits = {"waits_for": [key_name(key) for key in mix["missing"]]} if "missing" in mix else {}
    return {**waits, "split": mix["key"].name, "declared": mix["declared"], "total": plain(mix["total"]),
            "better_by": plain(mix["better_by"]), "parts": dict(zip(mix["pair"], (plain(mix["amount"]), plain(rest))))}


def scenarios_json(model, result):
    view = result["outlook"]
    if not view:
        return None
    label = lambda option: "Mix" if option is None else option  # noqa: E731
    return {"names": [case.name for case in view["cases"]],
            "options": {label(option): [plain(cell[1]) if cell[0] == "pass" else None for cell in cells]
                        for option, cells in view["rows"].items()},
            "worst_gap": {label(option): plain(size) for option, size in view["worst"].items()},
            "smallest_worst_gap": [label(option) for option in view["safest"]],
            "average": {label(option): plain(score) for option, score in view["average"].items()}}
