# Report Profile Contract

Every profile directory must contain these files and no profile may reference a sibling profile:

```text
report-profile.yaml
field-map.yaml
calculation-rules.yaml
writing-style.md
validation-rules.yaml
report-template.md
```

All `.yaml` configuration files use JSON syntax. Required structures:

- `report-profile.yaml`: `profile_id`, `profile_name`, `version`, `template_file`, `sections`, `required_fields`, `optional_fields`, and `output`.
- `field-map.yaml`: an array named `fields`; each field has `id`, `label`, `required`, and `source_keys`.
- `calculation-rules.yaml`: an array named `rules`; each rule has `id`, `output_field`, `required_inputs`, `expression`, `format`, `on_missing`, and `on_error`.
- `validation-rules.yaml`: an array named `rules` and a `ready_when` array.
- `writing-style.md`: a nonempty human-readable writing standard.
- `report-template.md`: Markdown with `{{field_id}}` placeholders.

Rule changes are profile revisions. A generated report must record the exact profile ID and version in its manifest.
