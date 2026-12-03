# Contributing

Add a skill as `plugins/ai-accounting/skills/<name>/SKILL.md`. Put code shared by skills in `plugins/ai-accounting/scripts/` and call it as `../../scripts/...` from the skill. Document optional integrations explicitly.

Run the Python tests, and the Gmail server's typecheck, tests and build when you change it (see DEVELOPERS.md). Use synthetic financial data in tests. Never commit personal documents, settings, credentials, or signed URLs.

Contributions are under the MIT License.
