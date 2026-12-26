# Plan the stops

Load this for a plan without a build, or when a tour has several roles, more than four stops, or a saved place.

## A plan in chat

If the app can run, `guide.py start` without `--into` gives the labels and the questions this app raises, and changes nothing. Then give the pattern and why, the launcher, the stop table, and what happens on skip, failure, and leaving halfway. Mark each label you have not seen on the live screen as "to confirm". End with the one or two decisions that change the work. No files, no code, under 250 words.

## Three depths

| Depth | Sounds like | Build |
| --- | --- | --- |
| **Overview** | "What is this screen for?" | 1 to 3 stops on regions. No practice |
| **Standard** | "Show them how to save a report." | About 4 stops: one task to a visible result |
| **Deep** | "Teach everything here." | Chapters of about 4 stops, each its own tour. [patterns.md](patterns.md#chapters-and-a-help-place) |

## Pick each stop

1. Write the finish first: what will the learner see that proves they did it?
2. List the actions that lead there, from the live screen. Two actions with one verb are still two actions. "Restore defaults" and "Import settings" keep different data.
3. Drop every stop that names something its label already explains.
4. Order an overview as the screen reads, top to bottom. Order a task by what each step needs. If the order jumps back, fix it or explain it in the text.

## Three kinds of stop

| Kind | Moves on with | Rules |
| --- | --- | --- |
| **Orient** | Next | Points at a region. Says what it is for and where to begin. |
| **Explain** | Next | Says what a control or status means and when it matters. |
| **Practice** | the app's own result | One observable action. Any stop that says "press" or "type" is practice. Show **Skip practice** when later stops can live without it. |

A click is the right finish only when the click is the lesson, such as opening a menu. A form is one stop with `fields`: the ring goes from field to field, then to the button. With an engine that cannot do this, make one stop per field, and let nobody reach Save with a required field empty.

Practice on real data can do harm. For send, delete, publish, or reset, use sample data or stop before the last confirm. Keep the app's own validation and permission checks.

## Write the text

- Title: the action or outcome, in up to about five words. Body: one or two short sentences.
- Use the exact label from the screen, in the language on the screen.
- Say what happens. Leave out jokes and praise.
- Write each language on its own terms, not word by word. For Arabic use plain Modern Standard Arabic. Its usual word for "practice" can also mean "app", so check that "Skip practice" does not read as "skip the app".

## Roles and features

- Decide access in the app's own permission code. The tour only asks it (`when`).
- For Deep, list every capability in scope with its role, its needs, and its result, including empty, error, and no-permission views. Check the list against the tour in both directions: no capability without a stop, no stop without a capability.

## Resume

Restart short tours. Save a place only for long ones: `{ tour, step, version }` for this user, in the app's existing storage, written at each step. On return, check the route, role, and target before offering it. If the step is gone, offer the chapter start. Keep skipped, left, and finished apart, because leaving early can mean the person found the answer.
