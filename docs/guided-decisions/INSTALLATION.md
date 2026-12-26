# Install Guided Decisions

The installable package is [`skills/guided-decisions`](../../skills/guided-decisions). Its `SKILL.md` and references use the [Agent Skills format](https://agentskills.io/specification). Use your host’s documented skill directory and invocation method. The optional `agents/openai.yaml` file provides Codex display metadata.

## Claude Code

Copy the folder to one of these places, then name the skill in a request or type `/guided-decisions`:

| Scope | Destination |
| --- | --- |
| All your projects | `~/.claude/skills/guided-decisions/` |
| One project | `<project root>/.claude/skills/guided-decisions/` |

The copy command below works for both. Set the parent folder first, for example `export AGENT_SKILLS_DIR="$HOME/.claude/skills"`. If the skill does not appear, run `/reload-skills`.

The description tells Claude to start only when you name the skill. To let only the slash command start it, add `disable-model-invocation: true` to the frontmatter of your own copy. See the [Claude Code skills guide](https://code.claude.com/docs/en/skills).

## Codex installer

Ask Codex to install the folder from GitHub:

```text
$skill-installer install the skill from https://github.com/ahmed-samir-alayan/Guided/tree/main/skills/guided-decisions
```

See [Build skills](https://learn.chatgpt.com/docs/build-skills) for installation paths and discovery.

## Manual copy

Extract the [skills ZIP](https://github.com/ahmed-samir-alayan/Guided/releases/latest/download/guided-skills.zip) or clone the repository. From the directory containing `skills/`, run:

```sh
(
  set -eu
  install_parent="${AGENT_SKILLS_DIR:-$HOME/.agents/skills}"
  install_target="$install_parent/guided-decisions"
  if [ -e "$install_target" ] || [ -L "$install_target" ]; then
    printf '%s\n' 'Guided Decisions already exists at the destination. Compare the copies before updating.' >&2
    exit 1
  fi
  mkdir -p "$install_parent"
  mkdir "$install_target"
  cp -R ./skills/guided-decisions/. "$install_target/"
)
```

For a project-only Codex install, set `AGENT_SKILLS_DIR` to that project’s `.agents/skills` directory before running the command. You can also copy the entire folder using your file manager. The installed folder should contain `SKILL.md`, `references/`, `scripts/`, `agents/`, `assets/`, `LICENSE`, and `NOTICE`. Keep `assets/`: the calculator’s examples and the page style are in it. The `evals/` folder holds test cases for maintainers, so you can leave it out. Keep the license file with copies.

## Use or update

Open your project in the agent and name **Guided Decisions** in the request. This skill is explicitly invoked. In Codex, use `$guided-decisions`. If the skill does not appear, check that `SKILL.md` sits directly inside the installed `guided-decisions` folder, then follow your host’s discovery guidance.

For an update, compare the incoming folder with your installed copy and preserve any local edits you want to keep. Replace the whole folder rather than copying over it: version 3.0.0 renames and removes reference files, and the old ones would stay behind. Your project records in `.reasoned-call/` are separate and keep working, and comparison files from earlier versions still run. For a repeatable install, use a reviewed release or commit.

## Check the install

Run this from the installed folder. It needs Python 3.9 or later, and writes nothing:

```sh
python3 scripts/compare.py --example | python3 scripts/compare.py -
```

The second line of the output starts with `Pick: Vendor B`. The exit code is 1, which means "not settled", because the example has one open question. Without Python the skill still works, and the agent does the sums by hand.
