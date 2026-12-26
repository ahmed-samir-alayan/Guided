<p align="center">
  <a href="assets/cover.png"><img src="assets/cover.webp" alt="Guided Decisions. Evidence before the call. A skill by Eng. Ahmed Samir." width="100%"></a>
</p>

<h1 align="center">Guided Decisions</h1>

<p align="center"><strong>One call you can act on, and the exact number that would change it.</strong></p>

<p align="center">
  <a href="#install">Install</a> · <a href="#what-you-can-ask">What you can ask</a> · <a href="examples/README.md">Examples</a>
</p>

---

You ask: "Two storage offers. We expect 180 pallets a month, maybe 90, maybe 260. Which one?"

A plain comparison looks at the two offers. This skill also finds the plan that nobody listed:

| Plan | Cost for the year at 180 pallets |
| --- | --- |
| **Reserve 3 blocks, and pay by pallet for the other 30** | **17,820 USD** |
| Reserve 4 blocks | 19,200 USD |
| Pay by pallet for everything | 20,520 USD |

Then it tells you what the table hides:

- **Where it turns.** From 193 pallets a month, a fourth block pays for itself. You expect 180.
- **What a bad year costs.** Reserved blocks stay paid. At 90 pallets this plan costs 4,140 USD more than paying by pallet.
- **Whose yes it needs.** An approval for one offer does not cover a mix of two. It says who has to agree, and at what amount.
- **What to send.** A message to the supplier that asks the right questions, promises nothing, and does not show your budget or the other offer.

Try the sum yourself from the skill folder: `python3 scripts/compare.py --example mix | python3 scripts/compare.py -`

It starts only when you name it. A yes or no question gets a few sentences, not a report.

## What you can ask

Say it in your own words, in any language, or type the word after the skill name.

| Word | You ask | You get |
| --- | --- | --- |
| `quick` | Does the approval still cover this? | Yes or no, the number that decides, the next step |
| `choose` | Which quote, tool, or design? Build or buy? | One pick, its margin, and where it turns |
| `rank` | What should we do first with 40 days of work? | The best set that fits, in order, and what the next free days would add |
| `continue` | We are halfway and over budget. Finish or stop? | The best path from today. Money already spent is left out |
| `launch` | Go or no-go on Tuesday? | Go, go smaller, or not yet, and the stop rule |
| `test` | Roll out now, or try it first? | What the trial is worth against its price and delay |
| `check` | Does this report prove the claim? | What it supports, and the cheapest test that would settle it |
| `approval` | Can we go ahead on the yes we have? | What it covers, and whose yes is missing |
| `message` | Write to the vendor | Words ready to send that give nothing away |
| `people` | The team is split. Who should we hire? | What they really disagree on, or a fair way to choose |
| `urgent` | It is failing now | The first safe action, and when to look again |
| `revisit` | What did we decide, and how did it turn out? | What still stands, and expected against happened |
| `brief` | Something to show the director | One page, on screen or on paper |

## From a folder of files to a page you can present

Hard decisions hide in several files: a contract, two emails, a price list, a note about who may sign. Here the skill has a tool that asks and reviews. The agent does the thinking and writes the page.

1. **A reading sheet.** Part A holds what is already worked out: the real last safe moment of each deadline with weekday and hour, amounts with and without tax, who may sign up to what, and every sentence that binds, promises, or allows something, with its file and line. Part B asks up to 18 questions about this case.
2. **The agent answers and writes.** Questions such as: does something free settle the open point before the deadline? What does silence mean? Why can the plan that somebody sent not run? For work under limited days or money, a search finds the best set, and says what it assumed.
3. **A look over.** It compares the page, the reply, and the messages with the sheet, and names at most ten things that are missing, the most harmful first. It ends after three rounds.

Here is one made-up case. A school has 48 carpenter days, a budget, and seven repairs. The obvious plan takes the repair with the highest saving first, and saves 150,000 a year. The search finds another set that saves 162,000. It holds only if the windows take 21 days or less, and two people disagree about that number. So the page says: call the window firm first, before the price of the fallback plan runs out.

Text, Markdown, CSV, email, Word, and Excel files are read. Scans and PDF files are named, so that the agent opens them itself.

## One page to show

Ask for a brief and you get a single page that opens anywhere and prints on one A4 sheet, in English or Arabic. The chart is drawn from the same numbers as the answer, and numbers in the text that are not in the sums are reported before you send it.

<p align="center">
  <img src="assets/brief.webp" alt="The same decision brief in English and in Arabic: the call, the reasons, the options side by side, a chart of where the answer changes, the open approval, and the first step." width="100%">
</p>

## The calculators behind it

Python 3.9 or later, no packages, no network, and no hidden weights. Numbers are exact fractions, and units are checked, so a monthly price cannot be added to a yearly one.

| Kind | Answers |
| --- | --- |
| `compare` | Which option, which size, which mix. Limits, scenarios, turning points, smallest worst case, approval |
| `rank` | The best set that fits a limited capacity, with must-dos and dependencies |
| `stages` | Go on, change, or stop, step by step, with the cost of leaving |
| `test` | What a test is worth, and when it cannot change anything |
| `forecast` | An estimate corrected by similar past cases |
| `rate` | What 0 failures in 60 tries proves, and whether two groups really differ |
| `sum` | Side sums, and the largest amount that still fits a limit |

It proves the sums, not the inputs, so a guess stays marked as a guess. It does no interest, loan, or discounting calculations. Without Python, the agent works through the same questions by hand.

A second script reads a draft before you send it: numbers with no source, promises, leaks, and length.

```sh
python3 scripts/check.py draft message.txt --as message --to "Vendor B" --data choice.json
```

It is a word list and a number check, so it can miss a promise in unusual words. Read the message once yourself.

## Keep a decision alive

Ask the skill to save a decision and it keeps one short record in your project. Later you can list what is due, and compare what you expected with what happened:

```sh
python3 scripts/check.py due <your project>/.reasoned-call/decisions --within 14
python3 scripts/check.py outcomes <your project>/.reasoned-call/decisions
```

Memory is off until you ask for it. "Chat only" and "read only" always win.

## Install

Copy the whole [guided-decisions folder](../../skills/guided-decisions) into your agent’s skill directory. For Claude Code, that is `~/.claude/skills/guided-decisions/`, or `.claude/skills/guided-decisions/` inside one project. Follow the [installation guide](INSTALLATION.md) for other agents and for updates.

Then name the skill in your request. In Claude Code you can type `/guided-decisions`. In Codex, use `$guided-decisions`.

```text
Use Guided Decisions to compare the two options below.
My goal is [outcome]. The hard requirements are [limits].
We expect [amount], it could be [low] to [high].
[Name] has approved [what, up to how much].
```

[More example prompts](examples/README.md).

## Guided family

[Browse the full skill collection](../../README.md).

Guided is a family of reusable guidelines for AI agents. Each skill teaches the agent what to inspect, how to handle the task, and how to check its result.

- [Guided Build](../guided-build/README.md) — Evaluate and verify application changes.
- [Guided Tour](../guided-tour/README.md) — Build walkthroughs that help people use a product.
- **Guided Decisions** — Compare options and make evidence-backed recommendations.

## Author and license

Made by **Eng. Ahmed Samir** · [@ahmed-samir-alayan](https://github.com/ahmed-samir-alayan). Formerly named Reason Call.

Free to use, change, and share under the [MIT License](../../skills/guided-decisions/LICENSE), in commercial work too. A link back is appreciated and not required, and replies never carry a credit line.

If it improves your workflow, a GitHub star helps others discover it.
