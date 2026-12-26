# Workflow design and verification

Use the sections that match the change.

## Trace one record through the roles

Fill one line per step, first as a design and later as the proof:

```text
Actor -> action -> record and new status -> who sees it, and where -> their next action
```

As a proof, walk it with `walk.py`: one session per person, all left open, so the second person acts on an older screen. Then look for the usual gaps:

- **Dead end:** a status that nobody can act on. Name the owner, and the deadline if there is one.
- **Blind approval:** the reviewer cannot open the evidence behind the item.
- **One-way trip:** the sender never learns the result or the reason.
- **Mixed identity:** the person and their assignment are one record. Keep them apart. Store who holds it, its scope, its dates, and what it allows. Ending it must keep past history.
- **Changed after approval:** decide which later records still point to the old version, which update by themselves, and which need a person to look again.
- **Unwritten policy:** delegation, absence, or self-review has no rule. Ask. Do not choose silently.

For a proposal across roles, list each affected page with its user, their task, and what the change depends on. Mark proposed behavior so nobody reads it as current.

## Give every control a job

- Give a page one main action. Put the full workflow in its natural home, and use a summary with a link elsewhere.
- Follow links, active navigation, and the way back from nested views. Return people to the item and filters they left.
- Before removing a duplicate title, hint, or button, check that it does not explain a status, a source, or a decision.
- Look at the page at a narrow and a wide size, with long names and many rows. Try focus, disabled, empty, and error states.
- Check chart units, scales, and color meaning. Match table headings to their cells.
- In right-to-left languages, check direction, alignment, mixed numbers and Latin text, and accessible names.

## When the app generates content

- Show what the person gives, what the system makes, which sources it used, and who accepts it.
- Mark generated work as pending until a person accepts it. Offer edit, accept, and reject. Keep the source visible when the outcome depends on it.
- Give a manual way to start, and a clear result when the sources are missing or disagree.
- After acceptance, open the next person's view and confirm what they see.
- Treat the provider, storage, and delivery method as open until someone settles them.

## Comparisons with other products

Start from the current workflow and its problem. Separate what you saw in public from what you infer. Tie each idea to a visible benefit, or to a question to test.
