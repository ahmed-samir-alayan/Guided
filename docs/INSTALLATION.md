# Install Guided

Guided skills follow the [Agent Skills format](https://agentskills.io/specification). Choose a host that supports this format and use its documented skills directory.

1. [Download the skills ZIP](https://github.com/ahmed-samir-alayan/Guided/releases/latest/download/guided-skills.zip) and extract it.
2. Copy a whole folder from `skills/` to your host's skills directory. Keep the folder name and leave `SKILL.md`, the license, and supporting files together.
3. Open a new session or reload the host's skill list, then name the skill in your request.

| Skill | Folder | Setup |
| --- | --- | --- |
| Guided Build | `reason-before-build` | [Installation guide](guided-build/INSTALLATION.md) |
| Guided Tour | `guided-tour` | [Installation guide](guided-tour/INSTALLATION.md) |
| Guided Decisions | `guided-decisions` | [Installation guide](guided-decisions/INSTALLATION.md) |

## Shell install

From the extracted folder, run the following in a POSIX shell. Set `AGENT_SKILLS_DIR` to your host's actual skills directory and edit `skill_id` to choose a different skill.

```sh
(
  set -eu
  skill_id=reason-before-build
  install_parent="${AGENT_SKILLS_DIR:?Set AGENT_SKILLS_DIR to a supported skills directory}"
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

## Update or remove

Keep your local edits before replacing the whole skill folder. If an older Guided Tour is installed under `guided-ui`, remove that copy after saving any edits. For a repeatable install, choose a [versioned release](https://github.com/ahmed-samir-alayan/Guided/releases).
