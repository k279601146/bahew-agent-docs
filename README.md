# Bahew Agent Docs

Bilingual (English / 简体中文) documentation site for **Bahew Agent**, the multi-app AI Agent backend built on Google ADK and the AG-UI 1.0 protocol.

The API behavior documented here reflects the `saasagent` server project (`src/saas_agent/`).

## Structure

```text
.
├── docs.json                     # Site config: theme, navigation, languages (en default, zh)
├── index.mdx                     # Introduction (English)
├── quickstart.mdx                # Quickstart (English)
├── concepts/                     # Core concept guides (English)
│   ├── authentication.mdx
│   ├── isolation-and-entities.mdx
│   └── runs-and-streaming.mdx
├── guides/                       # Task guides (English)
│   ├── memory-knowledge.mdx
│   ├── tools-and-sandboxes.mdx
│   ├── media-billing.mdx
│   └── sdks.mdx
├── zh/                           # Chinese translations (same paths under zh/)
│   ├── index.mdx
│   ├── quickstart.mdx
│   ├── concepts/
│   └── guides/
├── openapi/
│   ├── en.json                   # Generated: enriched English OpenAPI 3.1 spec
│   └── zh.json                   # Generated: enriched Chinese OpenAPI 3.1 spec
├── scripts/
│   ├── build_openapi.py          # Generates openapi/en.json and openapi/zh.json
│   ├── openapi.base.json         # Snapshot of the server's /openapi.json
│   └── meta/                     # Enrichment metadata (tags, operations, schemas)
│       ├── tags.json
│       ├── ops_*.json
│       └── schemas.json
├── logo/                         # Light / dark wordmarks
└── favicon.svg
```

## API reference

The API Reference tab renders `openapi/en.json` for English readers and `openapi/zh.json` for Chinese readers. Both are generated from `scripts/openapi.base.json` plus the bilingual metadata in `scripts/meta/`:

- `tags.json` — tag display names and descriptions (and sidebar order via `TAG_ORDER`).
- `ops_*.json` — localized summary and description for every operation (206 operations across 153 paths).
- `schemas.json` — schema, property, and common field descriptions.

The build script also:

- adds server URLs, authentication schemes (`bearerAuth`, `appApiKey`, `platformAdminKey`), and per-operation `security` requirements;
- removes redundant `Authorization` / `X-API-Key` header parameters represented by the schemes, keeping delegation headers (`X-User-Id`, `X-User-Sub`) documented;
- adds documented `401`, `403`, and `429` responses on authenticated endpoints;
- fails if any operation in the base spec lacks a localized summary/description.

### Refresh the API reference

1. Fetch the latest spec from the running server:

   ```bash
   curl -sS https://agent.bahew.com/openapi.json -o scripts/openapi.base.json
   ```

2. Check whether any new operations need entries (the build reports missing keys):

   ```bash
   python scripts/build_openapi.py
   ```

3. Add metadata under `scripts/meta/ops_*.json` for new operations, then rerun the build.

## Localization

- Default language is English (`index.mdx`, `quickstart.mdx`, ...). Chinese pages live under `zh/` with matching filenames and are listed in `docs.json` under `navigation.languages`.
- A page path must appear in exactly one language entry.
- Cross-language links should stay within the same locale (`/zh/...` from Chinese pages, `/...` from English pages).
- Navigation labels (tab names, group names, page titles) are localized per language entry.

## Previewing locally

Install the Mintlify CLI and run it where `docs.json` lives:

```bash
npm i -g mint
mint dev
```

The preview serves at `http://localhost:3000`.

## Editing guidelines

- Keep both languages in sync when adding or changing a page.
- Use active voice and second person; keep sentences concise.
- Write UI elements in bold and wrap file paths, commands, and symbols in backticks.
- Do not add hyperlinks to third-party documentation platform sites; link only to pages in this repository or to `agent.bahew.com`.
- After changing `docs.json` or MDX pages, verify JSON validity and that every page listed in the navigation exists.
