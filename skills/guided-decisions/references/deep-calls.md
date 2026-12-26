# Deep calls

Read this before a call that is slow, costly, or public to undo.

## Order of work

1. **Find the part that cannot be undone.** Often it is one signature, deletion, or announcement. Look for a version without it: a pilot, a shorter term, a copy kept, a delay that costs little.
2. **Compare.** Use the reading sheet in SKILL.md, against the same requirements and the same period. Read the playbook of the mode too.
3. **Look for the one fact that would prove you wrong,** and check it before you look for more support: the exception under this user's version, volume, or contract. Give the best alternative its strongest honest case.
4. **Run a short pre-mortem.** Say: "It is a year later and this failed. What happened?" List at most three causes that are specific to this case. Drop any that would also sink the alternative. For each, change the plan or set a tripwire.
5. **Write the call.** Stop at what the user needs to act now.

Pre-mortem studies are few, small, and done with people. None measured how projects ended. Use it to find tripwires, not as proof that the plan is safe.

## Tripwires

A risk list that nobody watches changes nothing. Write each one so it can fire:

`signal | threshold | who watches | what we do | check by date`

"Monitor costs" is not a tripwire. Take the threshold from the flip point, and say how far away it is today. Use a watcher the user named, or ask who. A trigger is useful only while something can still be done: once a cost is sunk or a contract is signed, it needs an exit, a cap, or a renewal date to act on.

Put a tripwire in the answer only when it changes what the user does now. Keep the rest for the saved record, where `check.py due` can list them, and offer that in one line.

## Worked example

The input is the one printed by `scripts/compare.py --example`. Mariam's yes on file is for the current tool. The user said: "Use guided decisions. We must replace or keep our support inbox. 14 agents, about 2,600 tickets a month. It has to be live in 45 days and support Arabic right to left. Vendor B wants a 12-month contract."

> **Choose Vendor B, but do not sign the 12-month contract without a price cap or an exit, and not before the finance director agrees.** Mariam's yes covers only the current tool. At your volume it costs 7,116 USD for the year (1,500 set-up plus 0.18 for each of 31,200 tickets), against 8,232 USD to keep your tool. That is 1,116 USD less, and it meets both requirements.
>
> | Option | 12 months | Live in | Arabic right to left |
> | --- | --- | --- | --- |
> | **Vendor B** | 7,116 USD | 30 days (inferred, sales call) | yes (observed, trial) |
> | Keep current tool | 8,232 USD | now | yes |
> | Build our own | 5,424 USD | 75 days (inferred): too late | yes |
>
> **What would change it, before you sign:** ticket volume. You are at 2,600 a month, 517 below the point where your current tool becomes cheaper (3,117). Your own high estimate is 4,000, where Vendor B costs 1,908 USD more. After you sign, volume cannot change the choice, so the cap or the exit has to be in the contract.
>
> **What the 45 days cost you:** building it yourselves would be 1,692 USD cheaper. If that date can move, look again.
>
> **Confidence: medium.** The price is in a written quote. The volume is a 3-month average, and the 30 days is only a sales promise.
>
> **Next:** ask Vendor B in writing which of these they can offer: a cap at 3,116 tickets a month or a 90-day exit, plus the go-live date in the contract. If they refuse the cap and the exit, keep the current tool this year.
