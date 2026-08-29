# Materials Input Contract

The engine accepts one JSON file. It is intentionally a normalized boundary: document extraction, spreadsheet reading, and transcription can be performed by any runtime, but the final facts must be explicit and traceable.

```json
{
  "run_id": "weekly-2026w35",
  "report_values": {"owner": "manual value"},
  "materials": [
    {
      "material_id": "M001",
      "name": "project meeting notes",
      "type": "text",
      "date": "2026-08-28",
      "content": "optional original excerpt",
      "facts": {"project_name": "Example Project"}
    }
  ]
}
```

`report_values` is an explicit user-provided override. It appears in the source index as `USER_INPUT`, never as a document fact. Each material needs a unique `material_id`, name, type, date, and `facts` object.

For spreadsheet, voice transcription, or data-system inputs, preserve the original row, timestamp, cell address, or record identifier in `content` or in a field-specific source note before normalizing facts. The standard-library engine does not read proprietary spreadsheet or audio formats directly.
