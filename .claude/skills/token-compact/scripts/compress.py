#!/usr/bin/env python3
"""
Document compression CLI using empirically validated two-pass semantic synthesis.

Supports:
  - Anthropic API (ANTHROPIC_API_KEY): claude-opus-5-5, claude-sonnet-5-5, claude-haiku-5-5
  - AWS Bedrock (--provider bedrock): opus-5.5, sonnet-5.5, haiku-5.5
  - Google Vertex AI (--provider vertex): gemini-neon, gemini-argon, gemini-carbon, gemini-hydrogen

Usage:
  python compress.py input.md -o output.md --model opus-5.5 --rounds 2 --validate
  python compress.py input.md --provider bedrock --aws-profile default --model sonnet-5.5
  python compress.py input.md --provider vertex --gcp-project my-project --model gemini-argon
  python compress.py input.md --compare-models --models opus-5.5 sonnet-5.5 gemini-argon
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from dotenv import load_dotenv

# Walk up from script directory to load .env if present
_dir = Path(__file__).resolve().parent
while _dir != _dir.parent:
    _env = _dir / ".env"
    if _env.exists():
        load_dotenv(_env)
        break
    _dir = _dir.parent

MODEL_REGISTRY = {
    # Claude 5.5
    "opus-5.5": {
        "anthropic": "claude-opus-5-5",
        "bedrock": "global.anthropic.claude-opus-5-5",
        "family": "claude",
    },
    "sonnet-5.5": {
        "anthropic": "claude-sonnet-5-5",
        "bedrock": "global.anthropic.claude-sonnet-5-5",
        "family": "claude",
    },
    "haiku-5.5": {
        "anthropic": "claude-haiku-5-5",
        "bedrock": "global.anthropic.claude-haiku-5-5",
        "family": "claude",
    },
    # Gemini 4
    "gemini-neon": {"vertex": "gemini-4-neon", "family": "gemini"},
    "gemini-argon": {"vertex": "gemini-4-argon", "family": "gemini"},
    "gemini-carbon": {"vertex": "gemini-4-carbon", "family": "gemini"},
    "gemini-hydrogen": {"vertex": "gemini-4-hydrogen", "family": "gemini"},
    # Short convenience aliases
    "opus": {"alias": "opus-5.5"},
    "sonnet": {"alias": "sonnet-5.5"},
    "haiku": {"alias": "haiku-5.5"},
    "neon": {"alias": "gemini-neon"},
    "argon": {"alias": "gemini-argon"},
    "carbon": {"alias": "gemini-carbon"},
    "hydrogen": {"alias": "gemini-hydrogen"},
}


def resolve_model(name: str) -> str:
    entry = MODEL_REGISTRY.get(name)
    if not entry:
        valid = sorted(k for k, v in MODEL_REGISTRY.items() if "alias" not in v)
        raise ValueError(f"Unknown model {name!r}. Valid models: {', '.join(valid)}")
    return entry.get("alias", name)


def load_skill_instructions() -> str:
    skill_path = Path(__file__).resolve().parent.parent / "SKILL.md"
    if skill_path.exists():
        text = skill_path.read_text()
        if text.startswith("---"):
            parts = text.split("---", 2)
            if len(parts) == 3:
                return parts[2].strip()
        return text.strip()
    return (
        "Compress the document into dense telegraphic English for Claude 5.5 and Gemini 4. "
        "Synthesize prose into tight rules, strip decorative bold/backticks/tables, avoid "
        "punctuated abbreviations (w/o, b/c, e.g., i.e., TL;DR), cryptic contractions (fn, ctx), "
        "CJK, emoji, math Unicode, and XML tags. Preserve every rule, exception, asymmetric "
        "qualifier, failure trap, numeric literal, command, flag, sign, checklist item, and "
        "cited heading. Output ONLY the compressed document."
    )


def strip_stats_comment(text: str) -> str:
    return re.sub(r"\n*<!--\s*Compression:.*?-->\s*$", "", text.strip(), flags=re.DOTALL).strip()


class ProviderClient:
    def __init__(self, provider: str | None, aws_profile: str | None, aws_region: str, gcp_project: str | None, gcp_location: str):
        self.explicit_provider = provider
        self.aws_profile = aws_profile or os.environ.get("AWS_PROFILE")
        self.aws_region = aws_region or os.environ.get("AWS_REGION", "us-east-1")
        self.gcp_project = gcp_project or os.environ.get("VERTEX_PROJECT") or os.environ.get("GOOGLE_CLOUD_PROJECT")
        self.gcp_location = gcp_location or os.environ.get("VERTEX_LOCATION", "global")
        self._anthropic = None
        self._bedrock = None
        self._claude_overhead = None

    def _pick_provider(self, model_key: str) -> str:
        info = MODEL_REGISTRY[model_key]
        if self.explicit_provider:
            if self.explicit_provider not in info:
                raise ValueError(f"Model {model_key!r} is not available on provider {self.explicit_provider!r}")
            return self.explicit_provider
        if info["family"] == "gemini":
            return "vertex"
        if os.environ.get("ANTHROPIC_API_KEY") and not self.aws_profile:
            return "anthropic"
        return "bedrock"

    def _get_anthropic(self):
        if self._anthropic is None:
            import anthropic
            self._anthropic = anthropic.Anthropic()
        return self._anthropic

    def _get_bedrock(self):
        if self._bedrock is None:
            import boto3
            from botocore.config import Config
            sess = boto3.Session(profile_name=self.aws_profile, region_name=self.aws_region)
            self._bedrock = sess.client(
                "bedrock-runtime",
                config=Config(read_timeout=300, connect_timeout=30, retries={"max_attempts": 5, "mode": "adaptive"}),
            )
        return self._bedrock

    def _get_gcp_token(self) -> str:
        gcloud = shutil.which("gcloud") or os.environ.get("GCLOUD_BIN", "gcloud")
        try:
            import google.auth
            import google.auth.transport.requests
            creds, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
            creds.refresh(google.auth.transport.requests.Request())
            if creds.token:
                return creds.token
        except Exception:
            pass
        return subprocess.check_output([gcloud, "auth", "application-default", "print-access-token"]).decode().strip()

    def generate(self, model_key: str, user_prompt: str, system_prompt: str = "", max_tokens: int = 16384) -> str:
        provider = self._pick_provider(model_key)
        model_id = MODEL_REGISTRY[model_key][provider]

        if provider == "anthropic":
            c = self._get_anthropic()
            kwargs = {
                "model": model_id,
                "max_tokens": max_tokens,
                "messages": [{"role": "user", "content": user_prompt}],
            }
            if system_prompt:
                kwargs["system"] = system_prompt
            resp = c.messages.create(**kwargs)
            return "".join(b.text for b in resp.content if getattr(b, "type", None) == "text").strip()

        if provider == "bedrock":
            br = self._get_bedrock()
            kwargs = {
                "modelId": model_id,
                "messages": [{"role": "user", "content": [{"text": user_prompt}]}],
                "inferenceConfig": {"maxTokens": max_tokens},
            }
            if system_prompt:
                kwargs["system"] = [{"text": system_prompt}]
            resp = br.converse(**kwargs)
            parts = resp["output"]["message"]["content"]
            return "".join(p["text"] for p in parts if "text" in p).strip()

        if provider == "vertex":
            if not self.gcp_project:
                raise RuntimeError("Vertex AI requires --gcp-project or VERTEX_PROJECT / GOOGLE_CLOUD_PROJECT env var.")
            url = (
                f"https://aiplatform.googleapis.com/v1/projects/{self.gcp_project}"
                f"/locations/{self.gcp_location}/publishers/google/models/{model_id}:generateContent"
            )
            payload = {
                "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                "generationConfig": {
                    "maxOutputTokens": max_tokens,
                    "temperature": 0.0,
                    "thinkingConfig": {"thinkingLevel": "MEDIUM"},
                },
            }
            if system_prompt:
                payload["systemInstruction"] = {"parts": [{"text": system_prompt}]}
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode(),
                headers={
                    "Authorization": f"Bearer {self._get_gcp_token()}",
                    "Content-Type": "application/json",
                },
            )
            with urllib.request.urlopen(req, timeout=240) as resp:
                data = json.loads(resp.read().decode())
            parts = data["candidates"][0]["content"]["parts"]
            return "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()

        raise ValueError(f"Unsupported provider: {provider}")

    def count_tokens(self, text: str, model_key: str) -> int | None:
        provider = self._pick_provider(model_key)
        try:
            if provider == "anthropic":
                c = self._get_anthropic()
                r = c.messages.count_tokens(
                    model=MODEL_REGISTRY[model_key]["anthropic"],
                    messages=[{"role": "user", "content": text}],
                )
                return max(1, r.input_tokens - 7)
            if provider == "bedrock":
                br = self._get_bedrock()
                haiku_id = MODEL_REGISTRY["haiku-5.5"]["bedrock"]
                if self._claude_overhead is None:
                    c1 = br.converse(
                        modelId=haiku_id,
                        messages=[{"role": "user", "content": [{"text": "a"}]}],
                        inferenceConfig={"maxTokens": 1},
                    )["usage"]["inputTokens"]
                    self._claude_overhead = c1 - 1
                r = br.converse(
                    modelId=haiku_id,
                    messages=[{"role": "user", "content": [{"text": text}]}],
                    inferenceConfig={"maxTokens": 1},
                )
                return r["usage"]["inputTokens"] - self._claude_overhead
            if provider == "vertex" and self.gcp_project:
                model_id = MODEL_REGISTRY[model_key]["vertex"]
                url = (
                    f"https://aiplatform.googleapis.com/v1/projects/{self.gcp_project}"
                    f"/locations/{self.gcp_location}/publishers/google/models/{model_id}:countTokens"
                )
                req = urllib.request.Request(
                    url,
                    data=json.dumps({"contents": [{"role": "user", "parts": [{"text": text}]}]}).encode(),
                    headers={
                        "Authorization": f"Bearer {self._get_gcp_token()}",
                        "Content-Type": "application/json",
                    },
                )
                with urllib.request.urlopen(req, timeout=20) as resp:
                    return json.loads(resp.read().decode())["totalTokens"]
        except Exception:
            return None
        return None


def compress_text(
    client: ProviderClient,
    text: str,
    model_key: str,
    skill_prompt: str,
    rounds: int = 2,
    aggressive: bool = False,
    keep_headings: list[str] | None = None,
) -> str:
    mode_note = "Use AGGRESSIVE mode." if aggressive else "Use LOSSLESS mode (default)."
    heading_note = (
        f" Keep these cited heading phrases intact: {', '.join(keep_headings)}."
        if keep_headings
        else ""
    )
    p1 = (
        f"Compress the following document following the skill instructions. {mode_note}{heading_note}\n\n"
        f"--- DOCUMENT START ---\n{text}\n--- DOCUMENT END ---"
    )
    out = strip_stats_comment(client.generate(model_key, p1, system_prompt=skill_prompt))

    if rounds >= 2:
        p2 = (
            f"Run Pass 2 (tightening + invariant audit) on your Pass 1 draft. {mode_note}{heading_note}\n"
            "Cut remaining filler, prose transitions, cross-section repetition, and punctuation bloat "
            "while verifying EVERY rule, exception, asymmetric qualifier, failure trap, numeric literal, "
            "command, flag, sign, checklist item, and cited heading against the ORIGINAL.\n\n"
            f"--- ORIGINAL ---\n{text}\n--- END ORIGINAL ---\n\n"
            f"--- PASS 1 DRAFT ---\n{out}\n--- END PASS 1 DRAFT ---\n\n"
            "Output ONLY the final tightened document."
        )
        out = strip_stats_comment(client.generate(model_key, p2, system_prompt=skill_prompt))

    return out


def validate_fidelity(client: ProviderClient, original: str, compressed: str, model_key: str) -> str:
    prompt = f"""Audit this compression for information loss or meaning inversion.

ORIGINAL:
---
{original[:24000]}
---

COMPRESSED:
---
{compressed[:24000]}
---

Check specifically for:
1. Meaning inversions (flipped subject/object, polarity, or cause-effect)
2. Dropped asymmetric qualifiers or hard-rule vs guideline distinctions
3. Dropped failure mechanisms, traps, ordering constraints, or math signs
4. Dropped or altered numeric literals, commands, flags, paths, or checklist items
5. Broken or renamed section headings

List ONLY items lost, altered, or inverted, rated CRITICAL / MINOR / OK.
Do not flag harmless rephrasing. If nothing important was lost, output: "No semantic loss detected." """
    return client.generate(model_key, prompt, max_tokens=4096)


def main():
    parser = argparse.ArgumentParser(
        description="Compress documents for Claude 5.5 and Gemini 4 token efficiency",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("input", help="Input file path")
    parser.add_argument("-o", "--output", help="Output file path (default: stdout)")
    parser.add_argument("-m", "--model", default="opus-5.5", help="Model name (default: opus-5.5)")
    parser.add_argument("--provider", choices=["anthropic", "bedrock", "vertex"], help="Override API provider")
    parser.add_argument("--aws-profile", help="AWS profile name for Bedrock")
    parser.add_argument("--aws-region", default="us-east-1", help="AWS region for Bedrock (default: us-east-1)")
    parser.add_argument("--gcp-project", help="GCP project ID for Vertex AI")
    parser.add_argument("--gcp-location", default="global", help="GCP Vertex location (default: global)")
    parser.add_argument("--rounds", type=int, default=2, choices=[1, 2], help="Compression passes (default: 2)")
    parser.add_argument("--aggressive", action="store_true", help="Use aggressive mode (cuts domain background)")
    parser.add_argument("--keep-heading", action="append", default=[], help="Heading phrase to preserve intact (repeatable)")
    parser.add_argument("--validate", action="store_true", help="Run invariant-diff fidelity validation")
    parser.add_argument("--compare-models", action="store_true", help="Compare multiple models")
    parser.add_argument("--models", nargs="+", default=["opus-5.5", "sonnet-5.5", "haiku-5.5"],
                        help="Models to compare with --compare-models")
    parser.add_argument("--stats-only", action="store_true", help="Report exact token count only")
    args = parser.parse_args()

    text = Path(args.input).read_text()
    client = ProviderClient(args.provider, args.aws_profile, args.aws_region, args.gcp_project, args.gcp_location)
    skill_prompt = load_skill_instructions()

    if args.stats_only:
        mk = resolve_model(args.model)
        tok = client.count_tokens(text, mk)
        print(f"File:   {args.input}")
        print(f"Chars:  {len(text)}")
        print(f"Words:  {len(text.split())}")
        if tok is not None:
            print(f"Tokens ({mk}): {tok} ({len(text)/tok:.2f} chars/tok)")
        return

    if args.compare_models:
        orig_words = len(text.split())
        print(f"Original: {len(text)} chars, {orig_words} words\n")
        print(f"{'Model':<16} {'Words':>7} {'W Sav':>7} {'Tokens':>7} {'T Sav':>7} {'Time':>6}")
        print("-" * 58)
        for m in args.models:
            mk = resolve_model(m)
            t0 = time.time()
            comp = compress_text(client, text, mk, skill_prompt, args.rounds, args.aggressive, args.keep_heading)
            dt = time.time() - t0
            cw = len(comp.split())
            ws = (1 - cw / orig_words) * 100
            ot = client.count_tokens(text, mk)
            ct = client.count_tokens(comp, mk)
            if ot and ct:
                ts = (1 - ct / ot) * 100
                t_str, ts_str = f"{ct:>7}", f"{ts:>+6.1f}%"
            else:
                t_str, ts_str = "    n/a", "    n/a"
            print(f"{mk:<16} {cw:>7} {ws:>+6.1f}% {t_str} {ts_str} {dt:>5.1f}s")
        return

    mk = resolve_model(args.model)
    orig_tok = client.count_tokens(text, mk)
    t0 = time.time()
    compressed = compress_text(client, text, mk, skill_prompt, args.rounds, args.aggressive, args.keep_heading)
    elapsed = time.time() - t0
    comp_tok = client.count_tokens(compressed, mk)

    if orig_tok and comp_tok:
        sav = (1 - comp_tok / orig_tok) * 100
        stats_line = f"<!-- Compression: {orig_tok} → {comp_tok} tokens ({sav:+.1f}%, {mk}) -->"
    else:
        ow, cw = len(text.split()), len(compressed.split())
        sav = (1 - cw / ow) * 100
        stats_line = f"<!-- Compression: ~{ow} → ~{cw} words ({sav:+.1f}%, {mk}) -->"

    if args.output:
        Path(args.output).write_text(f"{compressed}\n\n{stats_line}\n")
        print(f"Written to {args.output} ({elapsed:.1f}s)")
        print(f"  {stats_line}")
    else:
        print(compressed)
        print(f"\n{stats_line}")

    if args.validate:
        print("\n--- Fidelity Audit ---")
        print(validate_fidelity(client, text, compressed, mk))


if __name__ == "__main__":
    main()
