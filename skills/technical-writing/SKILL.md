---
name: technical-writing
description: "Layered technical-writing standard: Diátaxis structure, Google developer style, STE instruction rules, and Global English syntax. Use for /technical-writing or when writing or reviewing docs, RFCs, READMEs, PR descriptions, or commit messages."
disable-model-invocation: true
---

# Technical writing

Write so a tired engineer understands on the first read.

- Cut every word that does no work. Use the short everyday word ("use", not "utilize").
- Use real symbol, file, flag, and command names rather than synonyms or descriptions.
- Don't invent jargon. Define a named pattern the first time it appears.
- Be specific: write "a column rename fails the build", not "schema changes can cause issues".
- Mix sentence lengths: split sentences with two thoughts; keep long sentences carrying one.
- When a rule makes a sentence worse, rewrite another way or leave it alone.

## 1. Pick one mode (Diátaxis)

One document, one mode. Split and link rather than mixing.

- **Tutorial (learning by doing):** State what the learner will build; every step produces a visible result; keep explanations to one clause plus a link.
- **How-to (steps to a goal):** Assume competence, focus on actions, allow forks, name by task.
- **Reference (facts for lookup):** Dry, complete, accurate description mirroring the thing described.
- **Explanation (understanding why):** One bounded topic covering design decisions, constraints, and alternatives. Opinion belongs here only.

## 2. Reader-focused sentences (Google developer style)

- Address the reader as "you" in present tense; use active voice unless the actor is unknown or irrelevant.
- Write steps as direct commands. Put the condition before the action and the common case first.
- Avoid buzzwords, figurative language, "please", and minimizing words ("simply", "easy", "quickly").
- Don't pre-announce or start consecutive sentences identically.
- Use descriptive link text, sentence-case headings (one h1, no skipped levels), numbered lists for sequences, bullets otherwise, and parallel list items.
- Put code in code font, UI labels in bold; use serial commas; drop "etc.".

## 3. Single-load instructions (STE)

- One instruction per sentence (≤~20 words); one thought per sentence elsewhere (≤~25 words).
- Place warnings and conditions before the step they guard.
- Keep articles ("the", "a"), use one word per meaning/action, and avoid unnecessary "-ing" forms.

## 4. Unambiguous syntax (Global English)

- Place modifiers ("only", "not") directly beside the word they modify; break up long noun strings.
- Make every "it", "they", and "this" point to one clear antecedent; never point "this"/"which" at a whole clause.
- Keep structural words like "that"; repeat articles in lists when needed for clarity.
- Prefer periods over semicolons or em dashes; avoid slashes and "(s)"; keep parentheticals grammatically complete.
- Use one consistent name per concept; skip idioms, Latin abbreviations, and metaphors.

## 5. Voice and repo rules

- Apply the **unslop** skill to every doc touched here.
- PR descriptions and commit messages follow all layers except Diátaxis. Keep a PR body readable in under a minute; link logs, SHAs, and tables rather than pasting them.
- Product UI copy follows product guidelines, not this doc standard.
- Match repo indentation (tabs where required), use real paths, verify every count/tree claim at commit time, and include the command that regenerates it.
