# Limitations and Safe Degradation

- The package uses only Python standard library. It does not parse `.xlsx`, audio, OCR images, or complex Word layout.
- Simple `.docx` input is read as text on a best-effort basis using `zipfile` and XML; tables, formatting, headers, and embedded objects are not preserved.
- The generator creates Markdown only. A runtime with a document renderer may convert a validated result to Word, but that conversion is outside this package.
- Calculations support basic arithmetic over declared field names. A division by zero, unknown input, undeclared name, or unsupported expression produces a missing calculation, not a guessed result.
- Output is a drafting and traceability tool. It does not make organizational approvals, credit decisions, legal conclusions, or financial commitments.
