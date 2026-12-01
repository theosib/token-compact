# Token-Efficient Prompt Style Guide (2026 Edition)

Empirically validated recommendations for compressing system prompts, policies, `CLAUDE.md` files, skills, and technical specs across **Claude 5.5** (Opus, Sonnet, Haiku) and **Gemini 4** (Neon, Argon, Carbon, Hydrogen).

All numbers below come from exact tokenizer measurements on **Claude 5.5** (AWS Bedrock Converse `usage.inputTokens`) and **Gemini 4** (Vertex AI `countTokens`), paired with behavioral compliance and blind-reader fidelity evaluations across all seven models.

---

## Key Shifts in 2026 Models

1. **Two distinct tokenizers — both internally unified:**
   - All three **Claude 5.5** tiers (Opus, Sonnet, Haiku) share one tokenizer.
   - All four **Gemini 4** models (Neon, Argon, Carbon, Hydrogen) share one tokenizer.
   - **Claude 5.5 changed tokenizers from Claude 4.x**: the same English document costs **~35–40% more tokens** on Claude 5.5 than on Gemini 4 (and ~1.6× more than on Claude 4.x). Token compaction delivers even higher ROI on Claude 5.5.
2. **XML is no longer needed for Sonnet or Gemini:**
   - Earlier Claude 4.x tests showed Sonnet jumping from 62% → 100% with XML tags.
   - On **Claude 5.5 and Gemini 4**, flat bullets / telegraphic English match or beat XML across almost every model (e.g., Sonnet 5.5 scores **90%** on bare bullets vs **80%** on XML; Gemini 4 Neon scores **100%** on telegraphic vs **90%** on XML), while avoiding **+265% (Claude 5.5) / +618% (Gemini 4)** XML tag overhead.
3. **Semantic synthesis beats word deletion:**
   - Modern models follow micro-rules literally. Asking them to "drop articles and copulas" leads to timid sentence-by-sentence copy-editing (only 10–15% token savings on Claude 5.5).
   - **Two-pass synthesis** (Pass 1: synthesize rules + strip formatting chrome; Pass 2: tighten + audit invariants against original) achieves **30–55% word reduction / 20–45% token savings** on prose docs with ~100% blind-reader fidelity.

---

## Dual-Tokenizer Ground Truth (Claude 5.5 vs Gemini 4)

### 1. Words vs Abbreviations & Symbols

| Full Form | Claude 5.5 | Gemini 4 | Short / Symbol | Claude 5.5 | Gemini 4 | Verdict |
|---|---:|---:|---|---:|---:|---|
| `function` | 1 | 1 | `fn` | **2** | 1 | Keep `function` (`fn` costs 2× on C5.5) |
| `context` | 1 | 1 | `ctx` | **3** | 1 | Keep `context` (`ctx` costs 3× on C5.5) |
| `parameter` | 3 | 1 | `param` | **1** | 1 | `param` saves 2 tok on C5.5, tie on G4 |
| `configuration` | 3 | 1 | `config` | **1** | 1 | `config` saves 2 tok on C5.5, tie on G4 |
| `environment` | 2 | 1 | `env` | **1** | 1 | `env` saves 1 tok on C5.5, tie on G4 |
| `authentication` | 3 | 1 | `auth` | **2** | 1 | `auth` saves 1 tok on C5.5, tie on G4 |
| `without` | 1 | 1 | `w/o` | **3** | **3** | **Never use `w/o`** (3× worse on both) |
| `because` | 1 | 1 | `b/c` | **3** | **3** | **Never use `b/c`** (3× worse on both) |
| `for example` | 2 | 2 | `e.g.` | **4** | **4** | **Never use `e.g.`** (2× worse on both) |
| `that is` | 2 | 2 | `i.e.` | **4** | **4** | **Never use `i.e.`** (2× worse on both) |
| `in summary` | 3 | 2 | `TL;DR` | **5** | **3** | **Never use `TL;DR`** (worse on both) |
| `->` | 1 | 1 | `→` | 1 | 1 | Both 1 token on both tokenizers |
| `and` | 1 | 1 | `∧` | **2** | 1 | Keep English `and` |
| `for all` | 2 | 2 | `∀` | 2 | 1 | Keep English `for all` |
| `no` | 1 | 1 | `❌` | **2** | 1 | Keep English `no` |
| `function` | 1 | 1 | `函数` | **2** | 1 | Keep English (CJK hurts C5.5) |

**Rule of thumb:** Never use punctuated abbreviations (`w/o`, `b/c`, `e.g.`, `i.e.`, `TL;DR`) or cryptic contractions (`fn`, `ctx`). Standard unambiguous single-word tech shorthands (`config`, `param`, `env`, `auth`, `repo`, `DB`, `TS`) are safe and save tokens on Claude 5.5.

### 2. Structural Overhead (10-Item List)

| Format | Claude 5.5 | C5.5 Overhead | Gemini 4 | G4 Overhead |
|---|---:|---:|---:|---:|
| Bare words | 26 | baseline | 11 | baseline |
| Comma / pipe / slash / newline | 35 | +35% | 19–20 | +73–82% |
| Bullet list (`- item`) | 45 | +73% | 30 | +173% |
| JSON array | 47 | +81% | 30 | +173% |
| Numbered list (`1. item`) | 55 | +112% | 41 | +273% |
| Markdown table | 63 | **+142%** | 47 | **+327%** |
| XML tags (`<item>...</item>`) | 95 | **+265%** | 79 | **+618%** |

### 3. Character Classes (Chars per Token — Higher Is Cheaper)

| Class | Claude 5.5 | Gemini 4 | Takeaway |
|---|---:|---:|---|
| Common English prose | 4.34 | 6.62 | Efficient on both |
| Telegraphic English | 3.48 | 5.22 | High density with clear syntax |
| `snake_case` identifiers | 3.18 | 4.00 | Moderate |
| `camelCase` identifiers | 2.38 | 7.41 | Huge divergence across tokenizers |
| Decorative Markdown (`**bold**`, `` `code` ``) | 2.54 | 3.56 | Strip decorative wrappers |
| Math Unicode (`∀ ∃ ∧`) | 1.73 | 2.85 | Avoid |
| Emoji markers (`✅ ❌ ⚠️`) | 1.67 | 3.78 | Avoid |
| CJK prose | 0.94 | 1.47 | Avoid |

### 4. Formatting Chrome & Semantic Merging Savings

| Transformation | Claude 5.5 Savings | Gemini 4 Savings |
|---|---:|---:|
| Semantic merge (4-sentence rule → 1 dense clause) | **+65.9%** | **+65.0%** |
| Inline 1-line fenced code blocks | **+23.5%** | **+27.8%** |
| Collapse wide Markdown table → compact `\|` rows | **+19.7%** | **+17.6%** |
| Strip decorative `**bold**` bullet lead-ins | **+15.4%** | **+11.1%** |
| Trim redundant inline `` `backticks` `` | **+12.2%** | **+11.1%** |
| Replace `and` with `+` | **0.0%** | **0.0%** |

**Important Claude 5.5 nuance (punctuation bloat):** Dropping 1-token English words (`the`, `is`) saves tokens, while replacing 1-token words with extra punctuation (`:`, `;`, `(`, `)`) can save zero tokens or inflate Claude 5.5 counts. Also never unpack a dense paragraph into dozens of one-sentence bullets — bullet/newline overhead can make output *longer* than the source.

---

## Format × Model Instruction Compliance (All 7 Models, 2026)

12 behavioral + policy-nuance rules tested across 10 reasoning probes (including conditional overrides, PII refusal, asymmetric review qualifiers, and hard-vs-guideline policy boundaries), judged deterministically:

| Format | C5.5 Tok | G4 Tok | Opus 5.5 | Sonnet 5.5 | Haiku 5.5 | Gemini Neon | Gemini Argon | Gemini Carbon | Gemini Hydrogen | 7-Model Mean |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `verbose_prose` | 506 | 340 | 80% | 90% | 80% | 90% | 70% | 80% | 90% | 82.9% |
| `bare_bullets` | 231 | 156 | 80% | **90%** | 70% | **90%** | 80% | 70% | 70% | 78.6% |
| `telegraphic` | **203** | **139** | 70% | 80% | 80% | **100%** | 80% | **80%** | 80% | **81.4%** |
| `xml_tagged` | 469 | 314 | 90% | 80% | 90% | 90% | 90% | 80% | 80% | 85.7% |

**Practical recommendation:**
- Default to **telegraphic Markdown with flat bullets** across all Claude 5.5 and Gemini 4 models (**-60% tokens**, virtually identical compliance to verbose prose: 81.4% vs 82.9%).
- Skip XML for general prompts, policies, `CLAUDE.md`, and skills (+131% tokens over telegraphic for minimal gain, and slightly *worse* on Sonnet 5.5 and Gemini Hydrogen). Reserve XML only for wrapping untrusted data payloads or tiny safety-critical rule blocks specifically targeting Haiku 5.5.

---

## Lossless Invariant Protection (Preventing Silent Regressions)

Real-world audits of compressed engineering policies and technical specs show six recurring failure modes. Always verify these survive intact:

1. **Hard-rule vs guideline boundaries and asymmetric qualifiers:** Keep phrases like "in addition to, never instead of", "apply in good faith", and split exceptions ("cannot clear bar, though findings still raise it"; "open parent = recoverable, merged parent = not").
2. **Failure mechanisms and routing traps:** Preserve *why* a failure happens when it distinguishes two actions ("agent type, not `model` alias, decides routing"; "raw/web URL returns HTTP 200 login page").
3. **Ordering, signs, and full proofs:** Keep every step of multi-step workflows ("write test → revert fix → watch fail → restore fix → watch pass"), required ordering, and exact formula signs.
4. **Numeric literals, flags, commands, and derivations:** Preserve exact thresholds, error codes, CLI invocations, env vars, and non-obvious derivations (`0.8 * tan(30) = 0.46 > w/2 = 0.33`).
5. **Distinct checklist items:** Compress each item in an explicit checklist to a terse 1-line entry; never delete a checklist item just because an earlier policy section covers the topic.
6. **Cross-file heading anchors:** Keep section titles cited by sibling files intact, and flag any sibling file whose quoted text changed.

---

## Multi-Document Evaluation Results (8 Real Documents × 7 Models, 2026)

Evaluated across 8 real engineering documents spanning 1K–8K Claude 5.5 tokens (engineering SDLC policy, org-wide agent guidance, infrastructure design doc, compiler `CLAUDE.md`, ML/CUDA `CLAUDE.md` with benchmark table, dense 20 KB geometric/hardware `CLAUDE.md`, CLI utility doc, and an MCP engineering skill) with **57 targeted probes** testing subtle qualifiers, hard-vs-guideline rules, numeric literals, exact commands, and traps. Uncompressed baseline fidelity: ~99%.

### Compressor Comparison (Two-Pass Lossless Mode)

| Compressor | Docs | Mean Word Savings | Mean C5.5 Token Savings | Mean G4 Token Savings | Priority Blind-Reader Fidelity | Anti-Pattern Hits |
|---|---:|---:|---:|---:|---:|---:|
| **Gemini 4 Argon** | 8 | **+35.3%** | **+23.6%** | **+26.0%** | **98.9%** | 0 |
| **Gemini 4 Neon** | 8 | **+35.1%** | **+24.3%** | **+27.1%** | **99.2%** | 0 |
| **Claude Sonnet 5.5** | 8 | +19.8% | +13.5% | +15.4% | **100.0%** | 0 |
| **Claude Opus 5.5** | 8 | +20.9% | +14.1% | +16.0% | **99.4%** | 0 |
| **Claude Haiku 5.5** | 8 | +27.4% | +17.9% | +19.8% | 93.2%* | 0 |
| **Gemini 4 Carbon** | 3† | +43.2% | +29.3% | +34.5% | 97.2% | 0 |
| **Gemini 4 Hydrogen** | 3† | +41.5% | +27.3% | +32.6% | 98.1% | 0 |

*\*Haiku 5.5 drops edge numeric details on ultra-dense 20 KB technical specs (71% on the dense hardware spec vs 100% for Sonnet 5.5, Gemini Argon, and Gemini Neon); reserve Haiku for light/medium prose docs.*
*†Tested on the 3 core policy, org-guidance, and compiler `CLAUDE.md` documents (the 8-doc mean includes already hyper-dense specs with lower lossless headroom).*

### Cross-Family Blind-Reader Matrix (Policy & Org-Guidance Docs, All 7 Readers)

Fresh blind agents read ONLY the compressed document and answered 22 policy/edge-case probes (12 on the SDLC policy, 10 on org-wide guidance):

| Document & Compressor | Token Savings (C5.5 / G4) | Opus 5.5 | Sonnet 5.5 | Haiku 5.5 | Neon | Argon | Carbon | Hydrogen | 7-Reader Mean |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SDLC Policy (`opus-5.5`) | +19.5% / +23.0% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | **100%** |
| SDLC Policy (`sonnet-5.5`) | +13.9% / +17.0% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | **100%** |
| SDLC Policy (`gemini-argon`) | **+24.2% / +29.9%** | 92% | 100% | 83% | 100% | 100% | 100% | 92% | **95%** |
| Org Guidance (`opus-5.5`) | +20.0% / +26.4% | 100% | 90% | 90% | 90% | 100% | 100% | 90% | **94%** |
| Org Guidance (`sonnet-5.5`) | +14.8% / +19.5% | 100% | 100% | 100% | 90% | 100% | 80% | 90% | **94%** |
| Org Guidance (`gemini-argon`) | **+35.0% / +42.3%** | 100% | 100% | 90% | 90% | 90% | 100% | 90% | **94%** |

### Key Practical Takeaways

- **Best compressor:** **Gemini 4 Argon / Neon** achieve **1.5–2× higher token reduction** than Claude 5.5 across every document class while maintaining 98.9–99.2% priority-reader fidelity and identical 94% 7-reader fidelity on long org guidance (+35–42% savings vs Opus 5.5's +20–26%).
- **Best high-stakes workflow:** Compress in 2 passes with **Gemini 4 Argon** (or **Opus 5.5** if staying single-family), then run a blind fresh-agent probe pass on **both Opus 5.5 and Gemini Argon** to catch any remaining 1-in-10 edge case and patch it in a single line.
- **Why word savings exceed Claude 5.5 token savings:** Dropped glue words (`the`, `a`, `is`) are 1-token words, while preserved identifiers, numbers, and paths are 2–8 tokens each on Claude 5.5. On already-dense technical specs (2.6 tokens/word), expect 10–18% lossless token savings; on prose policies, expect 20–42% lossless token savings (30–48% word savings).
