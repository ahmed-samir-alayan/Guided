# Patterns: which kind of help, and how to build it

Load this for a checklist, what's new, a hint after a mistake, an empty state, or several guides together.

## Contents

- [Choose](#choose)
- [Do not nag](#do-not-nag)
- [Install the extras](#install-the-extras)
- [Hint and beacon](#hint-and-beacon)
- [Hint after a mistake](#hint-after-a-mistake)
- [Checklist](#checklist)
- [What's new](#whats-new)
- [Empty state](#empty-state)
- [Chapters and a help place](#chapters-and-a-help-place)
- [Numbers worth knowing](#numbers-worth-knowing)

## Choose

| Ask | Yes | No |
| --- | --- | --- |
| Would a better label, default, or layout remove the question? | Fix that. Say so to the user | go on |
| Is the help about what to do on an empty screen? | Empty state | go on |
| Did something change for people who already know the app? | What's new, on the button it lives behind | go on |
| Do people fail at one spot that you can name? | Hint after a mistake | go on |
| Is it one control? | Hint | go on |
| Is it setup that takes days or has no fixed order? | Checklist. Each item may start a short tour | go on |
| Is it one task on one or two screens? | Tour | Chapters |

**Do not build a tour** when the screen changes every week, when the task is one press, when the only reason is "every app has one", or when the real fault is a slow or broken feature. In a test with 70 people on four simple phone apps, those who read a tutorial did no better than those who skipped it (91% and 94% success), and they found the tasks harder ([Nielsen Norman Group, 2020](https://www.nngroup.com/articles/mobile-tutorials/)).

## Do not nag

These rules cover anything the person did not ask for. `createQuiet` applies them.

| Rule | Default |
| --- | --- |
| Show | a dot, never an open card |
| How often | one new thing a day, three times in all |
| At once | one |
| Never while | a tour or dialog is open, or someone types |
| "Got it", or using the control | ends it for good |
| Help | can always bring it back |

Keep what was seen with the account when the app has one: pass `store: { get, set }`. Browser storage forgets on the next device.

## Install the extras

Copy `guided-extras.js`, `guided-extras.css` and `guided-extras.d.ts` beside the engine files. For a small app without a build step, make one file:

```bash
python3 <skill>/scripts/build_one_file.py --extras --out <app folder>/guided.js     # window.GuidedTour has everything
```

All of them use the same card, keyboard rules, `--gt-*` colors, and right-to-left layout as the tour. Labels are functions or plain values, in every language the app has.

## Hint and beacon

```js
const quiet = createQuiet();                               // one for the whole app
const hint = createHint({
  id: 'export', target: '#export', title: () => t.exportTitle, body: () => t.exportBody,
  labels: () => ({ done: t.gotIt, tip: t.tip }), launcher: () => document.querySelector('#help'), quiet,
});
helpItem.onclick = () => hint.show();                      // asked for: the card opens
hint.offer();                                              // not asked for: a dot, if the rules allow it
```

- For a hint that opens only from Help, a one-step `createTour` does the same without the extras.
- Say what the control is good for, not its name again.
- One dot on a screen. Two dots mean the screen needs work.

## Hint after a mistake

```js
const nudge = createNudge({ scope: '#invoice-form', hint, errors: 2, idle: 15000, rage: 4 });
// where the app shows its own error:   nudge.fail();
```

It offers the dot after two refused tries, a long pause inside `scope`, or four fast presses on one spot. It takes no focus and opens no card. Set a value to `0` to turn that trigger off. Say what the rule is ("Use the number only"), never "Having trouble?".

## Checklist

`guide.py start --pattern checklist` writes this with the page's own sections. Fill it:

```js
const list = createChecklist({
  id: 'setup', root: () => document.querySelector('#setup'), title: () => t.setupTitle, labels: () => t.setupLabels,
  load: () => api.get('/setup'),                           // the app's own rule: { name: 'done', label: 'todo', check: { state: 'waiting', … } }
  when: () => account.status === 'setup',                  // finished, live, and paused accounts never see it
  hidden: { get: () => account.hidesSetup, set: (value) => api.put('/me', { hidesSetup: value }) },
  items: [
    { id: 'name', label: () => t.nameIt, detail: () => t.nameWhy, run: () => landOn('#name-section') },
    { id: 'label', label: () => t.print, detail: () => t.printWhy, run: () => landOn('#labels', { open: () => showTab('labels') }) },
    { id: 'check', label: () => t.taxCheck },
  ],
  finish: { text: () => t.ready, action: { label: () => t.publish, run: publish } },
});
list.show({ isAsked: false });                             // respects Hide, and stays away when all is done
helpItem.onclick = () => list.show();                      // the way back
```

The rules, each proven by `guide.py check`:

| Rule | How |
| --- | --- |
| No rule of its own | `load` asks the rule that refuses the last action. If only the refusal knows what is missing, let the app answer that as a list, and use the same answer in both places. A copy in the page will say "ready" while the server refuses |
| Somebody else must act | `{ state: 'waiting', note: 'Mona checks it. Sent on Monday.', actions: [remind, other route] }`, from the first visit |
| The exact place | `landOn(section, { open })` opens the tab or fold, scrolls it out from under the bar, and focuses the first field |
| A refusal names what is missing | In the same words as the list |
| Hide follows the person | `hidden` keeps it with the account. Without accounts, leave it out |
| Roles | `{ state: 'theirs', who: 'Karim' }`: whose it is, and no button, not even a gray one |
| Removing something unticks it | The state is read each time. A press never ticks |
| State in words | Done, Waiting, To do stand beside the icon |
| One clear finish | One sentence and the next action. On the next visit the list is gone |
| The page agrees | A line such as "send this link" while the link is dead is fixed, or reported |

Three to five items. The first gives a result in a minute. Put the list in the page, where a new person has empty space. No countdown, no "you are falling behind", no block on the rest of the app.

## What's new

```js
const news = createNews({
  launcher: () => document.querySelector('#updates'), title: () => t.newsTitle, since: user.createdAt, labels: () => t.newsLabels,
  items: () => [{ id: 'export', date: '2026-12-01', title: t.n1, body: t.n1body, action: { label: t.showMe, run: () => exportTour.start() } }],
});
updatesButton.onclick = () => news.open();
```

- A dot on a button the app already has. It never opens by itself.
- `since` keeps old news away from someone who joined yesterday.
- Newest first, five at most. Title: what people can do now. Body: one sentence. Leave out fixes and version numbers.
- The dot goes when the list was opened. Drop an item after about two months.

A change that breaks someone's habit (a button moved, a default changed) also deserves a hint on the new place.

## Empty state

This is part of the page, not a layer. Four parts: what will be here, why it helps, one button that makes the first one, and, if useful, a link that starts the tour.

| Kind | Say |
| --- | --- |
| Nothing yet | "No tools yet. Add one and members can borrow it." + **Add a tool** |
| Nothing found | What was searched, and a way to clear the filter. No "add" button first |
| No permission | Who can give it |
| Failed to load | Try again. Never show it as "nothing yet" |

Real sample data beats a picture of data. Mark it as a sample and let people remove it in one press.

## Chapters and a help place

- Each chapter is its own tour of about four stops with a stable id, named by outcome: "Record a sample", not "Chapter 2".
- Put them in the existing Help menu. Add "Setup list" and "What's new" to the same menu, so that everything can be found again.
- If an area already has its own guide, link to it.
- An app with more than about eight guides needs search in the help place, not more tours.

## Numbers worth knowing

Vendor data from their own customers. Use it to choose a size, not as a promise.

- Tours with four steps finish most often, and past five steps more than half of the people leave. Tours opened from a launcher finished at 67%, others at 31% ([Chameleon, 2025](https://www.chameleon.io/benchmark-report)).
- Checklists with 3.7 items on average were finished by 62% of people ([Appcues, 2025 data](https://www.appcues.com/blog/product-adoption-benchmarks)). Other vendors publish much lower numbers, so measure your own.
