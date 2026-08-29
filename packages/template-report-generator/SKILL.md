---
name: template-report-generator
description: Create an isolated report profile from a real template or approved example, or generate a traceable fixed-template report from scattered text, table, transcript, and structured data. Use for recurring reports that must preserve one report type's fields, calculations, writing rules, missing materials, conflicts, and source index.
---

# Fixed Template Report Generator Skill

## Purpose

Independently create isolated report profiles from real templates or high-quality examples, and independently generate traceable formal reports from scattered user-supplied materials. This Skill owns the complete report-profile and report-generation workflow; it does not require another Skill or Agent package.

## Operating modes

### Mode 1: Create report profile

Use when the user provides a report template, a strong sample, or both.

1. Read the supplied template or sample.
2. Identify title, sections, field placeholders, repeated expressions, calculations, and factual boundaries.
3. Create a **new isolated directory** for that report type.
4. Generate the six profile files required by this package.
5. Mark inferred fields and rules as `needs_confirmation`; never pretend that a sample establishes an official rule.
6. Run `scripts/validate_profile.py` before presenting the profile as usable.

If a Word file cannot be faithfully parsed or rendered, extract only what can be verified and say that output is Markdown until a host-provided Word renderer is used.

### Mode 2: Generate report

Use when the user supplies a selected report profile and scattered materials.

1. Confirm the profile and requested reporting period or subject.
2. Normalize materials into the package input contract. Preserve material IDs, dates, and original values.
3. Run `scripts/generate_report.py`.
4. Read the report, missing-materials list, conflict list, source index, and manifest.
5. Report `ready` only when the manifest is `ready`; otherwise state the missing evidence and use `conditional` or `blocked`.
6. Do not change profile rules while generating a single report. Template changes require a profile revision.

## Non-negotiable rules

- Keep one report type per profile directory. Do not mix daily, weekly, credit investigation, post-loan, or unrelated report rules.
- Every required fact in a report must have a source index entry or remain explicitly missing.
- When two materials yield different values for the same field, preserve the conflict. Never select a value silently.
- Only execute calculations declared in `calculation-rules.yaml`; label all unavailable inputs.
- Keep source documents distinct from AI interpretation. Generated wording is not evidence.
- The Skill may create or modify local profile and output files after the user identifies the destination. It must obtain confirmation before sending, publishing, deleting, or submitting anything externally.

## Expected deliverables

For profile creation:

- An isolated, validated profile directory.
- A short list of inferred rules requiring user confirmation.

For report generation:

- `report.md`
- `missing-materials.md`
- `conflicts.md`
- `source-index.md`
- `unused-materials.md`
- `generation-manifest.json`

## Tooling and graceful degradation

- Core scripts require only Python 3 standard library.
- Use Markdown as the canonical report output.
- If the runtime offers a document-rendering tool, it may render the validated Markdown afterward. Without that tool, do not claim `.docx` output.
- If no profile is selected, create a task card describing what template/example is needed; do not merge rules from unrelated profiles.

## Quality gate

Before final delivery, run:

```bash
python3 scripts/validate_profile.py <profile-dir>
python3 scripts/validate_report.py --profile <profile-dir> --output <output-dir>
```

Summarize the output state, missing field count, conflict count, calculation state, and document format for the user.
