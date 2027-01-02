# Guided UI/UX tests

Run these checks against an extracted Guided UI/UX skill or its folder in a clone. They use synthetic data and disposable local browser fixtures.

## Run from a clone

Use Python 3.10 or newer. Create a virtual environment, install the test dependencies, and use Playwright's Chromium.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r docs/guided-ui-ux/tests/requirements.txt
python -m playwright install chromium
python docs/guided-ui-ux/tests/run_checks.py skills/guided-ui-ux
```

## Run from the Version 1 downloads

Extract the skill and test ZIPs side by side. Install the test dependencies from `guided-ui-ux-tests/requirements.txt` in a virtual environment, then run this command.

```sh
python guided-ui-ux-tests/run_checks.py guided-ui-ux
```

Set `GUIDED_CHROMIUM` to use a compatible Chromium already on your machine. The runner reports the regression suites, boundary tests, and Arabic RTL journey separately.
