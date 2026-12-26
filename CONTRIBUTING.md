# Contributing

Useful contributions make a Guided skill more effective in the situations where people use it.

For feedback, name the skill and include a sanitized prompt, the relevant project facts, the behavior you observed, and the outcome you expected. Distinguish a failure to select the skill from a failure after it was selected. Remove secrets, private records, and sensitive repository details.

Before changing instructions, identify a reproducible behavior problem. Prefer the smallest correction that addresses it. A domain example should remain an example rather than becoming a requirement for every application.

For a proposed change:

1. Update the affected instructions and any linked examples or documentation.
2. Run the family checker and the script tests, then review author credit and the requested-work boundaries by hand:

   ```sh
   python3 family/guided-upgrade/scripts/guided_check.py skills family --run-help
   for name in family guided-decisions reason-before-build; do python3 -m unittest discover -s "tests/$name"; done
   python3 tests/guided-tour/run.py   # needs Playwright and Chrome
   ```
3. Add or refine a relevant example or behavior check. Use the affected skill's examples or the [Guided Build behavior checks](examples/behavior-checks.md). Exercise the case in an isolated project when practical and report the actual outcome.
4. Add a concise entry under **Unreleased** in [CHANGELOG.md](CHANGELOG.md).

To propose a new skill, start with the [Guided Family Standard](family/guided-upgrade/references/standard.md).

See the [maintenance notes](docs/MAINTAINING.md) for the skill layout and release process. Report structural checks and observed agent behavior separately.

Review the license for the files you change. Everything in the repository is under the [MIT License](LICENSE). Keep the copyright line with copies, and keep any upstream notice with the package it covers.
