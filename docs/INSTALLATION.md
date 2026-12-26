# Install

Each skill has its own setup page, with the folders for Claude Code, Codex, Copilot CLI, and Cursor:

- [Guided Build](guided-build/INSTALLATION.md)
- [Guided Tour](guided-tour/INSTALLATION.md)
- [Guided Decisions](guided-decisions/INSTALLATION.md)
- [Guided Upgrade](../family/README.md), for people who write skills

In Claude Code, two lines install all three:

```text
/plugin marketplace add ahmed-samir-alayan/Guided
/plugin install guided@guided
```

Replacing an older copy? Move the old folder away first, `guided-ui` included. Two copies of one skill compete for the same requests.

## Manual copy

Extract the [skills ZIP](https://github.com/ahmed-samir-alayan/Guided/releases/latest/download/guided-skills.zip). Copy the entire skill folder so that its `SKILL.md`, license, and supporting files stay together.

| Host | Personal folder | Project folder |
| --- | --- | --- |
| [Codex](https://learn.chatgpt.com/docs/build-skills) | `~/.agents/skills/` | `.agents/skills/` |
| [Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills) | `~/.agents/skills/` or `~/.copilot/skills/` | `.agents/skills/` or `.github/skills/` |
| [Cursor](https://cursor.com/docs/skills) | `~/.cursor/skills/` | `.cursor/skills/` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/` | `.claude/skills/` |

For a shell install on macOS or Linux, run this from the directory containing `skills/`. Change `skill_id` to `guided-tour` or `guided-decisions` if needed. Set `AGENT_SKILLS_DIR` to use a different destination from the default.

```sh
(
  set -eu
  skill_id=reason-before-build
  install_parent="${AGENT_SKILLS_DIR:-$HOME/.agents/skills}"
  install_target="$install_parent/$skill_id"
  test -f "./skills/$skill_id/SKILL.md"
  if [ -e "$install_target" ] || [ -L "$install_target" ]; then
    printf '%s\n' 'The skill already exists. Compare the copies before updating.' >&2
    exit 1
  fi
  mkdir -p "$install_parent"
  mkdir "$install_target"
  cp -R "./skills/$skill_id/." "$install_target/"
)
```

Use your host's skill list to confirm discovery. On Windows you can use your file manager to copy the folder.
