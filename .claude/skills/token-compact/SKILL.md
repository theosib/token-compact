---
name: token-compact
description: Compress policies, CLAUDE.md files, skills, specs, and prompts for LLM token efficiency across Claude and Gemini while preserving every rule, exception, number, and command. Use when compacting, shrinking, or optimizing text for token savings.
argument-hint: "[file-or-selection] [--aggressive]"
---

# Token-Compact

Synthesize documents into maximum-density text for modern LLMs (**Claude 5.5** Opus/Sonnet/Haiku and **Gemini 4** Neon/Argon/Carbon/Hydrogen) with zero loss of behavioral rules, technical invariants, or cross-file anchors. See [STYLE_GUIDE.md](STYLE_GUIDE.md) for dual-tokenizer benchmarks.

## Goal and Modes

Rewrite each section from its extracted facts and rules rather than editing sentences word-by-word. Word-by-word article deletion saves only 10–15%; semantic synthesis saves 30–55% words (20–45% tokens) with identical comprehension. Never expand compact notes into full prose or unpack dense paragraphs into extra bullets. If a section is already minimal (pure commands, formulas, or terse notes), keep it verbatim rather than making lossy cuts.

- **Lossless mode (default)** — policies, org guidance, `CLAUDE.md`, skills, dense technical specs. Preserve every rule, exception, qualifier, number, command, sign, checklist item, and cited heading. Target **30–55% word reduction (20–45% tokens)** on prose docs; **15–30% words (10–20% tokens)** on already-dense technical specs.
- **Aggressive mode (`--aggressive` or explicit ask)** — verbose background docs, narratives, drafts. Also remove general domain background, rationale essays, and historical context. Target **50–65% word reduction (40–55% tokens)**.

## Two-Pass Synthesis Process

### Pass 1: Synthesize and Strip Formatting Chrome
- **Collapse prose into dense rules**: Merge 3–6 explanatory sentences covering one rule into 1–2 tight telegraphic clauses carrying every condition, mechanism, and exception.
- **Cut zero-information prose**: Delete preambles ("These are the conventions; follow for all work"), obvious rationale ("duplicates are annoying to reconcile"), rhetorical echoes, and restated paraphrases. Keep *why* only when it states a concrete failure mechanism or prevents a repeat mistake.
- **Deduplicate across sections**: State shared rules once in their primary section and cross-reference elsewhere (`see §Review and merge`). Keep explicit checklists complete as terse 1-line reminders so checklist readers never skip a check.
- **Avoid bullet explosion**: Pack tightly related clauses in compact paragraphs or multi-clause bullets; never split a dense paragraph into dozens of one-sentence bullets (+73% C5.5 / +173% G4 line overhead).
- **Remove formatting chrome**:
  - Strip decorative `**bold**` lead-ins and `*italics*` (saves 11–15%); keep emphasis only for high-stakes contrast.
  - Inline 1-line fenced code blocks (saves 24–28%); keep fences for multi-line commands/code.
  - Trim redundant inline backticks; keep them for exact CLI commands, flags, multi-token code snippets, and literal syntax that could be misread as prose (`` `[ID-123]` `` vs `` `ID-123` ``). Drop backticks on unambiguous plain identifiers (`u128`, `TypeTable`).
  - Collapse Markdown tables (+142% C5.5 / +327% G4 overhead) into one column-key header line plus compact `|`-separated data lines (no leading `- ` bullets) preserving every value.
  - Use flat `- ` bullets instead of numbered lists unless execution order or numeric item references are mandatory (+73% vs +112% C5.5; +173% vs +273% G4). Flatten 4-level headings to 2–3 levels.
- **Omit tutorials on standard tools** (explaining what Git, PostgreSQL, or REST is), while keeping project-specific defaults and any domain fact another model family might miss.

### Pass 2: Tighten, Apply Tokenizer Rules, and Audit Invariants
Re-read your Pass 1 draft against the original, cutting another 15–25% of remaining fluff while verifying zero lost invariants:

- **True telegraphic style**: Drop articles (`the`, `a`, `an`), dummy subjects (`it is`, `this lets`, `there is`, `in that case`), filler phrases (`in order to`, `make sure to`), and redundant copulas. Never revert to full grammatical prose.
- **Avoid punctuation bloat**: On modern tokenizers (especially Claude 5.5), punctuation tokens (`:`, `;`, `(`, `)`) are not free. Simple inline parens for brief qualifiers are fine; avoid replacing 1-token words (`and`, `or`, `for`) with multi-token symbol clusters (`+`, `w/o`, `b/c`, nested parens).
- **Cross-tokenizer rules (Claude 5.5 + Gemini 4)**:
  - Prefer `→` for prose cause-effect/flows (1 token on both tokenizers; avoids colliding with C/C++/Rust `->` operators), `key: value` for metadata, brace expansion for sibling paths (`src/{controllers,services,repos}`).
  - Use plain `and`, `or`, `,` instead of `+` (`+` saves 0% on both tokenizers and hurts readability).
  - Write `without`, `because`, `for example`, `that is` (or inline parens) instead of `w/o`, `b/c`, `e.g.`, `i.e.`, `TL;DR` — punctuated abbreviations cost **2–3× more** tokens on both tokenizers.
  - Keep clear single-token terms (`function`, `context`) intact; avoid cryptic contractions (`fn`, `ctx` cost **2–3× more** on Claude 5.5). Standard unambiguous shorthands (`config`, `param`, `env`, `auth`, `repo`, `DB`, `TS`) are safe (cheaper on Claude 5.5, equal on Gemini 4).
  - Use English words instead of CJK, math Unicode (`∀ ∃ ∧`), emoji (`✅ ❌`), or XML tags (+265% C5.5 / +618% G4 overhead; modern Claude 5.5 and Gemini 4 match XML compliance with flat Markdown).

## Invariants to Preserve Intact

Compress phrasing tightly around these items; never delete, blur, or invert them:

- **Strength and asymmetric qualifiers**: Hard-rule vs guideline boundaries, "in addition to, never instead of", "apply in good faith", and split exceptions ("cannot clear bar, though findings still raise it"; "open parent = recoverable, merged parent = not").
- **Failure mechanisms and traps**: Exact cause distinguishing two actions ("agent type, not `model` alias, decides routing"; "raw/web URL returns HTTP 200 login page"; "union after precision snap un-snaps vertices").
- **Ordering, signs, and full proofs**: Every step in sequential workflows ("write test → revert fix → watch fail → restore fix → watch pass"), required execution order (`init` before `bind`), and exact math signs/formulas (`-angle`, `(fx + px*cos + py*sin, fy - px*sin + py*cos)`).
- **Exact literals and derivations**: Numbers, thresholds, error codes, CLI commands, flags, paths, env vars, and non-obvious derivations (`SM_clock / (8 * 10) = SM_clock / 80`).
- **Distinct checklist items**: Compress every item in an explicit checklist to a terse 1-line entry; never drop a checklist item because an earlier section covers the topic.
- **Cross-file anchors**: Keep heading titles cited by sibling files intact (such as `Review and merge` or `Merging`). If you know a sibling file quotes prose you rewrote, mention it in your reply outside the compressed document.

## Examples

### Example 1: Policy Section Synthesis (~57% word savings, 0 rule loss)

Input:
```markdown
**Fetch the SDLC before** filing a ticket, creating a branch, opening a PR, or writing a commit message — i.e. at the start and the end of essentially any change. Don't work from memory of it; it is edited by pull request and it changes. Like this file, it lives in one place and is fetched rather than copied:

```
GH_HOST=git.internal.example gh api repos/org/bootstrap/contents/sdlc.md --jq .content | base64 -d
```

The same rules as any fetch from this host apply: `GH_HOST` (or `--hostname`) is required, and a `raw` or web URL returns a **login page with HTTP 200** rather than the file. If it is a login page, an error, or empty, **stop and tell the user** rather than guessing.

A review that ran no command and no probe doesn't count, and it still uses up a round; it can't end the cycle or lower the bar, though its findings can still raise it. Ask what it ran and what that printed. Probes run in scratch copies only: no production access, and no tracker or external writes.
```

Output:
```markdown
Fetch live SDLC before filing tickets, branching, opening PRs, or writing commits (start/end of any change); never work from memory (edited via PR):
`GH_HOST=git.internal.example gh api repos/org/bootstrap/contents/sdlc.md --jq .content | base64 -d`
Host fetch: `GH_HOST` (or `--hostname`) required; raw/web URLs return HTTP 200 login page. Login page, error, or empty → stop and tell user; never guess.

No-command/no-probe review: consumes a round, cannot clear/end cycle or lower bar, though findings still raise bar. Ask what ran and output. Probes: scratch copies only (no prod, tracker, or external writes).
```

### Example 2: Coding CLAUDE.md (~44% savings)

Input:
```markdown
## Environment & Testing
- Parallel cargo builds and parallel test runs always seem to go wrong due to race conditions. Either run them sequentially or run them in different locations.
- `./tools/run_test.sh tests/integration/NAME.c` compiles and runs a test.
- `./tools/diff_test.sh tests/integration/NAME.c` compares against cc (Clang) output.
- Never commit if `cargo test` fails.
## Key Invariants
- All integer literals are stored as u128 in the AST; narrowing happens in sema.
- The parser requires a TypedefOracle to disambiguate typedefs from identifiers.
- Type representation uses interning (TypeId indexes into a TypeTable).
```

Output:
```markdown
## Environment & Testing
- Cargo: run builds/tests sequentially or in separate dirs (parallel runs race).
- Commands: `cargo test` (never commit failing), `./tools/run_test.sh tests/integration/NAME.c` (compile+run), `./tools/diff_test.sh tests/integration/NAME.c` (diff vs Clang `cc`).
## Key Invariants
- Integer literals: u128 in AST, narrowed in sema; parser needs TypedefOracle; types interned via TypeId into TypeTable.
```

### Example 3: Wide Benchmark Table to Compact Rows (~20–30% savings, exact numbers)

Input:
```markdown
| Model | Mode | Metric | Max Dev | Lossless PSNR (Gain) | Lossy PSNR (Gain) | MAE / RMSE | CPU (768x512) |
|---|---|---|---|---|---|---|---|
| `m32_pixel_l2` | `shared` | `L2 / pixel` | `3.5` | `29.03 dB (+0.90 dB)` | `31.12 dB (+1.02 dB)` | `0.94 / 1.29` | `~590 ms` |
| `m32_sep_l2` | `separate` | `L2 / block` | `4.0` | `29.12 dB (+0.99 dB)` | `31.18 dB (+1.07 dB)` | `1.45 / 2.27` | `~630 ms` |
```

Output:
```markdown
Benchmarks (768x512; model | mode | metric | dev | lossless | lossy | MAE/RMSE | CPU):
m32_pixel_l2 | shared | L2/pixel | 3.5 | 29.03 (+0.90) dB | 31.12 (+1.02) dB | 0.94/1.29 | ~590ms
m32_sep_l2 | separate | L2/block | 4.0 | 29.12 (+0.99) dB | 31.18 (+1.07) dB | 1.45/2.27 | ~630ms
```

### Example 4: Compression Errors to Catch (Bad vs Good)

- Cause-effect inversion: "Synchronizer adds 2-cycle latency; bypass for fast protocols." → Bad: `sync bypass: 2-cycle latency` | Good: `synchronizer adds 2-cycle latency → bypass for fast protocols`
- Dropped asymmetric qualifier: "Cannot clear bar, though findings still raise it." → Bad: `doesn't count` | Good: `cannot clear bar, though findings still raise it`
- Blurred routing mechanism: "Verify session endpoint before `model` alias; never use agent type routing to commercial endpoint (reviewer included)." → Bad: `use approved models` | Good: `controlled work (reviewer included): verify session endpoint before model alias; never use agent type routing to commercial endpoint`

## Verification

Before emitting the final output:
1. **Invariant diff**: Verify every rule, conditional (`unless`, `except`, `though`, `only when`), number, sign, command, flag, and checklist item survives from the original.
2. **Inversion check**: Confirm every compressed clause preserves original subject, action, condition, and polarity.
3. **Anchor and length check**: Confirm cited heading titles survive and non-minimal sections are shorter than input (if word reduction on prose is below target, run another tightening pass).
4. **Blind fresh-agent test** (policies, org guidance, skills, critical `CLAUDE.md`): When subagents or multi-model CLI tools are available, give ONLY the compressed text to a fresh agent (ideally both Claude and Gemini for cross-family docs, such as Opus 5.5 and Gemini Argon) and probe org-specific rules, traps, and edge cases; fix any miss before finalizing.

## Output Format

- **Inline / stdout response**: Output ONLY the compressed document — no preamble. For documents ≥50 words, end with a single stats comment (exact tokens if measured via API/CLI, else word counts):
  ```markdown
  <!-- Compression: X → Y words (Z% reduction) -->
  ```
- **In-place file edit**: Write only the compressed document to the file (omit the stats comment unless requested), and report savings plus any sibling-file quote warnings in your reply.

## CLI Tool

Batch compression, 2-pass tightening, exact dual-tokenizer counts (Claude 5.5 + Gemini 4), and multi-model comparison: [scripts/compress.py](scripts/compress.py) (shell wrapper: [scripts/compress.sh](scripts/compress.sh)). Run from the skill directory (or pass its full path):
```bash
./scripts/compress.sh input.md -o output.md --model opus-5.5 --rounds 2 --validate
./scripts/compress.sh input.md --compare-models --models opus-5.5 sonnet-5.5 gemini-argon
```
