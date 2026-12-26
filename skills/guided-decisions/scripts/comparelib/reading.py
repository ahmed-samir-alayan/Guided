# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Read a comparison file: values, formulas, units, and hard requirements."""

if __name__ == "__main__":  # this file is a library, so point to the command
    print("Part of compare.py. Run: compare.py --help")
    raise SystemExit(0)

import ast
from dataclasses import dataclass, field
import difflib
from fractions import Fraction
import itertools
import json
import math
from typing import Any, Dict, FrozenSet, NamedTuple, Optional, Tuple
import unicodedata

MAX_NUMBER = Fraction(10) ** 18
MAX_FORMULA = 3000
MAX_OPTIONS = 20
LIMIT = "limit"       # scope name for the numbers inside min and max
FUNCTIONS = {"ceil", "floor", "min", "max"}
EVIDENCE = {"observed", "inferred"}


class InputError(ValueError):
    """The input cannot be compared as written."""


class UndefinedValue(InputError):
    """A formula has no value at this point, such as a division by zero."""


class Key(NamedTuple):
    scope: Optional[str]  # None for shared, an option name, or LIMIT
    name: str


@dataclass(frozen=True)
class Value:
    base: Any
    low: Optional[Fraction] = None
    high: Optional[Fraction] = None
    source: str = ""
    evidence: str = ""


@dataclass(frozen=True)
class Requirement:
    measure: str
    kind: str       # min, max, or must
    limit: Any      # a Key-able input name, True/False, or None when stored under LIMIT

    @property
    def label(self):
        return f"{self.measure} {self.kind}"


@dataclass(frozen=True)
class Model:
    decision: str
    goal: str
    want: str
    units: Dict[str, str]
    whole: FrozenSet[str]
    possible: Dict[str, Tuple[Optional[Fraction], Optional[Fraction]]]
    shared: FrozenSet[str]
    measures: Tuple[str, ...]
    formulas: Dict[Tuple[str, str], Any]  # (option, measure) -> ast node
    own_formulas: Tuple[Tuple[str, str], ...]
    requirements: Tuple[Requirement, ...]
    options: Tuple[str, ...]
    values: Dict[Key, Value]
    adjusts: Dict[str, FrozenSet[str]]  # measure -> options that may re-choose a quantity later
    notes: Tuple[str, ...]
    scenarios: Tuple["Scenario", ...] = ()
    split: Any = None                    # an input name, False, or None when nobody said
    approval: Any = None                 # see authority.py
    side: Tuple[Tuple[str, Any], ...] = ()  # extra sums shown for each option
    family: Dict[str, str] = field(default_factory=dict)  # option -> the option it is a size of


@dataclass(frozen=True)
class Scenario:
    name: str
    changes: Dict[Key, Any]
    chance: Optional[Fraction] = None


# ---------- reading ----------

def show(number):
    if number is None:
        return "?"
    if isinstance(number, bool):
        return "yes" if number else "no"
    if number.denominator == 1:
        return f"{number.numerator:,}"
    size = abs(number)
    places = 2 if size >= 100 else (4 if size >= Fraction(1, 100) else 8)
    return f"{float(number):,.{places}f}".rstrip("0").rstrip(".")


def key_name(key):
    return key.name if key.scope in (None, LIMIT) else f"{key.name} of {key.scope}"


def names(keys):
    return ", ".join(key_name(key) for key in keys)


def exact_number(text):
    mantissa, _, exponent = text.lower().partition("e")
    if len(mantissa) > 40 or (exponent and abs(int(exponent)) > 30):
        raise InputError(f"Number out of range: {text[:40]}")
    number = Fraction(text)
    if abs(number) > MAX_NUMBER:
        raise InputError(f"Number out of range: {text[:40]}")
    return number


def reject_constant(text):
    raise InputError(f"{text} is not a usable number. Use null for an unknown value")


def unique_fields(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise InputError(f"Duplicate JSON field: {key}")
        fields[key] = value
    return fields


def parse_json(text):
    try:
        data = json.loads(text, object_pairs_hook=unique_fields, parse_int=exact_number,
                          parse_float=exact_number, parse_constant=reject_constant)
    except json.JSONDecodeError as exc:
        raise InputError(f"Not valid JSON: {exc}") from exc
    except RecursionError as exc:
        raise InputError("The JSON is nested too deeply") from exc
    if not isinstance(data, dict):
        raise InputError("Expected a JSON object. Run --example to see one")
    return data


def one_line(text):
    """Keep given text on one line, so it cannot look like a line of the report."""
    return " ".join("".join(" " if unicodedata.category(char) == "Cc" else char for char in text).split())


def expand_sizes(name, raw):
    """Turn {"blocks": {"try": [3, 4]}} into one option for each size that could be committed to."""
    if not isinstance(raw, dict):
        return [(name, raw)]
    tried = {field: value["try"] for field, value in raw.items() if isinstance(value, dict) and "try" in value}
    for field, sizes in tried.items():
        if set(raw[field]) != {"try"} or not isinstance(sizes, list) or not sizes or not all(map(is_number, sizes)):
            raise InputError(f"options.{name}.{field}: try is a list of numbers, such as {{\"try\": [3, 4, 5]}}")
        if len(set(sizes)) != len(sizes):
            raise InputError(f"options.{name}.{field}: try lists a size twice")
    if math.prod(len(sizes) for sizes in tried.values()) > MAX_OPTIONS:
        raise InputError(f"options.{name}: try gives more than {MAX_OPTIONS} sizes. Use fewer")
    found = []
    for sizes in itertools.product(*tried.values()):
        chosen = dict(zip(tried, sizes))
        label = ", ".join(f"{field} {show(size)}" for field, size in chosen.items())
        found.append((f"{name} ({label})" if label else name, {**raw, **chosen}))
    return found


def read_options(data):
    """Return the options under clean one-line names."""
    options = {}
    given = [pair for name, raw in section(data, "options").items() for pair in expand_sizes(one_line(name), raw)]
    for name, raw in given:
        if not name:
            raise InputError("options: every option needs a name")
        if name in options:
            raise InputError(f"options: two options are named '{name}'")
        if name == LIMIT:
            raise InputError(f"Name the option something other than '{LIMIT}'")
        options = {**options, name: raw}
    if len(options) > MAX_OPTIONS:
        raise InputError(f"At most {MAX_OPTIONS} options. Drop the ones nobody would choose")
    return options


def section(data, name, where="The file"):
    value = data.get(name)
    if not isinstance(value, dict) or not value:
        raise InputError(f"{where} needs a '{name}' object. Run --example to see one")
    return value


def reject_unknown(fields, allowed, where):
    for field in fields:
        if field not in allowed:
            close = difflib.get_close_matches(field, sorted(allowed), n=1)
            hint = f" Did you mean '{close[0]}'?" if close else f" Allowed: {', '.join(sorted(allowed))}"
            raise InputError(f"{where}: unknown field '{field}'.{hint}")


def is_number(value):
    return isinstance(value, Fraction)


def read_value(raw, where, boolean, whole=False, declaring=False):
    fields = raw if isinstance(raw, dict) else {"base": raw}
    allowed = {"base", "low", "high", "source", "evidence", "unit"}
    reject_unknown(fields, allowed | {"whole", "possible"} if declaring else allowed, where)
    if "base" not in fields:
        raise InputError(f"{where}: add 'base', or null when it is unknown")
    base, low, high = fields["base"], fields.get("low"), fields.get("high")
    if boolean:
        if base is not None and not isinstance(base, bool):
            raise InputError(f"{where}: expected true, false, or null")
        if low is not None or high is not None:
            raise InputError(f"{where}: a yes/no value has no low or high")
    else:
        for number in (base, low, high):
            if number is not None and not is_number(number):
                raise InputError(f"{where}: expected a number or null, without quotes or units")
            if whole and number is not None and number.denominator != 1:
                raise InputError(f"{where}: marked whole, but {show(number)} is not a whole number")
        if (low is None) != (high is None):
            raise InputError(f"{where}: give both low and high, or neither")
        if low is not None and (base is None or not low <= base <= high):
            raise InputError(f"{where}: needs low <= base <= high")
    evidence, source = fields.get("evidence") or "", fields.get("source") or ""
    if evidence and (not isinstance(evidence, str) or evidence not in EVIDENCE):
        raise InputError(f"{where}: evidence is observed or inferred. Use null for a value nobody has")
    if not isinstance(source, str):
        raise InputError(f"{where}: source must be text")
    return Value(base, low, high, source, evidence)


# ---------- formulas ----------

def parse_formula(text, where):
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_FORMULA:
        raise InputError(f"{where}: formula must be text of 1 to {MAX_FORMULA} characters")
    try:
        node = ast.parse(text.strip(), mode="eval").body
        check_node(node, where)
    except (SyntaxError, ValueError, RecursionError, MemoryError) as exc:
        if isinstance(exc, InputError):
            raise
        raise InputError(f"{where}: cannot read the formula '{text}'") from exc
    return node


def check_node(node, where):
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
        check_node(node.left, where)
        check_node(node.right, where)
    elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        check_node(node.operand, where)
    elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:
        count = len(node.args)
        if node.func.id not in FUNCTIONS or not (count == 1 if node.func.id in {"ceil", "floor"} else count > 1):
            raise InputError(f"{where}: use ceil(x), floor(x), min(x, y), or max(x, y)")
        for arg in node.args:
            check_node(arg, where)
    elif isinstance(node, ast.Constant) and type(node.value) in (int, float):
        exact_number(repr(node.value))
    elif not isinstance(node, ast.Name):
        raise InputError(f"{where}: a formula may use names, numbers, + - * / ( ), ceil, floor, min, max")


def names_in(node):
    if isinstance(node, ast.Call):
        return set().union(*(names_in(arg) for arg in node.args))
    if isinstance(node, ast.BinOp):
        return names_in(node.left) | names_in(node.right)
    if isinstance(node, ast.UnaryOp):
        return names_in(node.operand)
    return {node.id} if isinstance(node, ast.Name) else set()


def step_nodes(node):
    """Return the ceil and floor parts of a formula: quantities somebody has to choose."""
    if isinstance(node, ast.Call):
        inner = [step for arg in node.args for step in step_nodes(arg)]
        return [node] if node.func.id in {"ceil", "floor"} else inner
    if isinstance(node, ast.BinOp):
        return step_nodes(node.left) + step_nodes(node.right)
    return step_nodes(node.operand) if isinstance(node, ast.UnaryOp) else []


def evaluate(node, lookup):
    if isinstance(node, ast.Constant):
        return exact_number(repr(node.value))
    if isinstance(node, ast.Name):
        return lookup(node.id)
    if isinstance(node, ast.UnaryOp):
        value = evaluate(node.operand, lookup)
        return None if value is None else -value
    if isinstance(node, ast.Call):
        args = [evaluate(arg, lookup) for arg in node.args]
        if None in args:
            return None
        if node.func.id in {"ceil", "floor"}:
            return Fraction(getattr(math, node.func.id)(args[0]))
        return min(args) if node.func.id == "min" else max(args)
    left, right = evaluate(node.left, lookup), evaluate(node.right, lookup)
    if left is None or right is None:
        return None
    if isinstance(node.op, ast.Add):
        return left + right
    if isinstance(node.op, ast.Sub):
        return left - right
    if isinstance(node.op, ast.Mult):
        return left * right
    if right == 0:
        raise UndefinedValue("a formula divides by zero")
    return left / right


def degree(node, is_target):
    """0 when the target is absent, 1 when the formula is linear in it, None otherwise."""
    if isinstance(node, ast.Name):
        return int(is_target(node.id))
    if isinstance(node, ast.Constant):
        return 0
    if isinstance(node, ast.UnaryOp):
        return degree(node.operand, is_target)
    if isinstance(node, ast.Call):
        return None if any(degree(arg, is_target) != 0 for arg in node.args) else 0
    left, right = degree(node.left, is_target), degree(node.right, is_target)
    if left is None or right is None:
        return None
    if isinstance(node.op, (ast.Add, ast.Sub)):
        return max(left, right)
    if isinstance(node.op, ast.Mult):
        return left + right if left + right <= 1 else None
    return left if right == 0 else None


# ---------- units ----------

def singular(word):
    if word.isupper() or len(word) < 4:
        return word
    if word.endswith("ies"):
        return word[:-3] + "y"
    if word.endswith(("xes", "ches", "shes", "sses")):
        return word[:-2]
    return word[:-1] if word.endswith("s") and not word.endswith("ss") else word


def parse_unit(text, where):
    if not isinstance(text, str):
        raise InputError(f"{where}: unit must be text such as USD, day, or USD/seat/month")
    powers = {}
    sign = 1
    for part in text.replace(" per ", "/").replace("*", "\0*\0").replace("/", "\0/\0").split("\0"):
        part = part.strip()
        if part in {"*", "/"}:
            sign = 1 if part == "*" else -1
        elif part and part != "1":
            name = singular(part)
            powers = {**powers, name: powers.get(name, 0) + sign}
    return {name: power for name, power in powers.items() if power}


def unit_text(unit):
    top = "*".join(name for name, power in sorted(unit.items()) for _ in range(max(power, 0)))
    bottom = "".join(f"/{name}" for name, power in sorted(unit.items()) for _ in range(max(-power, 0)))
    return (top or ("1" if bottom else "no unit")) + bottom


def combine_units(left, right, sign):
    names = set(left) | set(right)
    merged = {name: left.get(name, 0) + sign * right.get(name, 0) for name in names}
    return {name: power for name, power in merged.items() if power}


def formula_unit(node, units, where):
    """Return the unit of a formula. None means a bare zero, which fits any unit."""
    if isinstance(node, ast.Constant):
        return None if node.value == 0 else {}
    if isinstance(node, ast.Name):
        return units[node.id]
    if isinstance(node, ast.UnaryOp):
        return formula_unit(node.operand, units, where)
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Mult, ast.Div)):
        left = formula_unit(node.left, units, where) or {}
        right = formula_unit(node.right, units, where) or {}
        return combine_units(left, right, 1 if isinstance(node.op, ast.Mult) else -1)
    parts = node.args if isinstance(node, ast.Call) else [node.left, node.right]
    found = [unit for unit in (formula_unit(part, units, where) for part in parts) if unit is not None]
    for unit in found[1:]:
        if unit != found[0]:
            raise InputError(f"{where}: cannot combine '{unit_text(found[0])}' with '{unit_text(unit)}' in "
                             f"'{ast.unparse(node)}'. Convert first, or multiply by the missing quantity")
    return found[0] if found else None


# ---------- who has to say yes ----------

def text_field(raw, field, where):
    value = raw.get(field)
    if value is not None and not isinstance(value, str):
        raise InputError(f"{where}.{field}: expected text")
    return one_line(value or "")


def read_approval(raw, options, goal):
    """Read who approves what. Returns None when the file says nothing."""
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise InputError('approval: expected an object, such as {"on_file": null, "needed": [{"who": "Office manager"}]}')
    reject_unknown(raw, {"on_file", "needed"}, "approval")
    on_file = raw.get("on_file")
    if on_file is not None:
        if not isinstance(on_file, dict):
            raise InputError("approval.on_file: expected an object, or null when nobody has approved anything")
        reject_unknown(on_file, {"by", "option", "limit", "covers", "source"}, "approval.on_file")
        limit = on_file.get("limit")
        if limit is not None and not is_number(limit):
            raise InputError("approval.on_file.limit: a number, or null when the note gives none")
        if not text_field(on_file, "by", "approval.on_file"):
            raise InputError("approval.on_file.by: name who said yes")
        on_file = {"limit": limit, **{f: text_field(on_file, f, "approval.on_file")
                                      for f in ("by", "option", "covers", "source")}}
    needed = raw.get("needed") or []
    if not isinstance(needed, list) or not all(isinstance(rule, dict) for rule in needed):
        raise InputError('approval.needed: a list such as [{"up_to": 5000, "who": "Team lead"}, {"who": "Director"}]')
    rules = []
    for rule in needed:
        reject_unknown(rule, {"up_to", "who"}, "approval.needed")
        top = rule.get("up_to")
        if top is not None and not is_number(top):
            raise InputError("approval.needed.up_to: a number, or leave it out for no upper limit")
        if not text_field(rule, "who", "approval.needed"):
            raise InputError("approval.needed.who: name the person or role")
        rules.append((top, text_field(rule, "who", "approval.needed")))
    tops = [top for top, _ in rules]
    if None in tops[:-1] or [t for t in tops if t is not None] != sorted({t for t in tops if t is not None}):
        raise InputError("approval.needed: list the limits from low to high, with at most one entry without up_to, last")
    return {"on_file": on_file, "needed": tuple(rules)}


# ---------- building the model ----------

def check_name(name, where):
    if not name.isidentifier() or name in FUNCTIONS:
        raise InputError(f"{where}: '{name}' must be one word made of letters, digits, and _, "
                         "and must not be a function name")


def read_possible(raw, where):
    if raw is None:
        return (None, None)
    if not isinstance(raw, list) or len(raw) != 2 or not all(x is None or is_number(x) for x in raw):
        raise InputError(f"{where}: possible must be [lowest, highest], for example [0, 1]")
    if None not in raw and raw[0] > raw[1]:
        raise InputError(f"{where}: possible must go from lowest to highest")
    return tuple(raw)


def read_requirements(measures, inputs, units):
    requirements, limits = [], {}
    for name, spec in measures.items():
        where = f"measures.{name}"
        for kind in ("min", "max", "must"):
            if kind not in spec:
                continue
            raw = spec[kind]
            if kind == "must":
                if not isinstance(raw, bool):
                    raise InputError(f"{where}: must is true or false")
                requirements.append(Requirement(name, kind, raw))
            elif isinstance(raw, str):
                if raw not in inputs:
                    raise InputError(f"{where}: {kind} names '{raw}', which is not in inputs")
                if units[raw] != units[name]:
                    raise InputError(f"{where}: {kind} uses '{unit_text(units[raw])}' but the measure is "
                                     f"'{unit_text(units[name])}'")
                requirements.append(Requirement(name, kind, raw))
            elif is_number(raw):
                requirements.append(Requirement(name, kind, None))
                limits = {**limits, Key(LIMIT, f"{name} {kind}"): Value(raw, evidence="observed")}
            else:
                raise InputError(f"{where}: {kind} is a number or the name of an input")
    return tuple(requirements), limits


def read_option(name, raw, model_inputs, measures, needed, units, whole):
    where = f"options.{name}"
    if not isinstance(raw, dict):
        raise InputError(f"{where}: expected an object")
    reject_unknown(raw, needed | model_inputs["shared"] | {"formulas"}, where)
    values = {}
    for field in needed:
        if field not in raw:
            raise InputError(f"{where}: missing '{field}'. Write null if nobody knows it yet")
        boolean = field in measures and "must" in measures[field]
        value = read_value(raw[field], f"{where}.{field}", boolean, field in whole)
        given = raw[field].get("unit") if isinstance(raw[field], dict) else None
        if given is not None and parse_unit(given, f"{where}.{field}") != units[field]:
            raise InputError(f"{where}.{field}: given in '{given}' but compared in '{unit_text(units[field])}'. "
                             "Convert it first")
        values = {**values, Key(name, field): value}
    for field in raw:
        if field in model_inputs["shared"]:
            raise InputError(f"{where}: '{field}' is shared by every option. To let it differ, remove its base "
                             "from inputs and give every option its own value")
    return values


def build_formulas(measures, options, units):
    formulas, own = {}, []
    for option, raw in options.items():
        custom = raw.get("formulas", {}) if isinstance(raw, dict) else {}
        if not isinstance(custom, dict):
            raise InputError(f"options.{option}.formulas: expected an object")
        for name in custom:
            if "formula" not in measures.get(name, {}):
                raise InputError(f"options.{option}.formulas: '{name}' is not a measure with a formula")
        for name, spec in measures.items():
            if "formula" not in spec:
                continue
            where = f"options.{option}.formulas.{name}" if name in custom else f"measures.{name}"
            node = parse_formula(custom.get(name, spec["formula"]), where)
            for used in sorted(names_in(node)):
                if used not in units or "formula" in measures.get(used, {}) or "must" in measures.get(used, {}):
                    hint = " A measure cannot use another measure. Repeat its formula, or put this sum under side" \
                        if used in measures else ""
                    raise InputError(f"{where}: '{used}' is not a numeric input.{hint}")
            unit = formula_unit(node, units, where)
            if unit is not None and unit != units[name]:
                raise InputError(f"{where}: the formula gives '{unit_text(unit)}' but the measure is in "
                                 f"'{unit_text(units[name])}'")
            formulas = {**formulas, (option, name): node}
            own = own + [(option, name)] if name in custom else own
    return formulas, tuple(own)


def read_adjusts(measures, options, raw_options):
    sizes = {one_line(name): [new for new, _ in expand_sizes(one_line(name), raw)] for name, raw in raw_options.items()}
    adjusts = {}
    for name, spec in measures.items():
        raw = spec.get("adjusts", False)
        if raw is not False and "formula" not in spec:
            raise InputError(f"measures.{name}: adjusts belongs to a measure with a formula")
        given = list(options) if raw is True else (raw or [])
        if not isinstance(given, list) or not all(isinstance(option, str) for option in given):
            raise InputError(f"measures.{name}: adjusts is true, or a list of option names")
        chosen = frozenset(new for option in given for new in sizes.get(one_line(option), [one_line(option)]))
        if not chosen <= set(options):
            raise InputError(f"measures.{name}: adjusts is true, or a list of option names")
        adjusts = {**adjusts, name: chosen}
    return adjusts


def read_goal(data, measures):
    goal = section(data, "goal")
    reject_unknown(goal, {"measure", "want"}, "goal")
    measure, want = goal.get("measure"), goal.get("want")
    if not isinstance(measure, str) or measure not in measures or "must" in measures[measure]:
        raise InputError("goal.measure: name one numeric measure from measures")
    if not isinstance(want, str) or want not in {"lowest", "highest"}:
        raise InputError("goal.want: use lowest or highest")
    return measure, want


def read_specs(data):
    inputs, measures = data.get("inputs", {}), section(data, "measures")
    if not isinstance(inputs, dict):
        raise InputError("inputs: expected an object")
    for name, spec in list(inputs.items()) + list(measures.items()):
        check_name(name, "inputs" if name in inputs else "measures")
        if not isinstance(spec, dict):
            raise InputError(f"{name}: expected an object")
    for name, spec in measures.items():
        if name in inputs:
            raise InputError(f"'{name}' is in both inputs and measures. Use two names")
        reject_unknown(spec, {"unit", "formula", "min", "max", "must", "whole", "possible", "adjusts"}, f"measures.{name}")
        if "must" in spec and set(spec) != {"must"}:
            raise InputError(f"measures.{name}: a must measure is yes/no and takes no other field")
    return inputs, measures


def read_scenarios(data, options, values, shared):
    raw = data.get("scenarios")
    if raw is None:
        return ()
    if not isinstance(raw, dict) or not raw:
        raise InputError('scenarios: expected an object, such as {"Quiet year": {"tickets": 2000}}')
    found = []
    for raw_name, changes in raw.items():
        name = one_line(raw_name) or "Scenario"
        where = f"scenarios.{name}"
        if not isinstance(changes, dict):
            raise InputError(f"{where}: expected an object of input values. Use {{}} for the expected case")
        chance = changes.get("chance")
        if chance is not None and not (is_number(chance) and 0 <= chance <= 1):
            raise InputError(f"{where}: chance is a share from 0 to 1, such as 0.3")
        picked = {}
        for label, value in changes.items():
            if label == "chance":
                continue
            field, _, owner = label.partition(" of ")
            key = Key(None if field in shared and not owner else one_line(owner), field)
            if key not in values:
                ways = [key_name(k) for k in values if k.name == field and k.scope != LIMIT]
                hint = f" Did you mean '{ways[0]}'?" if ways else " Use an input name, or 'input of Option'"
                raise InputError(f"{where}: '{label}' is not in this file.{hint}")
            if isinstance(value, bool) != isinstance(values[key].base, bool) or not isinstance(value, (bool, Fraction)):
                raise InputError(f"{where}: '{label}' needs a plain value like the one it replaces")
            picked = {**picked, key: value}
        found.append(Scenario(name, picked, chance))
    chances = [item.chance for item in found]
    if any(c is not None for c in chances):
        if None in chances:
            raise InputError("scenarios: give a chance for every scenario, or for none")
        if sum(chances) != 1:
            raise InputError(f"scenarios: the chances add up to {show(sum(chances))}. They must add up to 1")
    return tuple(found)


def read_split(data, shared):
    split = data.get("split")
    if split is None or split is False:
        return split
    if not isinstance(split, str) or split not in shared:
        raise InputError("split: name the shared input that can be divided between two options, or false if it cannot")
    return split


def read_side(data, inputs, measures, units, options):
    side = data.get("side", {})
    if not isinstance(side, dict):
        raise InputError('side: expected an object, such as {"per_seat": {"unit": "USD/seat", "formula": "cost / seats"}}')
    found = []
    for name, spec in side.items():
        where = f"side.{name}"
        check_name(name, "side")
        if name in units:
            raise InputError(f"{where}: this name is already used")
        if not isinstance(spec, dict) or set(spec) - {"unit", "formula"} or "formula" not in spec:
            raise InputError(f"{where}: needs unit and formula")
        node = parse_formula(spec["formula"], where)
        for used in sorted(names_in(node)):
            if used not in units or "must" in measures.get(used, {}):
                raise InputError(f"{where}: '{used}' is not a number in this file")
            if used in inputs and "base" not in inputs[used] and not all(used in raw for raw in options.values()):
                raise InputError(f"{where}: give '{used}' for every option first")
        unit = formula_unit(node, units, where)
        if unit is not None and unit != parse_unit(spec.get("unit", ""), where):
            raise InputError(f"{where}: the formula gives '{unit_text(unit)}'. Write that as the unit")
        found.append((name, node, unit or {}))
    return tuple(found)


TOP_FIELDS = {"kind", "decision", "goal", "inputs", "measures", "options", "scenarios", "split", "approval", "side",
              "labels", "brief"}


def build_model(data):
    reject_unknown(data, TOP_FIELDS, "The file")
    inputs, measures = read_specs(data)
    options = read_options(data)
    goal, want = read_goal(data, measures)
    specs = {**inputs, **measures}
    units = {name: parse_unit(spec.get("unit", ""), name) for name, spec in specs.items()}
    whole = frozenset(name for name, spec in specs.items() if spec.get("whole") is True)
    possible = {name: read_possible(spec.get("possible"), name) for name, spec in specs.items()}
    shared = {Key(None, name): read_value(spec, f"inputs.{name}", False, name in whole, declaring=True)
              for name, spec in inputs.items() if "base" in spec}
    shared_names = frozenset(key.name for key in shared)
    for name, spec in inputs.items():
        if name not in shared_names:
            reject_unknown(spec, {"unit", "whole", "possible"}, f"inputs.{name} (no base, so each option gives it)")
    formulas, own = build_formulas(measures, options, units)
    requirements, limits = read_requirements(measures, inputs, units)
    values = {**shared, **limits}
    used = {req.limit for req in requirements if isinstance(req.limit, str)}
    for option, raw in options.items():
        direct = {name for name, spec in measures.items() if "formula" not in spec}
        in_formulas = set().union(*(names_in(node) for (owner, _), node in formulas.items() if owner == option))
        optional = {name for name in inputs if name in raw} if isinstance(raw, dict) else set()
        needed = (direct | in_formulas | {name for name in used if name in inputs} | optional) - shared_names
        values.update(read_option(option, raw, {"shared": shared_names}, measures, needed, units, whole))
    used_names = used.union(*(names_in(node) for node in formulas.values()))
    notes = model_notes(options, inputs, used_names, units, own)
    title = one_line(str(data.get("decision") or "")) or "Untitled decision"
    return Model(title, goal, want, units, whole, possible,
                 shared_names, tuple(measures), formulas, own, requirements, tuple(options), values,
                 read_adjusts(measures, options, section(data, "options")), notes,
                 read_scenarios(data, options, values, shared_names), read_split(data, shared_names),
                 read_approval(data.get("approval"), tuple(options), goal),
                 read_side(data, inputs, measures, units, options),
                 {new: one_line(name) for name, raw in section(data, "options").items()
                  for new, _ in expand_sizes(one_line(name), raw)})


def model_notes(options, inputs, used_names, units, own):
    notes = []
    if len(options) == 1:
        notes.append("Only one option. Add the option of keeping things as they are.")
    idle = [name for name in inputs if name not in used_names]
    if idle:
        notes.append(f"Declared but not used by any formula: {', '.join(idle)}.")
    if not any(units.values()):
        notes.append("No units given, so unit mistakes were not checked.")
    for option, measure in own:
        notes.append(f"{option} uses its own formula for {measure}. Check that it covers the same things.")
    return tuple(notes)
