# Is it really finished?

For "is it done?", "check it", or a check of someone else's work. Look and report. Edit only if the user asked for fixes too.

## 1. List what was promised

Take it from the request, the ticket, the plan, and the message that said "done". One line each: who can do what, and what they see. Add the rules of the project that touch it. This list is what you test, not the code.

## 2. Work on a copy

```bash
python3 <this-skill>/scripts/work.py open <repo> --mode prove --request "<their words>"
cp -R <repo> <work folder>/try        # run, seed, and break things here
```

The worksheet lists what to try in this app. `work.py close <work folder>` prints ready commands, and does not close when anything in the project changed.

Use a free port, invented data, and no real mail or payment. Save the process id of a server that you start (`echo $!`) and stop only that one. Never use `pkill` or `killall`: another server of the user may match.

## 3. Choose the proof

| Question | Tool |
| --- | --- |
| Does the task work from the normal entry point, for each person? | `walk.py`: click, fill, see, one session per person |
| What does the second person see after the first one acts, also on an old screen? | `walk.py` with two people. Pages stay open |
| Phone width, direction, raw values, names of controls, contrast | `walk.py` with `check`, or an address alone |
| Who can call what? Does an answer leak a field? | `probe.py` access, with `--repo` for routes nobody checked |
| Double click, two approvers, retry | `probe.py` race, with `after` to count the effect |
| Can every row be reached? | `probe.py` pages |
| Bad and hostile input | `probe.py` inputs |
| Was a reader of the new value missed? | `impact.py --siblings old,values --added new` |
| Do numbers agree? | `reconcile.py`, or add up the rows |
| Missing translations, leftovers, extras, weaker tests | `finish.py check` |

Each has examples in `--help`. Without Python or a browser, do the same by hand and say so. Mobile and desktop apps: the same list, on a simulator or a device. A simulator is not a device.

A `walk.py` file for a handoff looks like this:

```json
{"base": "http://localhost:3000",
 "people": {"sara": {"cookies": {"sid": "sara"}}, "omar": {"cookies": {"sid": "omar"}}},
 "steps": [
  {"as": "omar", "open": "/queue"}, {"see": "Taxi"},
  {"as": "sara", "open": "/claims"}, {"click": "Cancel", "in": "Taxi"}, {"see": "Cancelled"},
  {"as": "omar"}, {"click": "Approve", "in": "Taxi"}, {"see": "Sara cancelled"},
  {"check": [360, 1280]}]}
```

## 4. Try to break it

Take the cases of the kinds involved: `python3 <this-skill>/scripts/cases.py <kinds>`. Go first where a fault is silent: counts, exports, jobs, mail, old records, the second page, the other language, the other role.

## 5. Report

One verdict: finished, finished except for these, or not finished. Then the findings, worst first:

> **Omar can still approve a claim that Sara cancelled**, when his list was open before. Seen: cancelled as Sara, pressed Approve in Omar's old window, and the claim became approved. `src/claims.js:41` checks the status before the write, not in it.

Give for each: who is hurt, the steps, and the place. Then what held up, in one line, and what was not run. Leave out style remarks and guesses. If nothing is wrong, say so.
