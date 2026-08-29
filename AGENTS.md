# Repository Guide For Agents

This repository is a public catalog of standalone Agent Skills, agents, and multi-agent teams.

## Discovery

1. Read `agent-catalog.json` first. Do not recursively load the entire repository.
2. Match the user's request against each package's `use_when`, `capabilities`, and `kind`.
3. Read only the selected package's `SKILL.md` and the references required for the current task.
4. When presenting a package to a person, return its `links.page` and `links.download_latest`.
5. When another agent needs instructions, use `links.skill_raw`. Use `links.skill_raw_pinned` when reproducibility matters.
6. Do not imply that downloading a package grants file, network, credential, publishing, payment, or external-system permissions.

## Repository Maintenance

- `agent-catalog.json` is the machine-readable catalog source.
- `scripts/build_catalog.py` copies the catalog into the Pages artifact.
- `scripts/validate_catalog.py` checks catalog entries, local package files, public URLs, versions, and stale account names.
- Each package remains independently installable. Do not introduce cross-package runtime dependencies.
- Product instructions belong in `packages/<id>/SKILL.md`; conditional detail belongs in `references/`; deterministic helpers belong in `scripts/`.
- Release archives are generated from source and distributed through GitHub Releases, not committed to Git history.
