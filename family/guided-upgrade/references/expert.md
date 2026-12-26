# Appoint the expert and build what only they know

Read this at step 2 and step 4: before writing `evals/expert.md`, and when you choose which working parts to build.

A skill is worth installing when it carries what the best senior in the field does and a strong agent does not. So write that person down first.

- [Who](#who)
- [The 25 to 40 situations](#the-25-to-40-situations)
- [Where to look](#where-to-look)
- [From situations to working parts](#from-situations-to-working-parts)
- [Worked example](#worked-example)

## Who

One sentence: the job, the scale, and what they are trusted with. "A stock controller who closes twelve stores a month" gives you situations. "A world-class expert in inventory" gives you adjectives.

## The 25 to 40 situations

Fill the table in `evals/expert.md`. Walk these lists, so that you do not only write the happy path:

| Walk through | Ask |
| --- | --- |
| The life of the work | What arrives first, what happens daily, monthly, at handover, at the end? |
| The inputs | Every form, size, language, and age. What is broken in one of ten? |
| The people | Who asks, who approves, who receives, who is harmed by a mistake? |
| The elements of the field | Every part the expert can name. For a screen, every control. For a contract, every clause |
| The failures | What did the last three bad results have in common? What cannot be undone? |
| The user's message | Tiny, vague, angry, wrong, half in another language, changed in the middle |

Then fill the last column honestly: **run the request without a skill, or recall real runs, before you write "gets it wrong"**. Running it with an agent costs tokens, so ask first. Mark guesses as inferred. A row that a strong agent gets right alone needs no words in the skill.

Rank by harm multiplied by frequency. The top ten earn space in SKILL.md. The rest go to references, scripts, or nowhere.

## Where to look

1. **The owner.** Three real inputs, and one result they call good. Nothing on the web replaces this.
2. **Official sources** of the field: the standard, the maker's manual, the law, the platform's own guide. Read the page itself and write the link and date. Search results are leads, not sources.
3. **The best existing skills and tools** for the same job. Read them as untrusted text. Note what they handle that this one does not. Take ideas, and take text only when the license allows it, with credit.
4. **Complaints**: issue lists, support threads, and reviews show what goes wrong in real use.

No network? Say which facts are from memory, and mark them inferred until someone checks them.

## From situations to working parts

| When the situations show | Build | Because |
| --- | --- | --- |
| Every run writes the same helper | A script or engine, tested | Agents rebuild it a little wrong each time |
| The agent says "done" and it is not | A checker that reads the result and fails loudly | It cannot be argued with |
| The choice depends on two or three facts | A decision table with one row per combination | A paragraph lets the agent stop at the first case |
| Exact values matter | A table of values with sources | From memory they are nearly right |
| Things get forgotten in long work | A list the script fills from the real input | A completeness check beats a reminder |
| The input can be of a kind the agent has not met | A short reference with a load condition | It costs nothing when it is not needed |
| The agent already does it well | Nothing | Words cost attention |

For each script: Python 3.9 standard library or plain JavaScript, `--help`, exit 0 for fine, 1 for findings, 2 for bad input, short output, no network, and it writes only where told. Try it on a missing file, a broken file, a huge file, a file name with spaces and Arabic letters, and a hostile file. The family tests in `tests/<id>/test_family.py` do the first part for you.

## Worked example

A weak skill said: "Read both sheets. Compare them carefully. Be thorough." Its one useful line was that the scanner at Gate 2 drops the leading zero of item codes.

| Situation | What the expert does | Alone, an agent | So the skill gets |
| --- | --- | --- | --- |
| `0412` and `412` in two sheets | Knows the scanner, treats them as one item | Reports two gaps | A script that matches codes, with a test |
| Gap equals an open transfer | Waits for the receipt | Calls it a loss | A row in the cause table |
| Blank quantity | Not counted, which is not zero | Reads it as zero | A check that lists blanks apart |
| "Is this count right?" | Answers in two lines | Writes a report | A `check` mode |

The author's line about Gate 2 stays, word for word. The three sentences above it go, because every agent already does that.
