# Evidence

Read this when the call rests on a disputed claim, a metric, a test result, a forecast, or a statement that work is done, and when the user asks you to challenge a plan.

Start the answer with one of four words: **supported**, **partly**, **not supported**, or **cannot tell yet**. Then the one fact that decides it, and what can be said today instead.

## Match the evidence to the claim

1. Write the exact claim in one sentence.
2. Go to what controls it: the signed document for terms, the raw data for a metric, the running version for behavior. Practitioner reports are good evidence of what people saw, and weak evidence of why.
3. Check that version, date, conditions, and authority match this case. "Approval expected" is not approval. "Sent" is not received.
4. For a rate, say what counts as a success and who is in the total. Look for who was left out: failures, timeouts, cold starts, people who quit. Say whether they could change the answer.
5. When two sources conflict, explain how both could be true, then use the one that matches the decision.
6. Two things moving together do not show that one causes the other, unless the test was built to show it.

7. Look once for the fact that would prove the claim wrong. If you did not look, or could not, say so.

Name missing data. Never fill it with a plausible value. When the user asks for fresh research, open current sources and say whether the answer changed.

## Forecasts: start from what usually happened

Before you accept an estimate, ask what happened in the last few similar cases, here first and elsewhere second. Start from that result, then adjust for a difference you can name. Give the number of cases: three are a hint, not a rate. If there are none, say the forecast has no track record, give a range, and find the flip point. The kind `forecast` in `scripts/compare.py` does this from a list of past cases.

An estimate that comes as one number is a range that nobody said out loud. Ask for a low and a high: "In 10 cases like this, which number would you beat 9 times?"

## Counts and rates

Run the kind `rate` before you accept or repeat a percentage from a test.

| Seen | What it proves, at 95% |
| --- | --- |
| 0 failures in 60 tries | Under about 5%. Not "it never fails" |
| 0 failures in 299 tries | Under 1% |
| 12 of 400 against 8 of 400 | Nothing yet about which is better |

A rate from a week of holidays, one shop, or picked users belongs to that group only.

## Challenge a plan

1. Say what the plan gets right, in one line. Then the claim it cannot live without.
2. Check that claim at its source.
3. Compare its dates and costs with similar past cases.
4. Pre-mortem: "It is a year later and this failed. What happened?" At most three causes that belong to this plan.
5. For each weak point: a change to the plan, or a tripwire. No weak point without one of these.
6. End with a call: go with these changes, test this first, or stop.

A plan with no serious fault gets "this is sound", and the one thing to watch.

## Words for how likely

Use a word together with its range, the first time: "likely (about 60 to 80 in 100)". Readers give the same word very different numbers.

| Word | About |
| --- | --- |
| almost certain | over 95 in 100 |
| very likely | 80 to 95 |
| likely | 60 to 80 |
| about even | 40 to 60 |
| unlikely | 20 to 40 |
| very unlikely | 5 to 20 |
| almost no chance | under 5 |

How likely something is, and how sure you are, are two things. "Unlikely, and I am not sure, because I found only two cases" is a good sentence. Use a number only when a count or a source gives one.

## When the evidence is too thin

Say so in the first sentence. Then give the cheapest check that could change the call, how long it takes, and what to do meanwhile. Thin evidence does not block a choice that is easy to undo.

## A result that should support a rollout

- State what each check covered and which important path it did not cover.
- Test the edge that binds: the largest input, the oldest version, the slowest path, and the recovery when failure would hurt.
- Suggest the shortest safe test that could change the call. State the group, the period, the measure, when the clock starts and stops, and the threshold for yes or no.

## Where these rules come from

- Nutt, 1999, [Surprising but true: half the decisions in organizations fail](https://cebma.org/assets/Uploads/Nutt-1999-gecomprimeerd.pdf): in 356 decisions, fewer than 20% looked at more than one option. Success was 56% overall and 70% with several. One author judged the cases, so it shows a link and not a cause.
- Wintle and others, 2019, [Verbal probabilities](https://pmc.ncbi.nlm.nih.gov/articles/PMC6469752): the range beside the word worked better than the word alone.
- UK Treasury, [Green Book guidance on optimism bias](https://www.gov.uk/government/publications/green-book-supplementary-guidance-optimism-bias): correct estimates with data from similar past projects.
- Hanley and Lippman-Hand, 1983, JAMA 249(13): with no event in n tries, the rate can still be about 3 in n.
- Pre-mortem: three small studies, [summarised here](https://corporate.jcx.au/premortem).
