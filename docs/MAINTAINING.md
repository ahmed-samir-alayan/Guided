# Maintaining Guided

## Package contract

- Repository: `ahmed-samir-alayan/Guided`.
- Each `skills/<id>/` contains its own `SKILL.md`, supporting files, license, and any required notices. Keep its directory name and frontmatter ID stable for existing installations.
- Each skill has a public page in `docs/` for its banner, setup instructions, and examples. Add new skill pages to the root README so people can find them.
- Credit **Eng. Ahmed Samir** consistently and keep any upstream notices with the package they cover.
- Keep core instructions portable and place optional host-specific settings in that skill’s adapter. Document any optional helpers or dependencies in that skill’s page.

Guided Build keeps the original portable ID `reason-before-build`. Guided Tour uses `guided-tour` for its package ID and documentation directory. Guided Decisions uses `guided-decisions`. Keep conditional detail in focused references and keep presentation artwork outside the installed packages. See the [visual style](STYLE.md) for the family palette.

## Add or adopt a skill

Use [Guided Upgrade](../family/README.md). It covers the license check, the baseline, the tests, and the comparison. Start from [GUIDED.md](../GUIDED.md). A new skill enters `skills/` with the verdict Guided and its seal. For founding skills, record existing evidence and track formal admission separately. Then add its public page, a row in the root README, and an entry in `.claude-plugin/marketplace.json`.

Keep `metadata.version` in each `SKILL.md` equal to the version in its changelog. Each skill has its own in `docs/`; Guided Upgrade uses the root [changelog](../CHANGELOG.md). Behavior cases live in `skills/<id>/evals/` and script tests in `tests/<id>/`. Release archives leave both out.

## Review changes

Validate the required format and naming rules using the [Agent Skills specification](https://agentskills.io/specification) and its `skills-ref` validator when available. The optional Codex `skill-creator` validator can check that host's metadata too. Also inspect activation boundaries, read-only behavior, relative links, and metadata assets manually. Do not hardcode the maintainer's private installation paths into public instructions.

Use the [Guided Build behavior checks](../examples/behavior-checks.md), [Guided Tour examples](guided-tour/examples/README.md), or [Guided Decisions examples](guided-decisions/examples/README.md) as appropriate. Record actual results when performed. Test installation, discovery, and behavior in a disposable project for each host before claiming compatibility with that host.

Run the family checker and the script tests for every change. `tests/guided-tour/run.py` uses Playwright's bundled Chromium. Install it with `python3 -m playwright install chromium`.

## Release discipline

Keep changes under **Unreleased** until publication. When publishing a release, tag the reviewed commit and attach an archive built from the same tag. Run this from the repository root, substituting the release tag for `<tag>`:

```sh
git archive --format=zip --output=guided-skills.zip <tag> skills/
```

Keep the release filename `guided-skills.zip` so the README download link continues working. The archive contains the installable folders under `skills/`, excluding maintainer evaluation fixtures. GitHub's source archive also contains the documentation and static artwork. The README animation uses `export-ignore`.

For Git operations, use repository-local identity and account-specific authentication. Verify the authenticated GitHub user before any write. Do not change global or system Git settings, switch the user's primary GitHub login, or place credentials in the repository, command arguments, screenshots, or chat.

## Guided Tour demo

GitHub Pages serves the demo from the root of `gh-pages`. When the demo changes, copy the matching HTML, CSS, and JavaScript from `docs/guided-tour/demo/` and the JavaScript and CSS modules it imports from `skills/guided-tour/assets/`. Keep the same paths. Keep `.nojekyll`, the root link, and the license. Run the demo test before updating that branch, then open the public demo from the README.

## Upstream guidance

The shared package structure was checked against the [Agent Skills specification](https://agentskills.io/specification) on 2026-11-03. The Codex-specific installer and `agents/openai.yaml` guidance was checked against [OpenAI's skill documentation](https://learn.chatgpt.com/docs/build-skills); Copilot CLI locations were checked against [GitHub's guide](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills); Cursor locations and format support were checked against [Cursor's guide](https://cursor.com/docs/skills).

Each skill can be installed independently. Hosts may also offer their own distribution options.
