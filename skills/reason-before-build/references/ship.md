# Ready to release?

Do only what was named: a check, the notes, or the release itself. A check changes nothing. Commit, push, publish, deploy, and running a migration on real data each need the user's words.

## 1. Know what goes out

`git log <last release>..HEAD` and the difference in files. Sort it: visible to users, data, settings, access, outside effects, only inside. Anything nobody expected is the first finding. Half-finished work that goes out with it needs a flag or a wait.

## 2. Check what stops a release

| Check | Stop when |
| --- | --- |
| Clean build and tests, from a fresh copy with the locked versions | They fail, or need something only on one machine |
| Main task of each changed part, in the release build | It was seen only in development mode |
| Schema | The running version breaks on the new schema, or a step locks a large table. See [data model](data-model.md) |
| Settings | A new one is missing in the target. Compare names, never print values |
| Access | A new route has no check by role |
| Secrets | One is in the code, the history, or the browser files |
| Old clients | A phone app in the shops, a partner, or a saved link breaks |
| Way back | Nobody has tried it, or it cannot work after the data step |
| Outside effects | The first run will send mail, charge, or delete, without a small first batch |
| Known faults | One loses data, leaks data, or stops the main task |

Warnings that do not stop it: a new dependency with a known weakness that is not reachable, slower pages, missing texts in a minor place.

## 3. Order it

```text
backup -> expand the schema -> deploy -> check the main task -> open to a few -> open to all -> (next release) contract
```

Write for each step: the command, who runs it, how long, how to see that it worked, and how to go back. Pick a time when people who know it are awake.

## 4. Watch

For the first hour and the first day: errors compared with before, the time of the main request, the number of finished main tasks, and jobs that should have run. Name the number that means "go back", and who decides.

## 5. Report

Start with one line: **ready**, **ready after these**, or **not ready**. Then what stops it, each with its evidence and the smallest fix. Then the steps and the way back. Then what was not run, such as a restore of the backup. Notes for users say what they can do now, in their words, without file names.
