# Documentation project instructions

## About this project

- This is the documentation site for **Bahew Agent**, the multi-app AI Agent backend built on Google ADK and the AG-UI 1.0 protocol.
- Pages are MDX files with YAML frontmatter.
- Configuration lives in `docs.json` (navigation, theme, languages).
- The API source of truth is the `saasagent` repository (`src/saas_agent/api_gateway/routers/*`, `docs/api/api-catalog.md`). When writing endpoint descriptions, verify behavior against that source rather than guessing.
- The site supports English (default) and Simplified Chinese via `navigation.languages`.

## Terminology

- Use "App" (capitalized) for the tenant entity, "Agent", "Conversation", "Run", "Event", "ADK Session".
- "End user" for terminal users of an App; "platform developer" for account owners.
- Keep technical identifiers (`app_id`, `conversation_id`, `sk-app-*`, `RUN_FINISHED`, `seq`) verbatim.
- Chinese pages: keep entity names such as App / Agent / Run / Conversation / ADK Session / Artifact / Webhook in English where they refer to the product entity.

## Style preferences

- Use active voice and second person ("you" / "你").
- Keep sentences concise — one idea per sentence.
- Sentence case for English headings; Chinese headings use short noun phrases.
- Bold for UI elements: Click **Settings**.
- Code formatting for file names, commands, paths, headers, and code references.
- Never embed hyperlinks to third-party documentation platforms; link only to pages in this repository or to `agent.bahew.com`.

## File layout

- Default language pages live at the repo root: `index.mdx`, `quickstart.mdx`, `concepts/*.mdx`, `guides/*.mdx`.
- Chinese pages mirror the same paths under `zh/`: `zh/index.mdx`, `zh/quickstart.mdx`, `zh/concepts/*.mdx`, `zh/guides/*.mdx`.
- A page path must appear in exactly one language's navigation entry.
- When you add a page, add it to `docs.json` in every language entry and keep both versions consistent.

## API reference generation

- `openapi/en.json` and `openapi/zh.json` are generated; do not edit them by hand.
- Edit `scripts/meta/ops_*.json` (summaries/descriptions), `scripts/meta/tags.json` (tag labels and descriptions), or `scripts/meta/schemas.json` (schema/field descriptions), then run:

  ```bash
  python scripts/build_openapi.py
  ```

- After syncing a new server spec into `scripts/openapi.base.json`, the build fails if any operation is missing localized metadata. Add the missing entries before committing.
- If auth or header handling rules change, update `security_for()`, `STRIP_HEADERS`, and `PARAM_DESC` in `scripts/build_openapi.py`.

## Validation checklist

Before finishing a docs change:

1. `python -m json.tool docs.json > /dev/null` succeeds.
2. Every page listed in `docs.json` exists on disk (and vice versa for intended pages).
3. `python scripts/build_openapi.py` completes without missing-metadata errors.
4. Confirm no documentation page or config file contains links to third-party documentation platform sites; links should point only to pages in this repository or to `agent.bahew.com`.
5. For content changes, verify both English and Chinese versions were updated.
