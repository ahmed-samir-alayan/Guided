# Start a new app

The goal is one path that a real person can use from start to finish, as early as possible. Everything else hangs on it.

## 1. Settle what it is

Write these five lines in the reply or the plan. Fill the gaps with a sensible assumption and mark it.

```text
For:        one kind of person, in one situation
They do:    the one task that makes the app worth opening
They get:   the result they can see or use
Not now:    what a reader would expect and will not get yet
Must hold:  privacy, language and direction, device, offline, deadline, tools already in use
```

Ask at most three questions, in one message, and only those whose answer changes the first slice. The usual ones: who may see whose data, must it work offline or on a phone, what must it connect to. "Just build it" means: take the defaults, say them, build.

## 2. Pick the stack by the limits

What the user or the company already uses wins. Then the first row that fits:

| Need | Default | Avoid |
| --- | --- | --- |
| One person, one device, no sharing | One page without a server. Data in the browser, with export. Opened by a double click, a page cannot load modules or `fetch` files, so use a plain script tag | Accounts, a database server |
| A small team, forms and lists, private data | One server-rendered web app with a relational database and the framework's own sign-in: Django, Rails, Laravel, or Next.js, by what the team knows | A separate front end and API, microservices |
| Rich screen, several clients | A web client and one API in one repository, one language if possible, one schema for both | Two copies of the types |
| Phone features: camera, push, offline use | Flutter or React Native for both systems. Native when one system or deep device use | A web page in a shell |
| A job that runs by itself | A script with a clear command, a config file, and a log. The system's scheduler | A web app around it |
| Mostly reading, many visitors | Static pages | A server for each visit |

| Part | Default | Change it when |
| --- | --- | --- |
| Database | PostgreSQL for a shared app. SQLite for one server or one device: many readers, one writer at a time ([when to use](https://www.sqlite.org/whentouse.html)) | A measured need |
| Shape | One deployable app, split inside by feature | Two teams block each other |
| Work in the background | A table and one worker | The table becomes slow |
| Sign-in | The framework's, or the company's single sign-on. Never self-made password code | |
| Libraries | The platform first. Each one needs a reason, a recent release, and a license that fits | |

Use a version that is still supported on the day you start. Look it up, for example for [Node](https://nodejs.org/en/about/previous-releases). Do not trust memory for versions. Installing packages needs the user's yes when they did not ask for a build.

## 3. Lay it out by feature

```text
README.md         what it is, how to run it, how to test it
.env.example      every setting, without real values
src/<feature>/    screen, rules, data access, and tests of one feature together
src/shared/       only what two features already use
db/migrations/    from the first table on
db/seed           invented people and records that show every state
```

Rules of the business live in plain functions without the web or the database, so they can be tested alone. Follow the framework's own layout when it has one.

## 4. Build in slices

| Slice | Contains | Finish signal |
| --- | --- | --- |
| 0. Riskiest unknown | The part most likely to fail: a device feature, a strange file, another service. Throwaway code | It worked once, or the plan changed |
| 1. Walking path | The main task end to end: one screen, one rule, one saved record, shown after a reload. It runs with one command | A stranger can follow the README and do the task |
| 2. Real rules | Validation, all statuses, who may do what, seed data | `probe.py` passes for each role |
| 3. Every state | Empty, error, loading, long text, phone, languages, keyboard | `walk.py` passes at 360 and 1280 |
| 4. Second path | The next most valuable task, only if asked | As slice 1 |
| 5. Hand over | Tests for the rules, settings checked at start, backup, how to release and go back | See the last section |

Stop after each slice and leave the app working. For a big idea, deliver slices 0 to 2 well and list the rest. A thin complete app beats five half screens.

## 5. Get these right on day one

They are cheap now and painful later:

- the language and direction of the page, and text kept out of the code when a second language is likely;
- time saved as a moment in UTC, and calendar days as plain dates;
- money as whole smallest units or exact decimals;
- the owner on every record, and one function that answers "may this person";
- a unique rule in the database for what must be unique;
- a history for decisions;
- secrets outside the repository, with `.gitignore` in place before the first commit.

Leave out until asked: an admin panel, themes, roles beyond the named ones, analytics, containers, a design system, a marketing page.

## 6. Hand over

Open the folder at the start with `work.py open <folder> --mode build --request "<their words>"`, also when it is empty, and close it with `work.py close`. Then run the app once from an empty folder by following your own README. Then tell the user: how to open it, what a person can do, what is sample data, what is not there yet, and the one next step you suggest.
