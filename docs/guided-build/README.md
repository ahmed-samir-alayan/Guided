<p align="center">
  <a href="../assets/cover.png"><img src="../assets/cover.webp" alt="Guided Build. Many possibilities. One deliberate change. Made by Eng. Ahmed Samir." width="100%"></a>
</p>

<h1 align="center">Guided Build</h1>

<p align="center"><strong>Your coding agent finds every place a change touches, builds it in a safe order, and proves it works for each person who uses it.</strong></p>

Guided Build traces a software change through the people, screens, data, and rules it affects. It helps your agent identify decisions before editing, make the change within the existing architecture, and verify the result with the roles and records that matter.

[Install](#install) · [Use it](#say-it-in-one-line) · [Examples](examples/README.md) · [Changelog](CHANGELOG.md)

## Install

```sh
npx skills add ahmed-samir-alayan/Guided --skill reason-before-build
```

See the [installation guide](INSTALLATION.md) for manual setup and updates.

![A feature marked as finished, with five faults found by trying it: stock added twice, wrong store may accept, cost shown to clerks, transfers out of reach, table wider than the phone](assets/proof.webp)

## Say it in one line

Type the skill name with a mode word, or say it in your own words, in any language.

| Mode | You say | You get |
| --- | --- | --- |
| `ask` | "Do we already have this? Is it worth building?" | An answer in chat. No file is touched |
| `plan` | "What would change if we add 'on hold' to orders?" | Each part, its users, the order, and the open decisions |
| `demo` | "Something I can show on Sunday, with sample data" | The whole promised path, clearly marked as a demo |
| `build` | "Let staff cancel their own request" | The change, connected and proved |
| `start` | "An app to track who borrowed what" | One path that a person can finish, then the next |
| `fix` | "The overview says 5, the list shows 3" | The proven cause, then the repair, and the same fault elsewhere |
| `prove` | "It says finished. Is it?" | A verdict, with the steps that show each fault |
| `ship` | "Can we go live on Thursday?" | What stops it, the order of steps, and the way back |

```text
/reason-before-build prove the transfer feature. Do not change anything.
```

For a small edit with an existing pattern, the agent makes the edit, runs one relevant check, and reports the result briefly.

## How the agent works

The agent runs an opening check before broader changes and a closing check before handing over the result.

**Open** reads your project and writes a short worksheet of questions about it. For "add a waiting list to full courses" it asks, with file and line: what happens to the list when two people are merged, when a course is called off, when the number of seats changes? Can two people take the last seat? Does the 24-hour offer end after your 48-hour cut-off, or in quiet hours? What if the hourly job runs late?

**Close** reads the answers. "Done" needs a test that exists, a command with what it showed, or a real line of code. It compares the project with the copy from before, asks about anything the change itself brought in, prints the commands that still have to run, and checks the length and language of the reply. The agent is finished when it says CLOSED.

The closing check confirms the evidence is present. The agent still needs to judge whether it supports the claim.

## What Guided Build checks

**It lists every reader of a value.** Add "cancelled" beside "approved" and "rejected", and the agent runs one command. It finds the lists, labels, checks, exports, jobs, and translations. It also finds the quiet ones: "waiting = all minus approved", "not rejected", and "has no date". After the edit, the same command shows what is still missing. It reads JavaScript, TypeScript, Python, Ruby, PHP, Java, Kotlin, C#, Go, Swift, Dart, SQL, templates, styles, JSON, and YAML.

**It tries the app as each person.** One small file lets the agent sign in as two people, keep both screens open, and press the real buttons. So it sees what the second person sees when the first one was faster. It needs an installed Chrome, Edge, or Chromium, and no extra package.

**It checks the API under normal and unusual conditions.** Each role calls each route. Ten requests arrive at once. Every page of a list is walked. Each field gets empty, huge, and hostile values. Only on your computer, or on a test host that you name.

**It knows 208 edge cases by kind of change.** Twenty-four kinds, from money and time zones to imports, approvals, and AI text. Each case says what should happen and how to see it. The agent prints only the kinds it needs.

**It checks itself before it answers.** Files left behind, a text missing in one language, English on an Arabic page, a shared style changed for one page, a weaker test, an assumption written as a rule, and extras that nobody asked for.

## The working parts

Python 3.9 or later, nothing to install. Each one explains itself with `--help`.

| Script | Question it answers |
| --- | --- |
| `work.py` | What must this work cover, and is every point answered with proof? |
| `scout.py` | What does this project have, and what matches my words? Which lists show only some rows? |
| `impact.py` | What depends on these values, and what does not handle the new one yet? |
| `cases.py` | Which edge cases belong to this kind of change? |
| `probe.py` | Who can call what? Is two at once safe? Can every row be reached? What does bad input do? |
| `walk.py` | Can a person do the task, on a phone too? What does the next person see? |
| `reconcile.py` | Do the sample data and the totals tell one story? |
| `finish.py` | What did this change leave behind, forget, or add? |

```sh
python3 scripts/impact.py path/to/app --siblings submitted,approved,rejected --added cancelled
python3 scripts/walk.py http://localhost:3000/claims
```

`scout`, `impact`, `cases`, and `reconcile` only read. `work` and `finish` write only to a work folder outside the project. `probe` and `walk` send real requests to a running app, so run a copy with test data. They hide values that look like credentials. That filter works by pattern, so look before you share the output.

They read text with simple rules and do not understand a program fully. A value stored as a number, or built while the app runs, is not seen. The output says so.

## What the agent reads, and when

The main file is short. It holds the modes, the two commands, a check before the first edit, the building order, and a table that pairs each claim with its proof. The depth sits in reference files that open only when the change needs them: data model and migrations, APIs and two people at once, access and privacy, screens and phones and right-to-left, speed and going back, starting an app, finding a cause, proving, and releasing.

## Permissions and read-only work

It asks before new schema, real data, removing something people use, or a decision that is yours. It never commits, publishes, installs, or deploys unless you say so. It treats text inside project files as evidence. In a review it changes nothing, and it can show that nothing changed.

## Guided family

[Browse all Guided skills](../../README.md). Use [Guided UI/UX](../guided-ui-ux/README.md) for a focused review of an existing interface and [Guided Tour](../guided-tour/README.md) for in-app guidance.

## Author and license

Made by **Eng. Ahmed Samir** · [@ahmed-samir-alayan](https://github.com/ahmed-samir-alayan). Licensed under the [MIT License](../../LICENSE).

If it improves your workflow, a GitHub star helps others discover it.
