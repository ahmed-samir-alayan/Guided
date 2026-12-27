# Example requests

## Choose an implementation approach

```text
Use Guided Decisions to compare background jobs with synchronous processing
for our exports. The request needs to return within two seconds and users
need a way to recover a failed export. Use the measurements I included.
Recommend an approach and identify the smallest test needed before rollout.
```

## Find a workable schedule

```text
Use Guided Decisions to choose a rehearsal slot from the studio schedule.
We need 45 minutes and step-free access. One slot is provisional.
Tell me what we can book now and what would need confirmation.
```

## Compare two offers

```text
Use Guided Decisions to compare these two shipping quotes. We need delivery
by Friday and a total cost under $500. Include fees and recommend the option
that satisfies both requirements.
```

## Reassess an approval

```text
Use Guided Decisions to revisit the approved 100-seat pilot. The vendor now
charges a mandatory fee. Explain whether the original approval still applies,
and identify a workable option that meets the minimum seat count.
```

## Find the number that decides it

```text
Use Guided Decisions to compare a yearly contract at 1,800 USD with paying
65 USD for each visit. We had 20 visits last year and could reach 35.
Tell me which to take and from how many visits the answer changes.
```

At 20 visits, paying for each visit costs 1,300 USD. The yearly contract becomes cheaper from 28 visits, which is inside the expected range, so the answer should say so.

## Decide from a folder of files

```text
/guided-decisions continue

The contract, the price notes, and the emails are in this folder. We have paid
part of it, and the committee meets on the 26th. Do we finish, stop, or switch?
Write one page I can hand to them, and the message to the supplier.
```

The answer gives the last safe moment for the notice as a day and an hour, also when it falls before the meeting.

## Decide what fits

```text
/guided-decisions rank

We have 40 developer days this quarter. The list has the days and the hours saved
for each item. The tax form is required by law. The scanner needs the code cleanup
first. What do we do, in which order, and what do we say no to?
```

## Finish it or stop

```text
/guided-decisions continue

We spent 60,000 USD on a booking system. The team says 28,000 more. When it is
done it saves about 45,000 over two years. A ready product costs 18,000 and saves
about 38,000. Do we finish, switch, or stop?
```

From today, the ready product brings 20,000 USD and finishing brings 17,000, even if everything works. The 60,000 is gone in both cases.

## Try it first, or not

```text
/guided-decisions test

A two week trial of the new checkout costs 1,500 USD and delays the launch.
If it works we gain 50,000 a year. If it does not, we lose 40,000 before we
switch back. We think it works more often than not. Is the trial worth it?
```

## Find a cheaper mix of two offers

```text
Use Guided Decisions. Supplier One sells bundles of 500 labels for 1,500 USD,
bought once at signing. Supplier Two charges 4.10 for each label. We need about
1,700, maybe 1,200, maybe 2,600. Nadia approved Supplier Two up to 6,500.
Tell me what to do and write the message to the supplier.
```

Three bundles and 200 single labels cost 5,320 USD, against 6,000 for four bundles and 6,970 for Supplier Two alone. Nadia’s yes does not cover the mix, so it needs a new one.

## Prepare one page for the director

```text
/guided-decisions brief

Make one page in Arabic that I can print for the director about the choice we
just made. Show where the answer changes and which approval is still open.
```

## Ask in Arabic, in the chat only

```text
استخدم guided decisions وخليك في الشات بس، متعملش ملفات.
عندنا عرضين لطباعة الكتالوج: الأول أرخص بس التسليم لسه مش مؤكد،
والتاني أغلى ومؤكد قبل المعرض. نمشي مع مين، وإيه اللي يغير الرأي؟
```

## Save a decision and check it later

```text
Use Guided Decisions to save this decision in the project, with a review
date in two months and a tripwire on monthly volume.
```

```text
Use Guided Decisions to list the saved decisions that need another look this week.
```

## Check a performance claim

```text
Use Guided Decisions to assess whether our two latency reports support the
claimed improvement. Check that they cover the same users and conditions.
Tell me the smallest follow-up test that could settle it.
```
