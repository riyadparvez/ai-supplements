---
name: principle-migrate-callers-then-delete-legacy-apis
description: "Apply when introducing a new internal API while old callers still exist. Migrate callers and delete the old API in the same wave instead of preserving compatibility layers."
disable-model-invocation: true
---

# Migrate Callers Then Delete Legacy APIs

- Migrate all internal callers to the new API and delete the legacy API in the same wave—do not keep compatibility shims.
- Update tests to assert the new contract; delete tests that only protect pre-refactor internals.

**Applies when:**
- No external consumers depend on backward compatibility
- The repo can take coordinated breaking changes
- The change is an internal simplification or refactor
