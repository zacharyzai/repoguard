# Dashboard skills for Codex

When a developer accidentally renames a variable in a return statement, Ruff
can flag the unbound name even if Qwen overlooks it. A future dashboard review
should check whether the developer can find the file, line and rule, then
identify which remaining claims came from Qwen. These skills guide that review.
They have no role in reading the developer's files or judging the defect.

## Start a session

Restart Codex after setup and open RepoGuard at the Git root. Check the skills
picker with `/skills` or type `$` and the exact skill name. Use one request
at a time. Examples for a read-only planning session follow.

- `$ui-ux-pro-max Review the Vue 3 dashboard hierarchy for reading a long Python diff and comparing Ruff evidence with unverified AI findings. Report observations only.`
- `$emil-design-eng Inspect the Run review button and its focus, pending and error feedback. Explain which states need motion. No edits.`
- `$improve-animations review Inspect ReviewPanel.vue and its existing transitions for interrupted interactions and reduced motion. No edits.`

The repository instructions in [frontend/AGENTS.md](../frontend/AGENTS.md)
apply to frontend tasks. The Vue source lives in frontend/src. The production
build goes to app/web/dist. The skills stay outside the app, model prompts,
MCP tools, retrieval documents and packaged dashboard.

## Restore on a new checkout

This installation is project-local. The three ignored directories under
`.agents/skills/` contain third-party resources. They are absent from fresh
clones. The upstream [UI/UX Pro Max instructions](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill#installation)
describe installing ui-ux-pro-max-cli and using `uipro init --ai codex`.
The [Codex platform template](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/blob/c5bf3c9af7498dd38ffc0cf74b3c244208d42ea6/cli/assets/templates/platforms/codex.json)
specifies the project path above. [Emil's instructions](https://github.com/emilkowalski/skills#install)
use `npx skills@latest add emilkowalski/skills`. If using that installer,
select just emil-design-eng and improve-animations for Codex at project scope.

For the same pinned copies use Codex's built-in skill-installer from the
project root with the project virtual environment. Inspect the sources before
updating either revision. The installer refuses to overwrite existing paths.

```sh
installer="${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-installer/scripts/install-skill-from-github.py"
.venv/bin/python -B "$installer" --method download --dest .agents/skills \
  --repo nextlevelbuilder/ui-ux-pro-max-skill \
  --ref c5bf3c9af7498dd38ffc0cf74b3c244208d42ea6 \
  --path .claude/skills/ui-ux-pro-max
.venv/bin/python -B "$installer" --method download --dest .agents/skills \
  --repo emilkowalski/skills \
  --ref 3ee2f065beba5b627beba0217d79d17b9c2a8423 \
  --path skills/emil-design-eng skills/improve-animations
```

The first source directory is a complete Agent Skill with its own data,
references and Python search files. Codex discovers each installed directory
through the name and description in SKILL.md. The text guidance and catalogs
are available offline after installation.

## Look up one design question

Read the chosen SKILL.md first. For manual lookup in the UI/UX Pro Max data
directory, start with Developer Tool / IDE in products.csv, Data-Dense Dashboard
in styles.csv, Developer Mono in typography.csv, and Focus States and Keyboard
Navigation in ux-guidelines.csv. Check data/stacks/vue.csv before applying a
framework suggestion. RepoGuard uses Vue, Pinia and Bootstrap. Keep assets local.

The upstream Python search utility ranks local records. Use domain and stack
queries separately. These examples show the upstream syntax from the skill
directory in a trusted, isolated environment after script review and approval.
The data tables can also be read directly without script execution.

```sh
python3 -B scripts/search.py "developer tool code review" --domain product
python3 -B scripts/search.py "keyboard navigation focus" --domain ux
python3 -B scripts/search.py "state transitions" --stack vue
python3 -B scripts/search.py "developer tool dashboard" --design-system -p "RepoGuard"
```

The last command suggests a coordinated set of choices for the whole app.
Default output goes to the terminal. Use --persist only after a developer
requests a saved design system. It creates a project master reference and
--page can supply a page override. Avoid publishing private examples or
sending code to external design services.

For motion, Emil's main skill covers deciding whether a change helps, choosing
a duration and easing, and handling reduced motion. The second skill offers
review, audit, find, remove, interrupt and performance modes. Start with
review. Audit may write plans, while remove and interrupt can edit code.
