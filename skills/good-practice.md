# Verification Hierarchy

Prefer stronger, earlier guarantees over prose instructions. Reach for higher layers only for what lower layers cannot enforce.

1. **Codebase shape** (make the right thing easy)
   - Strong types that make illegal states unrepresentable; refinement types
   - Deep modules with clear boundaries
   - AST-based codemods for repo-wide edits instead of find-and-replace
   - Delete dead code and legacy APIs so agents cannot copy stale patterns
2. **Static analysis** (catch bugs before runtime)
   - Type checking, custom lint rules, formatters
   - Architecture, import-boundary, and dependency rules
   - Dead-code and unused-export detection
3. **Testing** (verify behavior on examples)
   - Integration and end-to-end tests over brittle unit mocks
   - Snapshot/golden tests
   - Property-based testing and fuzzing
   - Model-based, differential, and contract tests
   - Mutation testing to verify tests actually catch faults
4. **Formal methods** (prove behavior on all inputs)
   - Model checking (TLA+), proof assistants (Lean, Coq), SMT solvers (Z3), design by contract
5. **Runtime** (verify production behavior)
   - Runtime assertions and invariants
   - Deterministic simulation testing, record and replay
   - Observability, tracing, feature flags, canary releases
6. **Feedback loop** (make verification usable by agents)
   - CI gates, hermetic/reproducible builds, sandboxed environments
   - Fast test loops and evals
7. **Agent judgment**
   - Rules, skills, prompts, and code review—only for what tools above cannot decide
