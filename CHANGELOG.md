# Changelog

## 0.2.0

- Add compact line-based .pic notation and a single draw.py entry point for .pic and XML.
- Add board2 (default in draw.py) and boardwide presets with measured lettering and improved spacing; retain the previous clean, pen and board styles and XML CLI.
- Validate complete SVG paths and report malformed path data before export.
- Warn when multiline labels exceed their resolved box height, using glyph bounds for bundled fonts and estimates for system fonts.
- Clarify point and anchor syntax, add a concise skill guide and separate references.
- No new runtime dependencies or font assets. Automatic text wrapping and obstacle avoidance are not implemented. Recolored reusable boxes should specify their desired radius.

## 0.1.0

- Initial XML renderer, SVG/PNG output and three drawing styles.
