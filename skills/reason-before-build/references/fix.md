# Fix a fault whose cause is unknown

Do not edit until you can turn the fault on and off. A change that makes the symptom vanish without a known cause usually hides it.

Start with `work.py open <repo> --mode fix --request "<their words>"`. Its worksheet lists the usual suspects in this code, with file and line, and asks for each separate cause, the harm already done, and the repair. The sections below say how to answer the rows.

## 1. See it

Repeat what the person did: their role, route, record, saved state, time, language, and version. Write the exact steps and the wrong result in one line. Turn it into a failing test, or a `walk.py` or `probe.py` file, as soon as you can.

Cannot repeat it? Then the difference between them and you is the clue. Change one row at a time:

| What may differ | How to copy it |
| --- | --- |
| Saved browser state, old record shape | Plant it with `walk.py` `storage`, or load an old row |
| Role, team, customer | Sign in as the same kind of person |
| Amount of data: 0, 1, 21, 10,000 rows | Seed it |
| Zone, clock, language | `TZ=...`, a fixed clock, `locale` in `walk.py` |
| Version and cache | Compare what is served with the code: open the file in the browser, look at the build number |
| Order and speed | Delay one answer. Run it 20 times. `probe.py` race |
| Settings and flags | Compare the names of the settings, not their secret values |

Still nothing: add one precise log line at the boundary, say what it will tell, and stop there. Do not guess a fix.

## 2. Halve it

Take the path from input to screen and look in the middle: is the value already wrong there?

```text
stored rows -> query -> rule -> API answer -> client state -> what is drawn
```

- Right in the API and wrong on the screen: the front half. Look at saved state, cache, formatting, and defaults.
- Wrong in the API: compute it from the rows by hand, then look at the filter, join, zone, and rounding.
- It worked before: `git log` on the files, or `git bisect` on a copy, between a good and a bad version.
- Only some records: put a good and a bad record side by side. The first field that differs leads the way.
- Two numbers disagree: list the rows behind each. The rows that are in one and not in the other name the cause.

## 3. One guess, one test

Write: "I think X, because Y. If so, doing Z shows W." Choose the test that could prove you wrong. Change one thing. A guess that fails goes into the notes, so it is not tried again. After three failed guesses, question the starting point: is this the code that runs?

| Sign | Look first at |
| --- | --- |
| Off by one day | Date saved as a moment, the last day of a range, server zone |
| Total is not the sum of the list | Page size, hidden rows, rounding, a join that doubles, a different filter |
| Wrong after a fix that is live | Browser storage, service worker, cached answer, a second copy of the rule |
| Only sometimes | Two at once, order of answers, shared state between requests or tests |
| Only for new, or only for old records | A missing field, a default, a migration that skipped rows |
| Only for one role | A filter in the query, or a second code path for that role |
| Works here, not there | Version, setting, case of file names, missing file in the build, zone |
| Slow after a while | Growing list, leak, missing index |
| Undefined, null, or blank | The first place it became empty, not the place it crashed |

## 4. Prove the cause

The cause is found when all three are true:

- you can explain every symptom that was reported, and the cases that work;
- putting the fault back brings the symptom back, and removing it takes it away;
- it is the first wrong step. Ask why once more: a wrong total may come from a wrong default, not from the sum.

## 5. Repair it

- Fix it where it starts, not at the last place that shows it.
- Reports sent, periods closed, and money paid with the fault stay as they are. Say how many, which, and by how much: wrong figure, right figure. The user decides what to do about them.
- What is still open and uses the same old rule, such as this month's pay, is different: repair it in this work. If you cannot, it is the first thing in the reply, before the next payment or closing.
- Saved records that need repair get a command, not a hand edit. It is safe to run twice, first prints what it would change, and is not run on real data by you.
- Live order: 1. back up, 2. put the new code live, 3. run the repair command, 4. run the check. A repair before the new code is damaged again by the old one.
- Two faults often hide behind one wrong number. Compute what your fix explains. If a difference is left, there is another cause.
- Search for the same fault elsewhere: the same function, the same copied line, the same assumption. `impact.py <repo> --siblings dueOn` lists every reader of a field, in any naming style. Fix it when it is the same cause and small. Otherwise list it.
- Leave one test for each separate cause. Each fails without its own part of the fix. Run it both ways.
- Keep the change small. No clean-up in the same step.

Then repeat the user's own steps, with their old saved state and with a clean start.

## 6. Tell them

At most 200 words, in this order. Leave out how you searched.

1. **The right answer**, with the figure: "3 is right. The overview counted 2 loans that are due today."
2. **What to do now**, in order, with the exact command: put the new code live, then the repair, then the check. "Nothing to do" is fine too.
3. **Each cause in one line.** Say "likely" when it is not proven, and what would settle it.
4. **What else it affected:** the number of messages sent, periods closed, or people paid, with the wrong and the right figure. Say that you did not change them.
5. **Not run.**
