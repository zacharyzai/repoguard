# RepoGuard dashboard guidance

Follow the root AGENTS.md. For design work read [the local skill guide](../docs/frontend-skills.md).
Use the narrowest applicable Codex skill. On a new checkout check for its
SKILL.md before invoking it. The guide covers restoration if missing.

- Use `$ui-ux-pro-max` for dashboard structure, typography, contrast, focus
  and Vue guidance. Inspect existing Bootstrap utilities and styles first.
- Use `$emil-design-eng` for one control's hover, focus, press or transition.
  Prefer immediate feedback for frequent review actions. Respect reduced motion.
- Use `$improve-animations review` to inspect existing motion without edits.
  Request explicit scope before applying any findings.

For example, when a developer reviews a newly undefined name, keep the
Ruff rule, identifier and line distinguishable from unverified model prose
in the preview, saved review and export. Keep the line and evidence visible
while the model is busy or unavailable. Check narrow widths and keyboard focus.

Use local synthetic labels for design queries. Keep private code and real
review history outside design tools. Treat external suggestions as advisory.
Preserve Vue 3, Pinia, Bootstrap, the API and existing build and test scripts.
