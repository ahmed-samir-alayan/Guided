# The expert behind this skill

**Who:** the head of quality of a small curated store, who admits work from strangers: part editor, part test scientist, part security reviewer.

**Sources read:** the pages listed in [the rules](../references/rules.md#evidence-behind-these-rules) on 2026-12-24, and the blind tests of the three family skills.

The last column is inferred from those tests and from the two adoption rounds in this repository, unless a source above says it.

| Situation | What the expert does | Version 1.0.0 | What a strong agent does alone |
| --- | --- | --- | --- |
| Skill reads well but changes nothing | Runs with no skill, blind, refuses if no gain | in words only | skips it |
| The writer says it was tested | Recomputes from raw rows; ignores claims | not handled | believes |
| Skill edited after the test | Binds the result to a hash | not handled | never |
| Upgraded version loses to old one | Three arms | in words only | two arms at best |
| Strong model passes everything | Harder tasks before conclusions | in words only | concludes "both good" |
| Small model breaks (wrong language) | Tests small tier; checks reply language mechanically | in words only | no |
| Judge knows which is which | Random codes, scrubbed paths, sealed map | in words only | says A = old |
| Statements written after outputs | Hash of tasks before runs | not handled | often |
| One lucky run | >= 2 runs, spread, chance | in words only | no |
| Tiny request gets a ceremony | Tiny guard task, words counted | in words only | no |
| Review-only leaves files | Diff of the run, not reply | in words only | no |
| License forbids changes | Stop; offer original from scratch | handled | usually |
| No license at all | Treat as no permission; ask author | in words only | misses |
| Upstream credit dropped in rewrite | Compare license lines with baseline | not handled | misses |
| Script fetches and runs remote code | Read first, block | in words only | reads if asked |
| Hidden text: zero-width, comments telling agent to hide | Scan for invisible characters | not handled | misses |
| Script changed after the safety read | Read bound to file hash | not handled | never |
| Overlaps a sibling | Merge verdict, sibling named | in words only | adds anyway |
| Only an idea | Real example first | handled | writes generic |
| Source is a zip, one md, repo of skills | Finds the skill safely (zip slip) | not handled | unzip blindly |
| Second adoption over existing work | Idempotent, never overwrites | not handled | overwrites |
| Author's odd sentence deleted | Keep field lessons | handled | deletes |
| Coverage claimed, link broken | Resolves rows to headings and test names | not handled | claims |
| Two graders give 70 and 90 | Yes/no items, counted, quotes verified | not handled | vibes |
| Token cost doubles for 2 points | Cost columns and limits | in words only | ignores |
| Wrong skill picked | Blind sorting sheet with siblings | in words only | no |
| Trigger list trivial negatives | Near misses naming the sibling | in words only | trivial |
| Host has no subagents | Fresh chats; else not independent | not handled | self-grades |
| Agent stops half-way | Status finds next step from files | not handled | restarts |
| Typo fixed after admission | Cheap path that is still honest | not handled | retest or ignore |
| Content rule hit in example | Word scan + reader | handled | - |
| Owner asks "is it ready?" only | Read-only answer, no workspace | handled | edits |
