# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Small sums with units, limits, and the value of each input that just fits a limit."""

if __name__ == "__main__":  # this file is a library, so point to the command
    print("Part of compare.py. Run: compare.py --help")
    raise SystemExit(0)

import ast
from fractions import Fraction
import itertools
import math

from comparelib.reading import (InputError, UndefinedValue, check_name, degree, evaluate, formula_unit, is_number,
                                names_in, one_line, parse_formula, parse_unit, read_value, reject_unknown, section,
                                show, unit_text)

MAX_RANGED = 10
MAX_SCAN = 3000


def amount(number, unit):
    return f"{show(number)} {unit_text(unit) if unit else ''}".strip()


def replaced(node, swap):
    """Copy a formula with some names replaced by other nodes."""
    if isinstance(node, ast.Name):
        return swap.get(node.id, node)
    if isinstance(node, ast.BinOp):
        return ast.BinOp(replaced(node.left, swap), node.op, replaced(node.right, swap))
    if isinstance(node, ast.UnaryOp):
        return ast.UnaryOp(node.op, replaced(node.operand, swap))
    if isinstance(node, ast.Call):
        return ast.Call(node.func, [replaced(arg, swap) for arg in node.args], [])
    return node


def written_out(node, values, units):
    """Show a formula with its numbers in place of the names."""
    swap = {name: ast.Name(amount(values[name], units[name])) for name in names_in(node)}
    text = ast.unparse(ast.fix_missing_locations(replaced(node, swap)))
    return text.replace(" * ", " x ")


def quick_sum(text, low=None, high=None):
    """Work out one expression of plain numbers, such as 100 * 12 * 3 + 900."""
    node = parse_formula(text, "sum")
    if names_in(node):
        raise InputError(f"sum: use numbers only, not '{sorted(names_in(node))[0]}'. For names, use kind sum in a file")
    total = evaluate(node, lambda name: None)
    lines = [f"{ast.unparse(node).replace(' * ', ' x ')} = {show(total)}"]
    for limit, is_max in ((high, True), (low, False)):
        if limit is None:
            continue
        gap = total - limit if is_max else limit - total
        word = "maximum" if is_max else "minimum"
        lines.append(f"{'BREAKS' if gap > 0 else 'Within'} the {word} of {show(limit)}: "
                     f"{show(abs(gap))} {'over' if (gap > 0) == is_max else 'under'}" if gap else
                     f"Exactly at the {word} of {show(limit)}")
    return "\n".join(lines)


def read_sums(data, units, whole):
    nodes, limits, all_units = {}, {}, dict(units)
    for name, spec in section(data, "sums").items():
        where = f"sums.{name}"
        check_name(name, "sums")
        if name in all_units:
            raise InputError(f"{where}: this name is used twice")
        if not isinstance(spec, dict) or "formula" not in spec:
            raise InputError(f"{where}: needs a formula")
        reject_unknown(spec, {"unit", "formula", "min", "max"}, where)
        node = parse_formula(spec["formula"], where)
        for used in sorted(names_in(node)):
            if used not in all_units:
                raise InputError(f"{where}: '{used}' is not an input or an earlier sum")
        found, given = formula_unit(node, all_units, where) or {}, parse_unit(spec.get("unit", ""), where)
        if "unit" in spec and found != given:
            raise InputError(f"{where}: the formula gives '{unit_text(found)}', not '{unit_text(given)}'")
        for kind in ("min", "max"):
            if spec.get(kind) is not None:
                if not is_number(spec[kind]):
                    raise InputError(f"{where}: {kind} is a number")
                limits[(name, kind)] = spec[kind]
        nodes[name] = replaced(node, nodes)
        all_units[name] = found
    return nodes, limits, all_units


def just_fits(node, values, key, limit, is_max, whole):
    """The value of one input at which the sum just stays inside the limit, or None."""
    def total(number):
        return evaluate(node, lambda name: number if name == key else values[name])

    def fits(number):
        try:
            return total(number) <= limit if is_max else total(number) >= limit
        except UndefinedValue:
            return False

    base = values[key]
    if degree(node, lambda name: name == key) == 1:
        zero, one = total(Fraction(0)), total(Fraction(1))
        if zero == one:
            return None
        spot = (limit - zero) / (one - zero)
        if key in whole:
            near = [Fraction(n) for n in (math.floor(spot), math.ceil(spot)) if fits(Fraction(n))]
            spot = min(near, key=lambda n: abs(n - spot)) if near else None
        return spot if spot is not None and spot >= 0 else None
    if key not in whole:
        return None
    inside = fits(base)
    for step in range(1, MAX_SCAN + 1):
        for number in (base - step, base + step):
            if number >= 0 and fits(number) != inside:
                return number if not inside else number + (1 if number < base else -1)
    return None


def solve(data):
    reject_unknown(data, {"kind", "decision", "inputs", "sums", "labels", "brief"}, "The file")
    inputs = section(data, "inputs")
    values, units, whole, ranges = {}, {}, set(), {}
    for name, spec in inputs.items():
        check_name(name, "inputs")
        fields = spec if isinstance(spec, dict) else {"base": spec}
        value = read_value(fields, f"inputs.{name}", False, fields.get("whole") is True, declaring=True)
        if value.base is None:
            raise InputError(f"inputs.{name}: a sum needs a number. Ask for it, or give base with low and high")
        values[name], units[name] = value.base, parse_unit(fields.get("unit", ""), name)
        if fields.get("whole") is True:
            whole.add(name)
        if value.low is not None:
            ranges[name] = (value.low, value.high)
    nodes, limits, units = read_sums(data, units, whole)
    if len(ranges) > MAX_RANGED:
        raise InputError(f"At most {MAX_RANGED} inputs with a range")
    facts, results = [], {}
    for name, node in nodes.items():
        total = evaluate(node, values.get)
        text = f"{name} = {written_out(node, values, units)} = {amount(total, units[name])}"
        ends = [evaluate(node, {**values, **dict(zip(ranges, corner))}.get)
                for corner in itertools.product(*ranges.values())] if set(ranges) & names_in(node) else []
        if ends:
            text += f". Across the ranges: {show(min(ends))} to {amount(max(ends), units[name])}"
        facts.append(text)
        results[name] = {"value": total, "low": min(ends) if ends else None, "high": max(ends) if ends else None}
        facts += limit_facts(name, node, values, units, whole, limits, total, ends)
    title = one_line(str(data.get("decision") or "")) or "Sum"
    return {"title": title, "facts": facts, "open": [], "details": [], "notes": [],
            "json": {"sums": results}, "chart": None}


def limit_facts(name, node, values, units, whole, limits, total, ends):
    lines = []
    for kind in ("min", "max"):
        limit = limits.get((name, kind))
        if limit is None:
            continue
        over = total - limit if kind == "max" else limit - total
        side = "over" if kind == "max" else "under"
        if over > 0:
            lines.append(f"{name} BREAKS its {kind} of {amount(limit, units[name])}: {show(over)} {side}")
        else:
            late = [end for end in ends if (end > limit if kind == "max" else end < limit)]
            lines.append(f"{name} is within its {kind} of {amount(limit, units[name])}, with {show(-over)} to spare"
                         + (". Part of the range breaks it" if late else ""))
        for key in sorted(names_in(node)):
            spot = just_fits(node, values, key, limit, kind == "max", whole)
            if spot is None or spot == values[key]:
                continue
            reached = evaluate(node, lambda used, key=key, spot=spot: spot if used == key else values[used])
            lines.append(f"  {key}: now {show(values[key])}. The limit is reached at {amount(spot, units[key])} "
                         f"({name} {show(reached)})")
    return lines
