# Content Validation

Run these checks BEFORE creating any file that contains diagrams or structured
markup. Invalid content that reaches disk breaks rendering and downstream tools.

## Checklist

- **Mermaid**: valid node/edge syntax; quote labels containing special characters;
  balanced `subgraph`/`end`; no reserved-word node IDs.
- **ASCII diagrams**: aligned columns, consistent box characters, fits in a code
  fence; provide a one-line text description alongside complex diagrams.
- **Markdown**: balanced code fences; headings in order; tables with matching
  column counts.
- **Special characters**: escape `<`, `>`, `|`, and backticks where they would
  break tables or inline code.
- **Links / file refs**: paths resolve relative to the file being written.

## Accessibility

For any non-trivial visual (diagram, chart), include a short text alternative so
the content is usable without rendering the image.

## Rule

If a check fails, fix the content and re-validate before writing. Do not write
first and fix later.
