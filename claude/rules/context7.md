Use Context7 MCP to fetch up-to-date docs whenever the user asks about a library, framework, SDK, API, CLI tool, or cloud service—including API syntax, configuration, version migrations, setup, or library-specific debugging. Always verify even for well-known tools; prefer Context7 over web search for library docs.

Skip for: refactoring, writing scripts from scratch, business-logic debugging, code review, or general programming concepts.

## Steps

1. Call `resolve-library-id` with the library name and user question (skip if an exact `/org/project` ID was provided).
2. Choose the best `/org/project` match by exact name, relevance, snippet count, reputation (High/Medium), and benchmark score; pick version-specific IDs when a version is mentioned. Retry with alternate names (e.g., `"next.js"` vs `"nextjs"`) if results look off.
3. Call `query-docs` with the selected ID and the user's full question (not isolated keywords).
4. Answer grounded in the fetched docs.
