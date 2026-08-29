# Install Prompt

Install this directory as a standalone Skill named **Fixed Template Report Generator**. Read `SKILL.md`, `package.yaml`, `references/`, and the included `profiles/` before use.

The Skill must work without any other package. It has two modes: create an isolated report profile from a supplied template/example, or generate a formal report from a selected isolated profile and user-supplied material.

Use the Python standard-library scripts in `scripts/` for deterministic profile and output validation. Configuration files ending in `.yaml` contain JSON syntax and must be treated as JSON-compatible YAML. Do not look for, require, or reference user-private directories or other packages.

For every run:

1. Keep report rules isolated by profile directory.
2. Preserve source material IDs and record a source index.
3. Flag missing and conflicting facts instead of guessing.
4. Execute only declared calculations.
5. Output Markdown unless the host runtime independently provides a document renderer.
6. Never send, publish, delete, or submit material without explicit confirmation.

Run `python3 -m unittest discover -s tests -v` after installation when shell execution is available.
