# Fixed Template Report Generator

`Fixed Template Report Generator` is a self-contained, public Skill for turning a real report template plus scattered materials into a traceable formal report. It has two complete modes:

1. **Create a report profile**: read a Markdown, text, or simple `.docx` template/example, infer sections and `{{field}}` placeholders, and create a separate report profile.
2. **Generate a report**: read text, spreadsheet-normalized JSON, transcription-normalized JSON, or structured data, resolve fields deterministically, flag missing/conflicting information, calculate declared values, and generate a Markdown report plus audit artifacts.

It does not depend on another package, a private path, an API key, or a third-party Python library. YAML-named configuration files use JSON syntax, which is valid YAML and can be parsed with the Python standard library.

## Quick start

Run these commands from this directory:

```bash
python3 scripts/validate_profile.py profiles/weekly-project-report
python3 scripts/generate_report.py \
  --profile profiles/weekly-project-report \
  --input examples/input/weekly-materials.json \
  --output /tmp/weekly-report-output
python3 scripts/validate_report.py --profile profiles/weekly-project-report --output /tmp/weekly-report-output
python3 -m unittest discover -s tests -v
```

The example produces:

- `report.md`: formal report in the profile's fixed structure.
- `missing-materials.md`: required fields without a resolved value.
- `conflicts.md`: contradictory candidate values, never silently picked.
- `source-index.md`: field-to-material provenance.
- `unused-materials.md`: supplied facts that were not used by the profile.
- `generation-manifest.json`: deterministic run summary and validation state.

## Two modes

### A. Create a profile from a real template or good example

Prepare a source template with Markdown headings and `{{field_id}}` placeholders where possible. Text and simple Word `.docx` files are accepted. For a Word template, the built-in reader extracts text and headings only; it does not preserve Word layout, tables, headers, or fonts.

```bash
python3 scripts/create_profile.py \
  --source examples/input/project-weekly-template.md \
  --profile-dir /tmp/project-weekly-profile \
  --profile-id project-weekly \
  --profile-name "项目周报"
python3 scripts/validate_profile.py /tmp/project-weekly-profile
```

The created profile contains its own rules and template. Do not place rules for daily reports, weekly reports, credit investigation, and post-loan review in a shared profile.

### B. Generate a formal report from scattered material

Normalize inputs to the format described in [references/input-contract.md](references/input-contract.md). A material can be plain text, a spreadsheet row export, a transcription, or application data, as long as its extracted facts are explicitly provided.

```bash
python3 scripts/generate_report.py \
  --profile profiles/credit-investigation \
  --input path/to/materials.json \
  --output path/to/output
```

The generator does not invent missing facts. It inserts `[MISSING: field_id]`, marks the run `conditional`, and records each issue.

## Report profiles

Each profile is a standalone directory with exactly its own business vocabulary, calculations, and validation rules:

```text
profiles/<profile-id>/
├── report-profile.yaml
├── field-map.yaml
├── calculation-rules.yaml
├── writing-style.md
├── validation-rules.yaml
└── report-template.md
```

Included examples intentionally keep `weekly-project-report` and `credit-investigation` separate. They are examples only, not a substitute for an organization's approved template or review process.

## Output and Word fallback

The core engine always outputs Markdown deterministically. It does **not** claim to produce `.docx` without a Word-capable renderer. When no renderer is available, `generation-manifest.json` records:

```json
{"document_format": "markdown", "word_output": "not_available"}
```

Use a host runtime's document capability only as an optional rendering step after this engine has generated and validated the Markdown.

## Validation scope

`validate_profile.py` checks profile structure, required profile keys, declared field definitions, calculation-rule declarations, template placeholders, and validation-rule declarations.

`generate_report.py` deterministically checks required fields, conflicts, calculations, and provenance while producing its audit artifacts.

`validate_report.py` confirms that all promised output files exist and that the generated manifest agrees with the profile's required fields and source index.

## Security and boundaries

- Read only files explicitly supplied to a run.
- Write only to the requested output directory.
- Never send, publish, delete, or submit a report.
- Treat formal decisions, approvals, legal conclusions, and financial decisions as human responsibilities.
- Preserve unresolved information as missing or conflicting; do not fabricate it.

See [SKILL.md](SKILL.md) for the Agent-facing operating instructions and [INSTALL_PROMPT.md](INSTALL_PROMPT.md) for a portable install prompt.
