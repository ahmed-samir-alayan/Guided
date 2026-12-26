# Guided Build examples

Say these in a project, in your own words. The notes describe what the skill asks of the agent. They are not recorded answers.

## Start an app

```text
/reason-before-build start
We lend laptops and projectors in the office and keep losing track.
I want to see who has what and what is late. Just build it.
```

The agent names its assumptions, builds one path from lending to return, and opens it as a person would. It leaves out accounts and an admin page, because nobody asked.

## Add a status without breaking a count

```text
Let staff cancel their own expense claim until a manager decides.
```

The agent opens the work with one command and gets questions about your app: which jobs, counts, and exports read the status, who is told, and what an old screen shows. It asks you only what your policy does not answer, and gives the cancel its own date. It tries the case where the manager's screen is older than the cancel.

You can look yourself, before anyone edits:

```sh
python3 scripts/impact.py . --siblings submitted,approved,rejected
```

```text
DECIDE (7): a new value reaches or breaks these
  jobs/reminder.js:6  schedule  [negative test, so the new value passes it]  ...
  src/export.js:3  export  [lists several values]  ...
READS A FIELD WRITTEN WITH IT (1): is this still true for a new value?
  src/summary.js:4  const done = items.filter((item) => item.closedAt)
```

## Find a cause

```text
The overview says 5 overdue. When I open the list I see 3. Mornings only, I think.
```

The agent repeats it with a fixed time, compares the rows behind both numbers, and changes nothing until it can turn the fault on and off. Then it looks for the same mistake in other files, and tells you what the bug already did.

## Ask if it is really finished

```text
/reason-before-build prove the transfer feature. Do not change anything.
```

The agent works on a copy. You get a verdict, then each fault with the steps that show it.

## Walk a handoff between two people

```json
{"base": "http://localhost:3000",
 "people": {"sara": {"cookies": {"sid": "sara"}}, "omar": {"cookies": {"sid": "omar"}}},
 "steps": [
  {"as": "omar", "open": "/queue"}, {"see": "Taxi"},
  {"as": "sara", "open": "/claims"}, {"click": "Cancel", "in": "Taxi"}, {"see": "Cancelled"},
  {"as": "omar"}, {"click": "Approve", "in": "Taxi"}, {"see": "Sara cancelled"},
  {"check": [360, 1280]}]}
```

```sh
python3 scripts/walk.py steps.json --out /tmp/pictures
```

Omar's page stays open while Sara acts, so this is the old screen that people have in real life.

## Only an opinion

```text
Read docs/proposal-manager-dashboard.md. Is it worth building? Just tell me here.
```

The agent looks for what you already have and may say that nothing new is needed. It touches no file.

## A small change

```text
Change the orders page size from 20 to 50.
```

One edit, one check, a short reply.
