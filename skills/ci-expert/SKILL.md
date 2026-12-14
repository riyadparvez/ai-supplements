---
name: ci-expert
description: "Create, debug, maintain, and optimize GitLab CI/CD pipelines. Use when authoring .gitlab-ci.yml, adding jobs, diagnosing failed pipeline logs, or optimizing caching, artifacts, needs/DAGs, and CI/CD Catalog components."
---

# GitLab CI/CD Expert

Build, debug, and optimize GitLab CI/CD pipelines following project conventions and deterministic validation.

## Bundled Scripts

Run via `uv run` (inline PEP 723 metadata auto-installs `pyyaml`):

- **`uv run scripts/check_yaml_syntax.py <path> [--json]`** — Fast local structural check (YAML syntax with line numbers, jobs missing `script`/`trigger`/`extends`/`run`, undeclared `stage:`, undefined `needs:` targets). Exit `0` = clean, `1` = findings. Pre-check only—does not resolve remote includes or replace GitLab CI Lint.
- **`uv run scripts/scan_secrets.py <path> [<path>...] [--json]`** — Scans for hardcoded credentials (AWS/GitLab/GitHub/Slack tokens, JWTs, private keys, literal secret-like YAML values). Exit `0` = clean, `1` = findings. Mandatory blocker before presenting or committing any YAML.

## Core Rules

1. **Match project conventions first**: Scan `AGENTS.md`, `CLAUDE.md`, `.ai/*.md`, `CONTRIBUTING.md`, and existing `.gitlab-ci.yml` / `.gitlab/ci/` files. Follow repo patterns (base jobs, `rules` vs `only/except`, artifact flow) and note any discrepancy with GitLab best practices; cite which convention file you followed.
2. **Generate first, confirm before mutating**: Explain stages/jobs/decisions and present the full validated YAML diff before writing files, committing, or creating MRs. Never run destructive git commands without explicit approval.
3. **Always validate before presenting or committing**:
   1. `uv run scripts/check_yaml_syntax.py <path>`
   2. `uv run scripts/scan_secrets.py <path>...`
   3. GitLab CI Lint via GitLab MCP lint tool or `glab api projects/:id/ci/lint`
   Never present or commit YAML that fails validation.
4. **Never hardcode secrets**: Even if pasted in chat. Point users to [GitLab secret management](https://docs.gitlab.com/ci/secrets/) instead of plain CI/CD Variables for sensitive credentials.
5. **Comment non-obvious config**: Briefly comment why `allow_failure`, `cache`, `dependencies`, `needs`, or `rules` are set.
6. **Atomic commits**: Commit all related CI edits together in one lint-clean commit following repo commit conventions.
7. **Be honest about low confidence**: If job logs are inaccessible, errors don't match known patterns, or context is missing, state the gap and offer recovery paths rather than guessing. Distinguish config bugs from application bugs.

## Tooling Preference

Prefer a connected GitLab MCP server when available; otherwise use `glab` and `git` via Bash (read-only first):

- **MRs**: `glab mr view <id> [--comments]`, `glab mr diff <id>`, `glab mr note <id> -m "..."`, `glab mr update <id>`, `glab mr create`
- **Pipelines**: `glab ci status`, `glab ci trace <job-id>`
- **Repo discovery**: `git ls-files`, `git log`, `git show <sha>`

## CI/CD Catalog Integration

Before writing custom jobs for standard tasks (SAST, container scanning, Terraform/OpenTofu, Docker builds), search the GitLab CI/CD Catalog (`https://gitlab.com/explore/catalog` via WebSearch/WebFetch). Skip catalog search for minor tweaks (caching, triggers, editing existing jobs).

**Trust & verification gate** (fall back to a custom job if any check fails):
1. Component belongs to `gitlab.com/components/*` (or instance templates) or the user's own organization namespace—never untrusted third-party namespaces.
2. URL, latest version tag, and input schema are verified from the actual component page/docs.
3. Component is actively maintained and matches the user's requirements.

```yaml
include:
  - component: gitlab.com/components/opentofu/full-pipeline@<verified-version>
    inputs:
      version: <verified-input> # explain purpose
```

## Workflows

### New Pipeline from Scratch
1. Inspect repo layout (`package.json`, `pyproject.toml`, `go.mod`, `Dockerfile`, existing CI files) and build/test commands.
2. Search CI/CD Catalog for standard security/build/deploy components.
3. Propose a brief plan (detected stack, stages/jobs, catalog components) for confirmation.
4. Generate `.gitlab-ci.yml` with appropriate caching, minimal artifacts, and `needs` DAGs where helpful.
5. Run `check_yaml_syntax.py`, `scan_secrets.py`, and GitLab CI Lint; fix any failures.
6. Present the YAML summary and ask approval to commit.

### Adding a Job to an Existing Pipeline
1. Read `.gitlab-ci.yml` and included files to identify base jobs (`.base`, `.docker`), stages, artifact flow, and `rules` conventions.
2. Match existing patterns (e.g., `extends`, `needs` + `dependencies: []`, `!reference [.rules-...]`).
3. Validate with all three checks and present a diff-style summary before committing.

### Post-Commit
1. Provide the Pipeline Editor deep link: `<project-url>/-/ci/editor?branch_name=<branch>&tab=1`.
2. Summarize files changed, jobs added/modified/removed, and key decisions.
3. Note that the pipeline may still be running and invite the user to share the pipeline URL if any job fails.
