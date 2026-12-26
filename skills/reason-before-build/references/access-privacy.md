# Access, privacy, and the record of who did what

Based on the OWASP [API Security Top 10](https://owasp.org/API-Security/editions/2023/en/0x11-t10/) and [Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html). Broken access to single objects is first on that list.

## Decide

1. Find the written policy. Quote it with its file and line. Without one, ask: rank, job title, or a request that sounds sure is not a policy.
2. Fill this table before the edit. Every cell is own, team, all, or no.

```text
Role        See list   Open one   Create   Change   Decide   Export   See salary
Staff       own        own        yes      own      no       own      no
Manager     team       team       yes      own      team     team     no
```

3. An empty cell is an open question. Refuse until someone answers it.

## Build

| Layer | Rule |
| --- | --- |
| Server | One function answers "may this person do this to this object". Every route calls it. Unknown means no |
| Query | Lists, counts, search, and exports filter by the same rule in the query. Totals over hidden rows tell a secret too |
| Answer | Pick the fields to send. Do not send the record and hide fields on the screen |
| Request | Pick the fields to accept. `role`, `ownerId`, `status`, and `price` never come from the body unless that is the job of the route |
| Identity | From the session, never from the request body |
| Screen | Hides what cannot be done, and explains when the reason helps |
| Old doors | Older API versions, admin pages, reports, file links, GraphQL, websockets, and jobs obey the new rule as well |

403 or 404: 404 when even the existence is private, 403 when the person knows it exists. Keep one habit per project.

## Prove

`work.py close` drafts a `probe.json` from the routes and people it finds. Complete it: one row per route with every role, a visitor, and a second person of the same role on another team. That last one finds most real leaks. Add `hide` for private fields. Then run it with `--repo` to list routes nobody checked. Refused roles run first.

Try also, by hand or in `inputs`:

- another person's ID in the path, in the query, and in the body;
- an extra field such as `"role": "manager"`;
- the export and the file link, signed out;
- an old session after the role changed.

## Personal data

- Collect only what the task needs. Ask why a birth date is there.
- Keep it out of addresses, logs, error reports, analytics, test data, and screenshots.
- Say how long it is kept and what deletes it. Copies count: exports, caches, backups, mail.
- Use invented people in fixtures.
- Laws differ by country. Name the question and send it to the person responsible. Do not give a legal ruling.

## Record of actions

Needed for access changes, decisions, money, deletes, and support staff looking into an account. Each line holds who, for whom if acting for another, what, which object, before and after, when, and from where. The app can add lines and cannot change them. Leave out secrets and full documents.
