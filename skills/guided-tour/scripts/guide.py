#!/usr/bin/env python3
"""Two commands that carry a guide from the request to the proof.

start  reads the running page at desktop and phone size, detects what the app has, and prints the facts.
       With --into it also copies the right engine and writes a working draft of the steps and words.
       In the --work folder it leaves a worksheet with the questions that this app raises, and an audit config.
check  refuses while a worksheet answer or a TODO is open. Then it proves the guide at every size and direction:
       a tour, a hint, a checklist, what's new, also one that you built by hand.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also when Python runs isolated
sys.dont_write_bytecode = True  # leave no cache beside the skill
import build_one_file
import survey
from guided_browser import NOT_COPIED, BadInput, add_source_options, app_address, check_actions, load_playwright, open_browser

SKILL = Path(__file__).resolve().parent.parent
MODULES = ["guided-tour.js", "guided-tour-geometry.js", "guided-tour-motion.js", "guided-tour-strip.js", "guided-tour-subject.js", "guided-tour.css", "guided-tour.d.ts"]
LISTS = ("checklist", "whatsnew")
LIST_DRAFTS = {"checklist": "setup-list.js", "whatsnew": "news.js"}
EXTRAS = ["guided-extras.js", "guided-extras.css", "guided-extras.d.ts"]
SOURCES = {".html", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".vue", ".svelte", ".py", ".php", ".rb"}
LIBRARIES = ("driver.js", "react-joyride", "shepherd.js", "react-shepherd", "intro.js", "@reactour/tour", "nextstepjs", "onborda")
RTL = ("ar", "he", "fa", "ur")
LANGUAGE_BUTTON = {"العربية": "ar", "عربي": "ar", "english": "en", "français": "fr", "deutsch": "de", "español": "es", "türkçe": "tr", "עברית": "he", "فارسی": "fa", "اردو": "ur"}
# question id: (pattern in the app's source, question, a sound default)
SIGNS_WAIT = r"\b(approv\w*|pending|awaiting|invit(?:e|ed|ation)\w*|needsReview|in_review|verif(?:y|ied|ication)\w*|council|reviewer)\b"
SIGNS_ROLE = r"\b(isAdmin|isOwner|hasRole|hasPermission|canEdit|canPublish|permissions?|roles?\b(?!\s*=\s*[\x22\x27]))"
SIGNS_OVER = r"\b(paused|archived|suspended|expired|deactivated|readOnly|isClosed|isLive|live)\b"
SIGNS = {
    "waits-for-others": (SIGNS_WAIT, "Does a step end only when somebody else acts, such as an approval?", "End the guide at \"sent\", and say who acts next."),
    "who-may": (SIGNS_ROLE, "Who may do each step? What does someone without the right see?", "Use the app's own check in `when`. Leave the step out for others."),
    "finished-or-paused": (SIGNS_OVER, "What does the guide do in a finished, paused, or closed account?", "Do not offer practice there. `when` reads the state."),
    "shared-progress": (r"\b(teamId|workspaceId|orgId|tenantId|householdId|accountId|sharedWith)\b", "Is progress kept for one person or for the whole team?", "The person for guides. The team only for setup that one person does for all."),
    "goes-away": (r"\b(WebSocket|EventSource|onSnapshot|setInterval|subscribe|invalidateQueries|location\.reload)\b", "Can a refresh or another person remove or move the target during the guide?", "`subject` follows the item by id and says so when it is gone. Any other target: find it by id in a function, and give `missing` words."),
    "full-or-refused": (r"\b(capacity|quota|maxItems|isFull|limitReached|MAX_\w+|too many|already exists|is full|conflict)\b", "What if the destination is full, or the app refuses the action?", "The step stays open and the card says what to do. The app's own message stays visible."),
    "undo": (r"\b(undo|revert)\b", "The app has undo. What does the guide do when the result is undone?", "The later step has `after`, and `doneWhen` reads the state. Then Undo leads back by itself. Put the presses into `undo` in audit.json."),
}

# Raised for a checklist only: it promises things about the whole account
LIST_SIGNS = {
    "own-rule": (r"\b(canPublish|canOpen|canGoLive|isReady|readiness|requirements?|missing\w*|incomplete|validate\w*|status\((?:400|403|409|412|422)\)|(?:400|403|409|412|422)\b)", "Which one rule in the app decides that an item is done, and refuses the last action?", "load() asks that rule. Write no second copy in the page. If only the refusal knows it, let the app also answer it as a list."),
    "waits-for-others": (SIGNS_WAIT, "Which items wait for another person? Who, since when, and what are the ways on?", "status 'waiting' with the name in note, from the first visit, and two actions: remind them, and the other route."),
    "who-may": (SIGNS_ROLE, "Which items can some roles not do? Whose are they?", "status 'theirs' with who. No button, not even a gray one."),
    "finished-or-paused": (SIGNS_OVER, "How do you know a finished, live, or paused account?", "when: () => account.status === 'setup'. They never see the list."),
    "hide-with-account": (r"\b(session|cookie|currentUser|req\.user|userId|login|signIn|auth\w*)\b", "Where is Hide kept, so that it follows the person to another device?", "hidden: { get, set } that read and write one field of the account."),
}

# ---------- Reading the app ----------

def files_of(folder):
    for here, folders, names in os.walk(folder):
        folders[:] = sorted(d for d in folders if d not in NOT_COPIED | {"node_modules", "vendor", ".venv"} and not d.startswith("."))
        for name in sorted(names):
            path = Path(here) / name
            if path.suffix in SOURCES and path.stat().st_size < 400_000 and not re.search(r"\.(min|one|test|spec)\.|guided-|\.d\.ts$", name):
                yield path


def read_app(folder):
    """What the source says that the page cannot show: libraries, build step, languages, and signs of trouble."""
    app = {"libraries": [], "is_plain": True, "languages": set(), "signs": {}, "list_signs": {}, "is_async": None}
    if not folder:
        return app
    root = Path(folder)
    package = root / "package.json"
    if package.is_file():
        try:
            data = json.loads(package.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            data = {}
        needs = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
        app["libraries"] = [f"{name} {needs[name]}" for name in LIBRARIES if name in needs]
        app["is_plain"] = not set(needs) & {"vite", "webpack", "next", "react", "vue", "svelte", "@angular/core", "astro", "parcel", "esbuild", "nuxt"}
    for path in files_of(root):
        text = path.read_text(encoding="utf-8", errors="replace")
        app["languages"] |= set(re.findall(r"""(?:^|[\s{,])["']?(ar|en|fr|de|es|tr|he|fa|ur)["']?\s*:\s*\{""", text))
        for number, line in enumerate(text.splitlines(), 1):
            where = f"{path.relative_to(root)}:{number}"
            for name, (pattern, _, _) in SIGNS.items():
                if name not in app["signs"] and len(line) < 400 and re.search(pattern, line, re.I if name in ("undo", "full-or-refused") else 0) and not line.lstrip().startswith(("//", "*", "#")):
                    app["signs"][name] = f"{where}  {line.strip()[:90]}"
            for name, (pattern, _, _) in LIST_SIGNS.items():
                if name not in app["list_signs"] and len(line) < 400 and re.search(pattern, line, re.I) and not line.lstrip().startswith(("//", "*", "#")):
                    app["list_signs"][name] = f"{where}  {line.strip()[:90]}"
            if not app["is_async"] and re.search(r"\bawait\b|setTimeout\(|\.then\(|\bfetch\(|XMLHttpRequest", line):
                app["is_async"] = f"{where}  {line.strip()[:90]}"
    for path in root.glob("**/*.json"):
        if re.search(r"(locale|i18n|lang|messages|strings)", str(path.relative_to(root)), re.I) and "node_modules" not in path.parts and re.fullmatch(r"[a-z]{2}(-[A-Z]{2})?", path.stem):
            app["languages"].add(path.stem[:2])
    return app


def read_page(args, after):
    """The page at two sizes, before and after the actions."""
    Error, sync_playwright = load_playwright()
    with app_address(args.url, args.serve, args.run, args.app) as address, sync_playwright() as playwright:
        browser = open_browser(playwright, args.headed)
        try:
            wide = survey.survey(browser.new_page(viewport={"width": 1280, "height": 800}), address, after)
            phone = browser.new_context(viewport={"width": 360, "height": 640}, has_touch=True, is_mobile=True)
            try:
                narrow = survey.survey(phone.new_page(), address, after)
            except BadInput:
                narrow = survey.survey(phone.new_page(), address, [])
            shown = {}  # the labels in the other language, when the page has a button for it
            other = next((c for c in wide[0]["controls"] if c["isShown"] and c["label"].lower() in LANGUAGE_BUTTON), None)
            if other:
                try:
                    parts = survey.survey(browser.new_page(viewport={"width": 1280, "height": 800}), address, [{"click": other["selector"]}, *after])
                    shown[LANGUAGE_BUTTON[other["label"].lower()]] = {c["selector"]: c["label"] for c in parts[-1]["controls"]}
                except BadInput:
                    pass  # the button does something else
        except Error as error:
            raise BadInput(f"The page could not be read: {str(error).splitlines()[0]}") from error
        finally:
            browser.close()
    return wide, narrow, shown


# ---------- Questions ----------

def questions(wide, narrow, app, stops, pattern, launcher):
    """Only what this page or its source raises. Each has the evidence and a default."""
    found = []
    ask = lambda name, why, question, default: found.append({"id": name, "why": why, "question": question, "default": default})
    last = wide[-1]
    shown = lambda parts: {c["selector"]: c["label"] or c["name"] for c in parts[-1]["controls"] if c["isShown"]}
    desk, phone = shown(wide), shown(narrow)
    targets = {s.get("target") for s in stops} | {s.get("submit") for s in stops}
    only_desk = [f'{k} "{v}"' for k, v in desk.items() if k not in phone]
    only_phone = [f'{k} "{v}"' for k, v in phone.items() if k not in desk]
    if (only_desk or only_phone) and (pattern != "hint" or any(t in " ".join(only_desk) for t in targets if t)):
        ask("phone-differs", f"only on desktop: {', '.join(only_desk[:4]) or 'nothing'}. Only on a phone: {', '.join(only_phone[:4]) or 'nothing'}", "Do people do this task another way on a phone? Which stops need their own target or words there?", "One list of steps, with `when` or a function as target.")
    for one in last["items"][:1] if pattern == "tour" else []:
        ways = (["dragging"] if one["canDrag"] else []) + [f'"{a["label"] or a["name"]}"' for a in one["actions"]]
        if one["canDrag"] or len(ways) > 1:
            ask("ways", f"{one['selector']}: {', '.join(ways)}", "Which ways lead to the same result? Which one fits a mouse, a finger, and the keyboard?", "Teach the one that fits in `ways`, name the button that needs no mouse, and let `doneWhen` accept them all.")
    if launcher and launcher["kind"] == "link" or launcher and any(n.startswith("opens") for n in launcher["notes"]):
        ask("launcher", f"{launcher['selector']} \"{launcher['label']}\" already opens something", "Where does the guide start without taking away what this control does now?", "Add one item to its menu, or a named button beside the title.")
    if not launcher:
        ask("launcher", "no help control was found on the page", "Which control starts the guide?", "A named button beside the title of the screen.")
    if pattern == "hint":
        return found
    if pattern in LISTS:
        for name, (_, question, default) in LIST_SIGNS.items() if pattern == "checklist" else []:
            ask(name, app["list_signs"].get(name, "no sign in the source. Ask, or answer that the app has none"), question, default)
        if pattern == "checklist" and last["claims"]:
            ask("page-says-otherwise", " | ".join(f'"{text[:70]}"' for text in last["claims"][:4]), "Is each of these true on the first visit, before anything is done?", "Fix the text that is not true yet, or report it.")
        return found
    risky = next((s for s in stops if s.get("warning")), None)
    if risky:
        ask("reaches-people", f'"{risky["label"]}" may send or publish something real', "Who receives it when a learner presses it? May practice do that?", "Say in the text who will see it, or stop before this press.")
    if app["is_async"]:
        ask("save-result", app["is_async"], "Which events tell the guide that this one save worked or failed?", "Send start, saved, and failed with one id per save (references/engine.md, \"Connect practice\"). Then use `watchOperation`.")
    for name, evidence in app["signs"].items():
        ask(name, evidence, *SIGNS[name][1:])
    languages = sorted(app["languages"])
    if len(languages) > 1:
        ask("languages", f"the app has {', '.join(languages)}", "Are the words written in each language, with the labels shown in that language?", "The labels were read from the page where it has a language button. Read the other words aloud once.")
    return found


def write_worksheet(path, items):
    lines = ["# Worksheet", "", "Answer each row in one line after `Answer:`. Then change the steps to match. `guide.py check` refuses while one is empty.", ""]
    for one in items:
        lines += [f"## {one['id']}", f"Seen: {one['why']}", f"Question: {one['question']}", f"Usual answer: {one['default']}", "Answer:", ""]
    if not items:
        lines += ["Nothing on this page raises a question.", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def open_questions(path):
    text = path.read_text(encoding="utf-8")
    return [name for name, part in re.findall(r"^## (\S+)\n(.*?)(?=^## |\Z)", text, re.M | re.S) if not re.search(r"^Answer:[ \t]*\S[^\n]{3,}", part, re.M)]


# ---------- Draft ----------

def js(value):
    return json.dumps(value, ensure_ascii=False)


def sample(control, page_language):
    kind = control["kind"]
    if kind == "number":
        return "3"
    return {"date": "2027-03-01", "time": "10:30", "email": "guide@example.com", "tel": "0100000000", "url": "https://example.com", "month": "2027-03", "datetime-local": "2027-03-01T10:30"}.get(kind, "Guide sample")


def words_for(language, stops, page_language, labels, shown):
    """Draft words from the exact labels. What a machine cannot know stays TODO, and check refuses it."""
    is_known = language == page_language
    press = {"en": "Press {}.", "ar": "اضغط «{}».", "fr": "Appuyez sur « {} ».", "de": "Drücke „{}“.", "es": "Pulsa «{}».", "tr": "“{}” düğmesine bas."}.get(language, "TODO: {}")
    words = {}
    for stop in stops:
        label = stop["label"] if is_known else shown.get(language, {}).get(stop.get("submit") or stop["target"]) or f"TODO: the {language} label of {stop['label']}"
        name = stop["id"]
        words[f"{name}Title"] = f"TODO: a title of up to five words for {name} ({language})"
        if stop["kind"] == "practice":
            words[f"{name}Body"] = press.format(label)
        else:
            words[f"{name}Body"] = f"TODO: one sentence for {name} ({language})"
        for field in stop.get("fields", []):
            words[field["key"]] = f"TODO: what to enter in {field['label']} ({language})"
        if stop.get("after"):
            words[f"{name}ElseTitle"] = f"TODO: a title that is true after Skip practice ({language})"
            words[f"{name}ElseBody"] = f"TODO: one sentence that is true after Skip practice ({language})"
    words["labels"] = labels.get(language, labels["en"])
    return words


def draft(stops, languages, page_language, launcher, home, is_plain, is_async, shown):
    labels = json.loads((SKILL / "assets" / "button-words.json").read_text(encoding="utf-8"))
    words = {language: words_for(language, stops, page_language, labels, shown) for language in languages}
    has_save = any(s["id"] == "save" for s in stops)
    text = lambda key: f"() => words().{key}"
    lines = ["// The guide of this screen: words first, then steps.",
             "" if is_plain else "import { createTour, watchOperation } from './guided-tour/guided-tour.js';\n",
             f"const WORDS = {json.dumps(words, ensure_ascii=False, indent=2)};",
             f"const words = () => WORDS[document.documentElement.lang.slice(0, 2)] ?? WORDS.{page_language};"]
    make, watch = ("GuidedTour.createTour", "GuidedTour.watchOperation") if is_plain else ("createTour", "watchOperation")
    if has_save:
        lines += ["", f"const rows = () => [...(document.querySelector({js(home)})?.children ?? [])];", "let known = []; // the rows that were there when the guide opened",
                  "const newRow = () => rows().find((el) => !known.includes(el.textContent)) ?? (rows().length > known.length ? rows()[0] : null);"]
        if is_async:
            lines += ["", "// Send these from the app's own save, one id for each try:  guideEvents.dispatchEvent(new CustomEvent('start', { detail: { id } }))",
                      "// then 'saved' after the screen is updated, or 'failed'. TODO: connect the save, then delete this line.", ("const" if is_plain else "export const") + " guideEvents = new EventTarget();"]
    lines += ["", f"const tour = {make}({{", "  id: 'first-guide',", f"  launcher: () => document.querySelector({js(launcher)}),",
              "  labels: () => ({ ...words().labels, progress: (n, total) => `${n} ${words().labels.of} ${total}` }),", "  steps: ["]
    for stop in stops:
        name = stop["id"]
        parts = [f"id: {js(name)}"]
        parts.append("target: newRow" if name == "result" else f"target: {js(stop['target'])}")
        parts += [f"title: {text(name + 'Title')}", f"body: {text(name + 'Body')}"]
        if name == "open":
            parts.append(f"doneWhen: () => Boolean(document.querySelector({js(stop['opens'])})?.checkVisibility())")
        if stop.get("fields"):
            fields = ", ".join("{ target: %s, body: %s%s }" % (js(f["target"]), text(f["key"]), ", optional: true" if f.get("optional") else "") for f in stop["fields"])
            parts += [f"submit: {js(stop['submit'])}", f"fields: [{fields}]"]
        if name == "save":
            parts.append(f"watch: {watch}(guideEvents, {{ start: 'start', success: 'saved', failure: 'failed' }})" if is_async else "doneWhen: () => Boolean(newRow())")
        if stop.get("after"):
            parts.append(f"after: 'save', otherwise: {{ target: {js(home)}, title: {text(name + 'ElseTitle')}, body: {text(name + 'ElseBody')} }}")
        lines.append("    { " + ",\n      ".join(parts) + " },")
    lines += ["  ],", "});", f"document.querySelector({js(launcher)})?.addEventListener('click', () => {{" + (" known = rows().map((el) => el.textContent);" if has_save else "") + " tour.start(); });", ""]
    return "\n".join(line for line in lines if line is not None)


def draft_items(one, launcher, languages, page_language, is_plain):
    """A tour on things that people move or act on: it follows the one in hand."""
    labels = json.loads((SKILL / "assets" / "button-words.json").read_text(encoding="utf-8"))
    main = next((a for a in one["actions"] if not a["opens"] and re.search(r"move|next|send|assign|done|→|نقل|التالي", a["label"] + a["name"], re.I)), one["actions"][0] if one["actions"] else None)
    name = (main["label"] or main["name"]) if main else ""
    words = {language: {"moveTitle": f"TODO: a title of up to five words ({language})", "moveDrag": f"TODO: say where to drag it ({language})", "moveButton": f"Press {name}." if language == page_language == "en" else f"TODO: name the button {name} ({language})",
                        "moveAlso": f"Without a mouse, press {name}." if language == page_language == "en" else f"TODO: the way without a mouse ({language})",
                        "afterTitle": f"TODO: a title for where it is now ({language})", "afterBody": f"TODO: what it means, and how to undo it ({language})", "labels": labels.get(language, labels["en"])} for language in languages}
    ways = ([f"{{ for: 'mouse', body: () => words().moveDrag }}"] if one["canDrag"] else []) + ([f"{{ item: {js(main['selector'])}, body: () => words().moveButton, also: () => words().moveAlso }}"] if main else [])
    key = one["attr"][5:]
    camel = re.sub(r"-(\w)", lambda m: m.group(1).upper(), key)
    place = f", place: (el) => el.closest({js(one['place'])})?.dataset.{one['placeKey']}" if one["place"] else ""
    done = "({ place, startPlace }) => Boolean(startPlace) && place !== startPlace" if one["place"] else "() => false /* TODO: the app state that says it is done */"
    return "\n".join(["// The guide of this screen: words first, then steps.", "" if is_plain else "import { createTour } from './guided-tour/guided-tour.js';\n",
        f"const WORDS = {json.dumps(words, ensure_ascii=False, indent=2)};", f"const words = () => WORDS[document.documentElement.lang.slice(0, 2)] ?? WORDS.{page_language};", "",
        f"const tour = {'GuidedTour.' if is_plain else ''}createTour({{", "  id: 'first-guide',", f"  launcher: () => document.querySelector({js(launcher)}),",
        "  labels: () => ({ ...words().labels, progress: (n, total) => `${n} ${words().labels.of} ${total}` }),",
        f"  subject: {{ items: {js(one['selector'])}, id: (el) => el.dataset.{camel}{place} }}, // follows the one in hand, wherever it goes", "  steps: [",
        f"    {{ id: 'move', item: true, title: () => words().moveTitle, doneWhen: {done},\n      ways: [{', '.join(ways)}] }},",
        "    { id: 'after', item: true, title: () => words().afterTitle, body: () => words().afterBody, after: 'move' }, // Undo leads back to the step before", "  ],", "});",
        f"document.querySelector({js(launcher)})?.addEventListener('click', () => tour.start());", ""]), main


def draft_list(parts, launcher, is_plain):
    items = ",\n    ".join(f"{{ id: {js(slug(part['label'], n))}, label: {js(part['label'])}, detail: 'TODO: why it matters, in a few words', run: () => landOn({js(part['selector'])}) }}" for n, part in enumerate(parts, 1))
    head = "const { createChecklist, landOn } = GuidedTour;" if is_plain else "import { createChecklist, landOn } from './guided-tour/guided-extras.js';"
    return f"""{head}

// TODO: ask the app's own rule here, the same one that allows or refuses the last action. One answer for each item id:
// 'done', 'todo', {{ state: 'waiting', note: 'Mona checks it. Sent on Monday.', actions: [{{ label, run }}, {{ label, run }}] }}, or {{ state: 'theirs', who: 'Karim' }}
const load = () => fetch('TODO: /api/setup').then((answer) => answer.json());

const checklist = createChecklist({{
  id: 'setup', title: 'TODO: a title', load,
  root: () => document.querySelector('#setup-list'), // TODO: add <div id="setup-list"></div> where a new person looks first
  when: () => true, // TODO: false for finished, live, and paused accounts
  // hidden: {{ get, set }}  TODO: keep Hide with the account when the app has accounts, or delete this line
  items: [
    {items}
  ],
  finish: {{ text: 'TODO: one clear sentence', action: {{ label: 'TODO: the last action', run: () => {{}} }} }},
}});
checklist.show({{ isAsked: false }}); // not for someone who hid it or is finished
document.querySelector({js(launcher)})?.addEventListener('click', () => checklist.show()); // the way back
"""


def draft_news(launcher, is_plain):
    head = "const { createNews } = GuidedTour;" if is_plain else "import { createNews } from './guided-tour/guided-extras.js';"
    return f"""{head}

const launcher = () => document.querySelector({js(launcher)});
const news = createNews({{
  id: 'whats-new',
  launcher,
  title: "What's new",
  since: undefined, // TODO: use the current user's join date, or remove for an app without accounts
  // TODO: supply the account's read-state store if it should follow the user across devices
  items: [
    {{ id: 'latest', date: 'TODO: release date', title: 'TODO: what changed', body: 'TODO: how it helps' }},
    {{ id: 'previous', date: 'TODO: earlier release date', title: 'TODO: what changed', body: 'TODO: how it helps' }},
  ], // Newest first. Keep only changes the user can see.
}});
launcher()?.addEventListener('click', () => news.open());
"""


def slug(text, number):
    plain = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:24].strip("-")
    return plain or f"item-{number}"


def work_in(part):
    """The section's own fields and its first button."""
    needed = [f for f in part["fields"] if f["isRequired"]] or part["fields"][:1]
    fill = [{"check": f["selector"]} if f["kind"] == "checkbox" else {"select": [f["selector"], {"index": 1}]} if f["kind"] in ("select", "select-one") else {"fill": [f["selector"], sample({"kind": f["kind"]}, "en")]} for f in needed if f["kind"] != "file"]
    return fill + [{"click": part["button"]}] if part["button"] else ["TODO: the real work of this item"]


def list_config(args, wide, parts, launcher, has_accounts):
    controls = {c["selector"]: c for part in wide for c in part["controls"]}
    if args.pattern == "whatsnew":
        return {"kind": "whatsnew", "url": args.url, "launcher": launcher or "TODO: the news button",
                "dot": f":is({launcher}) > .gt-badge" if launcher else "TODO: the news button's direct .gt-badge child", "panel": ".gt-card"}
    items = [{"id": slug(part["label"], n), "row": f"[data-gt-item=\"{slug(part['label'], n)}\"]", "land": part["selector"], "do": work_in(part), "undo": ["TODO: actions that remove it, or delete this key"]} for n, part in enumerate(parts, 1)]
    return {"kind": "checklist", "url": args.url, "setup": [], "list": ".gt-checklist", "hide": ".gt-list-hide", "back": [{"click": launcher or "TODO"}], "accounts": has_accounts, "items": items,
            "refusal": {"do": ["TODO: press the last action too early, or delete refusal"], "names": ["TODO: what the app must name"]}, "finish": "TODO: the words of the finish",
            "_more": "audit_list.py --help explains waits, ways, other_role, finished, reset, accounts. What you leave out is reported as NOT RUN."}


def plan_stops(wide, after, pattern, target):
    last = wide[-1]
    by_selector = {c["selector"]: c for part in wide for c in part["controls"]}
    if pattern == "hint":
        control = by_selector.get(target)
        if not control:
            raise BadInput(f"--target {target!r} is not one of the controls on the page. Run start without --pattern to see them.")
        return [{"id": "hint", "target": target, "label": control["label"] or control["name"], "kind": "orient", "done": "Done"}], ""
    if pattern in LISTS:
        return [], ""
    stops = survey.with_opener(wide, after)
    if last["items"] and not any(s["id"] == "save" for s in stops):
        one = last["items"][0]
        return [{"id": "move", "target": one["selector"], "label": one["label"], "kind": "practice", "done": "the item is in its new place", "one": one}], one["selector"]
    first = next((s for s in stops if s["id"] == "save"), None)
    lists = [one for one in last["lists"] if one["kind"] in ("table", "ul", "ol", "list", "grid")]
    home = next((one["selector"] + (" tbody" if one["kind"] == "table" else "") for one in lists), "main")
    for stop in stops:
        if stop["id"] == "open" and first:
            stop["opens"] = first["target"]
        if stop.get("fields"):
            stop["fields"] = [field for field in stop["fields"] if not field.get("optional")]  # nobody waits for those
        for number, field in enumerate(stop.get("fields", []), 1):
            field["key"] = f"field{number}"
    return stops, home


def audit_config(stops, by_selector, wide, launcher, page_language, home):
    steps = []
    for stop in stops:
        if stop["id"] == "open":
            steps.append({"id": "open", "do": [{"click": stop["target"]}]})
        if stop["id"] == "save":
            fields = stop.get("fields") or [{"target": c["selector"]} for c in by_selector.values() if c["selector"] != stop.get("submit") and "required" in c["notes"]]
            do = [{"select": [f["target"], {"index": 1}]} if by_selector.get(f["target"], {}).get("kind") in ("select", "select-one") else {"check": f["target"]} if by_selector.get(f["target"], {}).get("kind") == "checkbox"
                  else {"fill": [f["target"], sample(by_selector.get(f["target"], {"kind": "text"}), page_language)]} for f in fields if not f.get("optional")]
            steps.append({"id": "save", "do": do + [{"click": stop.get("submit") or f"{stop['target']} button"}], "expect": f"{home} >> text=Guide sample"})
    config = {"open": [{"click": launcher or "TODO: the launcher"}], "launcher": launcher or "TODO: the launcher", "steps": steps}
    other = next((c for c in wide[0]["controls"] if c["isShown"] and LANGUAGE_BUTTON.get(c["label"].lower()) in RTL), None)
    if other and page_language not in RTL:
        config["rtl"] = [{"click": other["selector"]}]
    return config


def install_extras(into, is_plain, name, code):
    """Place the shared engine and the selected pattern draft."""
    draft_path = into / name
    if draft_path.exists() or draft_path.is_symlink():
        raise BadInput(f"{draft_path} exists already. Edit it, or give another --into folder.")
    into.mkdir(parents=True, exist_ok=True)
    if is_plain:
        engine = into / "guided.js"
        built = build_one_file.build(has_extras=True)
        if engine.is_symlink() or (engine.exists() and engine.read_text(encoding="utf-8") != built):
            raise BadInput(f"{engine} differs from the bundled engine. Review it, or give another --into folder.")
        if not engine.exists():
            engine.write_text(built, encoding="utf-8")
        how = f"{engine} and {draft_path}  load both with a script tag, in this order"
    else:
        engine = into / "guided-tour"
        engine.mkdir(exist_ok=True)
        for name in MODULES + EXTRAS:
            shutil.copy(SKILL / "assets" / name, engine)
        how = f"{engine}/ and {draft_path}  load guided-tour.css, then guided-extras.css"
    draft_path.write_text(code, encoding="utf-8")
    return how


def install(args, code, is_plain, css):
    """Put the engine and the draft into the app. Returns what changed."""
    into = Path(args.into)
    into.mkdir(parents=True, exist_ok=True)
    if (into / "tour.js").exists():
        raise BadInput(f"{into / 'tour.js'} exists already. Edit it, or give another --into folder.")
    done = []
    if is_plain:
        shutil.copy(SKILL / "assets" / "guided-tour.one.js", into)
        done.append(str(into / "guided-tour.one.js"))
    else:
        (into / "guided-tour").mkdir(exist_ok=True)
        for name in MODULES:
            shutil.copy(SKILL / "assets" / name, into / "guided-tour")
        done.append(f"{into / 'guided-tour'}/ ({len(MODULES)} files)")
    (into / "tour.js").write_text(code, encoding="utf-8")
    done.append(str(into / "tour.js"))
    page = Path(args.serve or args.app or ".") / args.url.split("?")[0].lstrip("/") if "://" not in args.url else None
    if page and page.is_dir():
        page = page / "index.html"
    if is_plain and page and page.is_file():
        html = page.read_text(encoding="utf-8")
        base = Path(os.path.relpath(into, page.parent)).as_posix()
        prefix = "" if base == "." else f"{base}/"
        tags = f'<script src="{prefix}guided-tour.one.js"></script>\n<script src="{prefix}tour.js"{" defer" if "defer" in html else ""}></script>\n'
        style = f"<style>{css}</style>\n"
        if "</body>" in html:
            head, tail = html.rsplit("</body>", 1)
            html = f"{head}{tags}</body>{tail}"
            html = html.replace("</head>", f"{style}</head>", 1) if "</head>" in html else style + html
            page.write_text(html, encoding="utf-8")
            done.append(f"{page} (two script tags and the card's colors)")
    else:
        done.append(f"TODO by you: load tour.js{'' if is_plain else ' and guided-tour/guided-tour.css'} on this screen, and add to the app's styles: {css}")
    return done


def last_parts(wide):
    """The sections of a setup page, once each."""
    seen = {}
    for part in wide[-1]["parts"]:
        seen.setdefault(part["label"], part)
    return list(seen.values())


# ---------- Commands ----------

def start(args):
    try:
        after = json.loads(args.after) if args.after else []
    except json.JSONDecodeError as error:
        raise BadInput(f"--after takes a JSON list: {error.msg}.") from error
    check_actions(after)
    if args.pattern == "hint" and not args.target:
        raise BadInput("--pattern hint needs --target, the selector of the control.")
    folder = args.app or args.serve
    app = read_app(folder)
    wide, narrow, shown = read_page(args, after)
    survey.print_parts(wide, after)
    first = wide[0]
    libraries = app["libraries"] + [name for name in first["library"] if name != "Guided Tour"]
    language = first["page"]["lang"][:2].lower() if re.match(r"[a-zA-Z]{2}", first["page"]["lang"]) else "en"
    languages = [language, *sorted(app["languages"] - {language})]
    helps = [c for c in first["controls"] if c["isHelp"] and c["isShown"]]
    launcher = helps[0] if helps else None
    if args.pattern == "whatsnew":
        # A general help button may already run a tour. Only reuse a news control.
        news = [c for c in first["controls"] if c["isShown"] and c["kind"] == "button"
                and (c["selector"] == args.target if args.target else re.search(
                    r"\bwhat['’]?s new\b|^news$|ما الجديد|الأخبار", (c["label"] or c["name"]).strip(), re.I))]
        if args.target and not news:
            raise BadInput(f"{args.target} is not a visible news button on the page.")
        launcher = news[0] if news else None
    stops, home = plan_stops(wide, after, args.pattern, args.target)
    has_form = any(s["id"] == "save" for s in stops)
    is_waiting = has_form and wide[-1]["stops"] and not any(c["isShown"] for c in wide[-1]["controls"] if c["selector"] == next(s for s in stops if s["id"] == "save").get("submit"))
    print("\nFOUND")
    print(f"  Tour library: {', '.join(libraries) or 'none'}. Build step: {'no' if app['is_plain'] else 'yes'}. Languages: {', '.join(languages)}. Launcher: {launcher['selector'] if launcher else 'none found'}.")
    if is_waiting:
        print("  A form is still hidden. Run start again with --after and the press that opens it.")
    items = questions(wide, narrow, app, stops, args.pattern, launcher)
    if args.work:
        work = Path(args.work)
        work.mkdir(parents=True, exist_ok=True)
        write_worksheet(work / "worksheet.md", items)
        by_selector = {c["selector"]: c for part in wide for c in part["controls"]}
        config = list_config(args, wide, last_parts(wide), launcher and launcher["selector"], "hide-with-account" in app["list_signs"]) if args.pattern in LISTS else {"url": args.url, **audit_config([s for s in stops if "one" not in s], by_selector, wide, launcher and launcher["selector"], language, home)}
        if stops and "one" in stops[0]:
            main = draft_items(stops[0]["one"], "", [language], language, True)[1]
            config["steps"] = [{"id": "move", "do": [{"click": f"{stops[0]['target']} {main['selector']}"}] if main else ["TODO: the real action"], "undo": ["TODO: the actions that undo it, such as {\"click\": \"#undo\"}, or delete this key"]}]
        if args.by_hand:
            config["engine"] = {"card": "TODO: your strip or panel", "exit": "TODO: its close button", "next": "TODO: its next button, or delete this key"}
        (work / "audit.json").write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (work / "source.json").write_text(json.dumps({k: str(Path(v).resolve()) if v and k not in ("run", "pattern", "by_hand") else v for k, v in {"serve": args.serve, "run": args.run, "app": args.app, "into": args.into, "pattern": args.pattern, "by_hand": args.by_hand}.items()}), encoding="utf-8")
    if args.by_hand:
        print("  Nothing copied: you build it from the app's own parts. Put its selectors and its steps with their targets into audit.json, so that check can prove it too.")
    elif args.into and libraries:
        print(f"  Nothing copied: the app has {libraries[0]}. Add the steps to its tour, and read references/libraries.md.")
    elif args.into and args.pattern in ("tour", "hint"):
        code = draft_items(stops[0]["one"], launcher["selector"] if launcher else "TODO: the launcher", languages, language, app["is_plain"])[0] if stops and "one" in stops[0] else draft(stops, languages, language, launcher["selector"] if launcher else "TODO: the launcher", home, app["is_plain"], bool(app["is_async"]), shown)
        print("\nWROTE")
        for line in install(args, code, app["is_plain"], first["look"]["guideCss"]):
            print(f"  {line}")
    elif args.into:
        selector = launcher["selector"] if launcher else "TODO: the launcher"
        code = (draft_list(last_parts(wide), selector, app["is_plain"]) if args.pattern == "checklist"
                else draft_news(selector, app["is_plain"]))
        print(f"\nWROTE\n  {install_extras(Path(args.into), app['is_plain'], LIST_DRAFTS[args.pattern], code)}")
        print(f"  Add to the app's styles: {first['look']['guideCss']}")
    print(f"\nNEXT  {len(items)} question{'' if len(items) == 1 else 's'}" + (f" in {Path(args.work) / 'worksheet.md'}" if args.work else " (use --work to get them as a worksheet)") + (": " + ", ".join(one["id"] for one in items) if items else ""))
    if args.into and not libraries and not args.by_hand:
        print(f"      Answer them, replace each TODO in the draft, then: guide.py check --work {args.work or '<folder>'}")
    return 0


def check(args):
    work = Path(args.work)
    for name in ("worksheet.md", "audit.json", "source.json"):
        if not (work / name).is_file():
            raise BadInput(f"{work / name} is missing. Run guide.py start with --work {args.work} first.")
    source = json.loads((work / "source.json").read_text(encoding="utf-8"))
    is_open = False
    for name in open_questions(work / "worksheet.md"):
        is_open = True
        print(f"OPEN  worksheet: {name} has no answer")
    texts = [work / "audit.json"]
    if source.get("into") and not source.get("by_hand"):
        texts.append(Path(source["into"]) / LIST_DRAFTS.get(source.get("pattern"), "tour.js"))
    for path in texts:
        left = [(number, line.strip()) for number, line in enumerate(path.read_text(encoding="utf-8").splitlines() if path.is_file() else [], 1) if "TODO" in line]
        is_open = is_open or bool(left)
        for number, line in left[:8]:
            print(f"OPEN  {path}:{number}  {line[:110]}")
        if len(left) > 8:
            print(f"OPEN  {path}: {len(left) - 8} more lines with TODO")
    if is_open:
        print("REFUSED  Finish these first. Nothing was run.")
        return 1
    is_list = source.get("pattern") in LISTS
    command = [sys.executable, "-B", str(SKILL / "scripts" / ("audit_list.py" if is_list else "audit_tour.py")), str(work / "audit.json"), "--shots", str(work / "shots")]
    for key in ("serve", "run", "app"):
        command += [f"--{key}", source[key]] if source.get(key) else []
    result = subprocess.run(command).returncode
    if result == 0:
        print(f"LOOK  {work / 'shots' / ('' if is_list else 'sheet.png')} shows it at every size. Judge it before you report.")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, epilog="""exit codes: 0 done or passed, 1 open questions or findings, 2 bad input or no browser
examples:   guide.py start index.html --serve . --after '[{"click": "#add"}]' --into . --work /tmp/guide
            guide.py start index.html --serve . --pattern hint --target "#export" --into . --work /tmp/guide
            guide.py start http://localhost:3000/ --run "npm start" --app . --work /tmp/guide     facts and questions only
            guide.py check --work /tmp/guide""")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("start", help="read the page, copy the engine, write the draft and the worksheet")
    one.add_argument("url", help="the page, or a path with --serve")
    one.add_argument("--after", metavar="JSON", help="presses that show the form or panel, such as '[{\"click\": \"#add\"}]'")
    one.add_argument("--pattern", choices=("tour", "hint", "checklist", "whatsnew"), default="tour")
    one.add_argument("--target", metavar="SELECTOR", help="the control, for --pattern hint")
    one.add_argument("--by-hand", action="store_true", help="you build it from the app's own parts. Nothing is copied, and check still proves it")
    one.add_argument("--into", metavar="DIR", help="app folder for the engine and pattern draft. Leave it out to keep the app unchanged")
    one.add_argument("--work", metavar="DIR", help="folder outside the project for the worksheet, audit config and pictures")
    add_source_options(one)
    two = commands.add_parser("check", help="refuse open questions, then audit everything")
    two.add_argument("--work", metavar="DIR", required=True)
    args = parser.parse_args()
    try:
        return start(args) if args.command == "start" else check(args)
    except BadInput as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
