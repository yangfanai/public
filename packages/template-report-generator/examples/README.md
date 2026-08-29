# Runnable Examples

All commands below run from the package root and use only Python standard library.

## Generate a weekly project report

```bash
python3 scripts/validate_profile.py profiles/weekly-project-report
python3 scripts/generate_report.py \
  --profile profiles/weekly-project-report \
  --input examples/input/weekly-materials.json \
  --output /tmp/template-report-example
python3 scripts/validate_report.py \
  --profile profiles/weekly-project-report \
  --output /tmp/template-report-example
```

Expected result: manifest state is `ready`, `report.md` contains the weekly report, and `unused-materials.md` records the facts not mapped by the weekly Profile.

## Create a new isolated profile

```bash
python3 scripts/create_profile.py \
  --source examples/input/project-weekly-template.md \
  --profile-dir /tmp/project-weekly-profile \
  --profile-id project-weekly \
  --profile-name "项目周报"
python3 scripts/validate_profile.py /tmp/project-weekly-profile
```

Expected result: a valid profile marked `needs_confirmation`. It is isolated from `weekly-project-report` and `credit-investigation`; review and refine its fields, style, and calculation rules before production use.
