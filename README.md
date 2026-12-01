# Token-Compact: Lossless Semantic Compression for LLMs

**Save 30–55% of words (20–45% of tokens) across Claude 5.5 and Gemini 4 with near-100% blind-reader fidelity.**

An Agent Skill (`.claude/skills/token-compact/`) and CLI tool for compressing policies, `CLAUDE.md` files, skills, system prompts, and dense technical specs for modern LLM token efficiency. Empirically validated on both **Claude 5.5** (Opus, Sonnet, Haiku) and **Gemini 4** (Neon, Argon, Carbon, Hydrogen) using exact tokenizer measurements and blind fresh-agent comprehension benchmarks.

## Quick Start

Clone this repo (or copy `.claude/skills/token-compact/` into `~/.claude/skills/token-compact/`):

```bash
# In Claude Code:
/token-compact path/to/document.md
/token-compact path/to/notes.md --aggressive
```

### CLI Tool (Anthropic API, AWS Bedrock, Google Vertex AI)

```bash
pip install anthropic boto3 google-auth python-dotenv

# Two-pass lossless compression with invariant audit
./.claude/skills/token-compact/scripts/compress.sh input.md -o output.md --model opus-5.5 --rounds 2 --validate

# AWS Bedrock (Claude 5.5)
./.claude/skills/token-compact/scripts/compress.sh input.md --provider bedrock --aws-profile my-profile --model sonnet-5.5

# Google Vertex AI (Gemini 4)
./.claude/skills/token-compact/scripts/compress.sh input.md --provider vertex --gcp-project my-project --model gemini-argon

# Compare multiple models
./.claude/skills/token-compact/scripts/compress.sh input.md --compare-models --models opus-5.5 sonnet-5.5 gemini-argon
```

## What Changed in the 2026 Update

| Finding | 2026 Empirical Result |
|---|---|
| **Dual-tokenizer shift** | All Claude 5.5 tiers share one tokenizer; all Gemini 4 models share another. Claude 5.5 uses ~35–40% more tokens than Gemini 4 on the same English prose (and ~1.6× more than Claude 4.x), making compaction even higher leverage. |
| **Two-pass synthesis beats word-dropping** | Word-by-word article deletion yields only 10–15% savings on modern Claude 5.5 models. Synthesizing rules from scratch + stripping formatting chrome + tightening in Pass 2 reaches 30–55% word reduction (20–45% tokens) while preserving ~100% of invariants. |
| **XML no longer needed for Sonnet or Gemini** | Across all 7 models, telegraphic / flat-bullet prompts match verbose prose (**81.4% vs 82.9%** mean compliance) at **-60% tokens**. Sonnet 5.5 scores **90%** on flat bullets vs **80%** on XML; Gemini 4 gets no ROI from XML (+618% tag overhead). |
| **Abbreviation traps updated** | Punctuated abbreviations (`w/o`, `b/c`, `e.g.`, `i.e.`, `TL;DR`) remain **2–3× worse** on both tokenizers. Cryptic contractions (`fn`, `ctx`) cost **2–3× more** on Claude 5.5. Standard clear shorthands (`config`, `param`, `env`, `auth`, `repo`) save tokens on Claude 5.5 and break even on Gemini 4. |
| **Formatting chrome matters** | Stripping decorative `**bold**` lead-ins (-11 to -15%), inlining 1-line fenced blocks (-24 to -28%), and collapsing wide Markdown tables (-18 to -20%) cut tokens with zero semantic change. |
| **Lossless invariant guardrails** | Explicitly preserves hard-vs-guideline distinctions, asymmetric qualifiers, failure mechanisms, execution ordering, exact math signs, numeric derivations, distinct checklist items, and cross-file heading anchors. |

## Style Guide

See [STYLE_GUIDE.md](STYLE_GUIDE.md) for exact dual-tokenizer tables, 7-model format compliance results, and multi-document benchmark scores.

## Repository Layout

```
token-compact/
├── README.md
├── STYLE_GUIDE.md
└── .claude/skills/token-compact/
    ├── SKILL.md                 # Main skill definition
    ├── STYLE_GUIDE.md           # Bundled copy for standalone installs
    └── scripts/
        ├── compress.py          # Multi-provider CLI (Anthropic / Bedrock / Vertex)
        └── compress.sh          # Venv-aware shell launcher
```

## License

MIT
