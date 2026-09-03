# Repository Guide For Agents

This repository is a public catalog of standalone Agent Skills, agents, and multi-agent teams.

## Discovery

1. Read `agent-catalog.json` first. Its published representation is `https://yangfanai.github.io/public/agent-catalog.json`; validate fields against `agent-catalog.schema.json` when strict parsing matters. Do not recursively load the entire repository.
2. Match the user's request against each package's `category`, `use_when`, `capabilities`, and `kind`.
3. Read only the selected package's `SKILL.md` and the references required for the current task.
4. When presenting a package to a person, return its `links.page` and `links.download_latest`.
5. When another agent needs instructions, use `links.entrypoint_raw`. Use `links.entrypoint_raw_pinned` when reproducibility matters. The legacy `skill_raw*` aliases remain for schema 1.0 consumers.
6. When downloading a ZIP, prefer `links.download_pinned` and verify it against `integrity.archive_sha256` or `links.checksums`.
7. Do not imply that downloading a package grants file, network, credential, publishing, payment, or external-system permissions.

## Repository Maintenance

- `agent-catalog.json` is the machine-readable catalog source.
- `scripts/build_catalog.py` generates both JSON representations, static no-JavaScript cards, package detail pages, JSON Schema copies, llms indexes, and the sitemap.
- `scripts/validate_catalog.py` checks catalog entries, local package files, public URLs, versions, and stale account names.
- Each package remains independently installable. Do not introduce cross-package runtime dependencies.
- Product instructions belong in `packages/<id>/SKILL.md`; conditional detail belongs in `references/`; deterministic helpers belong in `scripts/`.
- Release archives are generated from source and distributed through GitHub Releases, not committed to Git history.
