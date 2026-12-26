# The calculator

Read this when you use one calculator directly with `scripts/compare.py`, for one kind of sum, sizes and mixes, a forecast, a rate, or the file behind a one-page brief. Start from the example of the kind you need, and change it.

## Contents

- [Pick the kind](#pick-the-kind)
- [Compare: the fields](#compare-the-fields)
- [Sizes, mixes, scenarios, approval](#sizes-mixes-scenarios-approval)
- [Decided now, or adjusted as you go](#decided-now-or-adjusted-as-you-go)
- [Common formulas](#common-formulas)
- [Read the result](#read-the-result)
- [The other kinds](#the-other-kinds)

## Pick the kind

| Question | Kind | Example |
| --- | --- | --- |
| Which option is best on one goal, under limits | `compare` | `--example compare` |
| How much to commit to, or a mix of two offers | `compare` | `--example mix` |
| A total, a saving, a cost per person, how many still fit a limit | `sum` | `--example sum` |
| What fits a limited time or budget | `rank` | `--example rank` |
| Go on, change, or stop | `stages` | `--example stages` |
| Act now or test first | `test` | `--example test` |
| Is this estimate believable | `forecast` | `--example forecast` |
| What do 0 failures in 60 tries prove | `rate` | `--example rate` |

The same files are in `assets/examples/`: `compare.json`, `mix.json`, `sum.json`, `rank.json`, `stages.json`, `test.json`, `forecast.json`, and `rate.json`.

One plain sum: `compare.py --sum "100 * 12 * 3 + 900" --max 4000`.

Every number you give the user comes from one of these, side sums included. Do not work one out in your head, and do not join two options by adding their totals: use a mix.

## Compare: the fields

- **goal**: one numeric measure and `lowest` or `highest`.
- **inputs**: every number used in a formula, with its `unit`. Give `base` here when all options share it. Leave `base` out when each option has its own value.
- **measures**: what you compare. A `formula` is shared by all options, which keeps them on one basis. Add `min`, `max`, or `must` for hard requirements. A limit can name an input, such as `"max": "budget"`.
- **options**: one value for each input and measure without a formula. Include "keep things as they are".
- **values**: a number, `true`/`false`, or an object with `base`, `low`, `high`, `source`, and `evidence` (`observed` or `inferred`). Write `null` for what nobody knows yet. Do not guess to fill it.
- **whole**: `true` for things you cannot split, such as people or boxes. **possible**: `[0, 1]` for a share, to avoid impossible flips.
- **side**: extra sums for each option, such as `"side": {"per_agent": {"unit": "USD/agent", "formula": "year_cost / agents"}}`.

Write a percentage as a plain share: `0.05`, with no unit. If one option charges in a different way, give that option its own `"formulas": {"cost": "..."}` and check that it covers the same things.

## Sizes, mixes, scenarios, approval

| You want to know | Write |
| --- | --- |
| Which size to commit to | On the option: `"blocks": {"try": [2, 3, 4]}`. Each size becomes an option |
| Whether two offers together are cheaper | `"split": "pallets"`, the shared quantity that can be divided. Write `false` when it cannot be divided |
| What happens in named situations | `"scenarios": {"Contract lost": {"pallets": 90}, "Expected": {}}`. For one option's own value: `"ready_in of Vendor B": 60` |
| The best on average | Add `"chance": 0.3` to every scenario. They add up to 1. Leave it out when nobody can judge the odds |
| Whose yes the pick needs | `"approval": {"on_file": {"by": "Dina", "option": "Vendor A", "limit": 4000, "covers": "100 seats"}, "needed": [{"up_to": 5000, "who": "Team lead"}, {"who": "Director"}]}`. `"on_file": null` when nobody said yes |

Leave `split` out and the script still tries a mix. When one wins, it tells you, and the choice is not settled until you say whether the quantity can be divided.

A mix adds the goal of both parts, and pays both set-up costs. Every other limit is checked for each part. So a supplier that is too small alone can still be part of the answer: give it a measure such as `"load": {"unit": "box", "formula": "boxes", "max": "room"}`.

## Decided now, or adjusted as you go

Ask of every quantity: must it be fixed before the unknown is known?

- **Decided now** (contracted capacity, a print run, seats on an annual plan): give it its own input, with one number or a `try` list in each option, and price the shortage. It then holds in every scenario.
- **Adjusted as you go** (packs bought when needed): use a formula and set `"adjusts": true` on the measure, or a list of the options that can.

If a `ceil` or `floor` changes across the ranges and nothing says which it is, the script reports "not settled". It cannot see the same mistake without a `ceil`, such as `volume * 1.2` for capacity.

## Common formulas

| Situation | Formula |
| --- | --- |
| Fixed plus per unit | `setup + rate * volume * months` |
| Packs bought as needed | `price * ceil(volume / per_pack)`, with `"adjusts": true` |
| Capacity fixed now, extra units dearer | `price * units + extra * max(volume - units * per_unit, 0)` |
| Part already covered | `rate * max(total - covered, 0)` |
| A minimum charge | `max(rate * volume, minimum)` |
| Contract length against real use | `rate * max(months_used, months_signed)` |
| Late start, work still arriving | `speed * (hours - setup_hours) - arrivals * hours` |
| Finish time | `setup_hours + backlog / (speed - arrivals)` |
| Two goals that trade off | `cost + value_of_a_day * days` |

For the last one, get the price of a day from the user, or mark it `inferred` with a range. The flip then tells them: "this holds unless a day is worth more than 310 USD to you."

When the start time is uncertain, compare both. With a deadline, compare the usable total by then, not the rate. Use one period for every option, and one currency. The script does no interest, discounting, or loans, so do not add them.

## Read the result

"For the answer" comes first. Take the facts that answer the question and leave out the rest. "Details" is for you.

- **Where it turns**: give the value, the side the expected case is on, and the distance. Inside its range, the choice rests on that number: check it first, or choose terms that make it matter less, such as a cap or a shorter contract.
- **Unknown that could win**: name who can confirm it and by when. The script gives the value it needs to reach.
- **Unknown that cannot win**: drop it.
- **Out, but cheaper**: say which limit rules it out and by how much. The limit is the user's to change.
- **Smallest worst case**: use it when nobody can judge the odds and a bad year would hurt. Say that it is a different aim from the lowest expected cost.
- **Which range matters most**: spend the next question on that input.
- **Two inputs together**: how the turning point moves when a second number is off.
- **Low/high combinations**: a stress test, not odds.
- **No option passes**: say so. Offer the nearest option, what it misses, and who can relax that limit.
- **Small margin**: when it is smaller than the uncertainty in the inputs, call it close, and let ease of undoing decide.

Write the result in ordinary sentences, rounded to what the inputs can carry: "about 7,100 USD" for an estimate, "7,116 USD" for a quote. Never paste the report.

## The other kinds

- **rank**: `decide.py start rank` fills `rank.json` from the table. Check `value`, `must`, `needs`, and the limits. `shared` holds what two items save when they are done together: `[{"items": ["Roof", "Windows"], "saves": {"days": 5}}]`. The last fact says what the search assumed. The value must be in one unit that the user gave. `keep_back` holds a share of the capacity for surprises. `needs` lists what must come first, `not_with` what cannot go together, and `delay_cost` what one unit of waiting costs.
- **stages**: `worth` is what the finished thing brings from today. `cost` and `exit` belong to the steps still ahead. `chance` is the chance that a step works. Leave it out when nobody can judge it: the result then gives the chance you would need.
- **test**: `good` and `bad` are the two possible truths. `right_when_good` and `right_when_bad` say how often the test gets each one right. Without them the test is treated as perfect, so the result is the most it can be worth.
- **forecast**: past cases with the first estimate and the actual result, or only the results.
- **rate**: whole counts, not percentages.

Code: `scripts/comparelib/`.
