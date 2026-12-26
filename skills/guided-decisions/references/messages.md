# Messages, offers, and handing over

Read this when the output is a message to someone else, an offer or a counter-offer, or several documents.

## A message to the other side

**Asks, and gives nothing away.** Leave these out, unless the user says to include them:

- your budget, limit, approved amount, or the most you would pay
- other offers: their names, their prices, or that they are cheaper
- your deadline and how pressed you are. Ask "what is your earliest date?" and not "we must be live in 45 days"
- your preference: "you are our first choice", "we would love to go with you"
- your estimate of your own low case

And no promise: not "we accept", "we will sign if", "please proceed", or "consider this an order". Write "please send", "could you confirm", "what would the price be if". Say "we are reviewing offers", and nothing more.

Some facts they need to give a price, such as the quantity, the site, or the format. Give those, and only those.

```text
Subject: Questions on your offer for <item>

Hello <name>,

Thank you for your offer of <date>. Before we go further, could you confirm in writing:

1. <the point that decides it>
2. <the term that lowers the risk: a cap, an exit, a delivery date in the contract>
3. <what is included, and any fee that is not in the offer>

A reply by <date> would help. This is a request for information, not an order.

<name>
```

`decide.py check` reads the message too. For a message alone, run `scripts/check.py draft` with `--as message --to "<their option name>" --data <file>`. If the user asked to mention one thing, add `--allow "<word>"`.

## A message file holds only the message

Ready to send as it is: no notes to the user, no headings, no blanks to fill, no second version. If the user asked for a named file, put the finished message in that file and pass that exact file to the check. What the user needs to know goes into the reply. A missing name or address is a question to the user, not a blank in the file.

**A formal notice** names the contract, the clause, and the item, says what you give notice of and from which date, and asks for a receipt. Send it to the address, in the language, and by the way that the contract sets, even when the user writes in another language. It must arrive by the last safe moment, not leave by then, when the contract counts receipt.

**A correction** of an earlier promise goes to the person who was told, from the person who told them: what was said, what is true now, what you offer, and by when they hear more.

## Negotiating

1. **Know your fallback.** What will you really do if they say no? Its cost is the most this deal is worth to you. Compute it, tell the user, and never put it in the message.
2. **Say what matters most to you, in order.** Often it is the exit, the cap, or the date, not the price.
3. **Trade, do not beg.** Each request comes with something cheap for you: a longer term, earlier payment, a fixed quantity, one contact person. The user must agree to the trade before it is offered.
4. **Ask for a specific number with a reason.** One or two requests, not nine.
5. **A deadline in their offer is a term.** Ask for more time. If the date is real, compare with the fallback.
6. **An answer to an offer:** thank them, ask or propose, name the next step. Give the user the walk-away point next to the message, not inside it.

For an offer the user makes, such as a price to a customer: give the number, what is included, how long it is valid, and what is needed to accept. Do not send it, and do not date it before the user agrees.

## Several documents

1. List each item the user asked for and who will read it. Deliver the actual words, ready to use.
2. Read each one as its reader, with no access to this chat. It needs the project name, the decision, the facts that bind it, the deadline, the action, and how to tell it is done. Keep private reasoning outside it.
3. If the draft was meant to say something that turned out false or unapproved, write the true status into the draft, with what would clear it.
4. Send each open fact to the person who controls it.
5. If the fallback misses the original deadline or needs a new slot, say so, and name who must confirm it.
6. Check that numbers, dates, names, and status agree in all of them. State a condition once in each.
7. A page for the user has at most 550 words, tables included: the call, the sums, what changes it, the first step. No method, no tool names, no list of what you read. The chat reply beside it has at most 120 words.

For a deadline, give the safe path now, the last moment the alternatives stay open, and what counts as done: received by them, not sent by you.

## Plain words

Keep official names, units, and labels exact. Explain a deciding term once, by its effect here: "p95 of 480 ms: 95 of 100 requests finish within 480 ms, and the slowest 5 can take longer." "Net 30 from acceptance: the 30 days start when they accept the invoice, not when you send it." In a translated reply, explain in that language and keep the original label people will see on screen.
