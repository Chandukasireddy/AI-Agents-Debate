"""
Host Agent — Debate Moderator
=============================
Runs a 10-round debate between Maxwell Hype (Gemini) and Dr. Vera Doubt (Mistral).
After all rounds, the host reads the full transcript and delivers a verdict.

Host model  : MiniMax-Text-01  (fallback → OpenRouter mistral-medium-3)
Agent 1     : Gemini 2.5 Flash — Maxwell Hype
Agent 2     : mistralai/mistral-small-creative via OpenRouter — Dr. Vera Doubt

Outputs:
  • Terminal  — colour-coded, readable
  • debate_report.md — full Markdown report (same look, shareable)

Usage:  python host-agent.py
"""

import os
import re
import time
import requests
from datetime import datetime
from openai import OpenAI
from dotenv import load_dotenv
from colorama import init, Fore, Style

from agent1 import HypemanAgent
from agent2 import SkepticAgent

# ── colorama ──────────────────────────────────────────────────────────────────
init(autoreset=True)
RESET  = Style.RESET_ALL
BOLD   = Style.BRIGHT
DIM    = Style.DIM
YELLOW = Fore.YELLOW
CYAN   = Fore.CYAN
WHITE  = Fore.WHITE
GREEN  = Fore.GREEN
RED    = Fore.RED

# ── Config ────────────────────────────────────────────────────────────────────
load_dotenv()
GEMINI_KEY      = os.getenv("gemini_api_key", "")
OPENROUTER_KEY  = os.getenv("OpenRouter_API_KEY", "")
MINIMAX_KEY     = os.getenv("minimax_api_key", "")

TOTAL_ROUNDS    = 10
DEBATE_TOPIC    = "Earth is flat"       # ← change topic here
_TS             = datetime.now().strftime("%Y%m%d_%H%M%S")
REPORT_FILE     = f"debate_report_{_TS}.md"

SEP = "─" * 66


# ── Host Moderator (MiniMax → OpenRouter fallback) ────────────────────────────
class HostModerator:
    """
    Reads the full debate transcript and declares a winner.
    Tries MiniMax first; if that returns an auth error, falls back to OpenRouter.
    """

    VERDICT_SYSTEM = (
        "You are a strict, impartial debate judge. "
        "Read the full transcript and decide who won.\n\n"
        "Scoring criteria:\n"
        "  Logic       — consistent, on-topic, no self-contradictions\n"
        "  Evidence    — quality and plausibility of supporting claims\n"
        "  Composure   — did either debater get compromised or concede?\n\n"
        "Reply in this EXACT format, no extra text:\n"
        "WINNER: [Maxwell Hype | Dr. Vera Doubt]\n"
        "REASON: 2-3 sentences on why they won.\n"
        "COMPROMISED: Was the loser compromised (self-contradicted/conceded)? "
        "Yes/No + one sentence.\n"
        "SCORE: Maxwell X/10 | Vera Y/10"
    )

    def __init__(self, minimax_key: str, openrouter_key: str):
        self.minimax_key    = minimax_key
        self.openrouter_key = openrouter_key

    # MiniMax endpoint options to try in order
    MINIMAX_ENDPOINTS = [
        "https://api.minimax.chat/v1/text/chatcompletion_v2",
        "https://api.minimaxi.chat/v1/text/chatcompletion_v2",
    ]

    def _try_minimax(self, transcript: str, topic: str) -> str:
        """Call MiniMax native REST endpoint directly (not via OpenAI client)."""
        headers = {
            "Authorization": f"Bearer {self.minimax_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": "MiniMax-Text-01",
            "messages": [
                {"role": "system", "content": self.VERDICT_SYSTEM},
                {"role": "user",   "content": f'TOPIC: "{topic}"\n\nTRANSCRIPT:\n{transcript}'},
            ],
            "max_tokens": 400,
            "temperature": 0.4,
        }
        last_err = None
        for url in self.MINIMAX_ENDPOINTS:
            try:
                print(f"{DIM}  Connecting to MiniMax ({url.split('/')[2]})...{RESET}", end="\r")
                rsp = requests.post(url, headers=headers, json=payload, timeout=30)
                rsp.raise_for_status()
                data = rsp.json()
                return data["choices"][0]["message"]["content"].strip()
            except Exception as e:
                last_err = e
                continue
        raise RuntimeError(f"MiniMax unreachable: {last_err}")

    FALLBACK_MODELS = [
        "mistralai/mistral-small-creative",          # paid — already works (same as Agent 2)
        "mistralai/mistral-small-3.1-24b-instruct:free",
        "deepseek/deepseek-r1:free",
    ]

    def _try_openrouter(self, transcript: str, topic: str) -> str:
        client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=self.openrouter_key,
        )
        last_err = None
        for model in self.FALLBACK_MODELS:
            try:
                print(f"{DIM}  Trying host model: {model}...{RESET}", end="\r")
                rsp = client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "system", "content": self.VERDICT_SYSTEM},
                        {"role": "user",   "content": f'TOPIC: "{topic}"\n\nTRANSCRIPT:\n{transcript}'},
                    ],
                    max_tokens=400,
                    temperature=0.4,
                )
                text = rsp.choices[0].message.content.strip()
                text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
                print(f"{DIM}  Host verdict from: {model}         {RESET}")
                return text
            except Exception as e:
                last_err = e
                continue
        raise RuntimeError(f"All fallback models failed. Last error: {last_err}")

    def pick_winner(self, topic: str, transcript: str) -> tuple[str, str]:
        """Returns (verdict_text, provider_used)."""
        if self.minimax_key:
            try:
                result = self._try_minimax(transcript, topic)
                return result, "MiniMax"
            except Exception as e:
                print(f"{DIM}  MiniMax unavailable ({e.__class__.__name__}), switching to OpenRouter...{RESET}")

        try:
            result = self._try_openrouter(transcript, topic)
            return result, "OpenRouter / Mistral"
        except Exception as e:
            return f"[Verdict error: {e}]", "—"


# ── Display helpers ───────────────────────────────────────────────────────────
def print_banner(topic: str):
    print(f"\n{WHITE}{BOLD}{'═' * 66}")
    print(f"  🎙️  AI DEBATE ARENA")
    print(f"  TOPIC   : {topic}")
    print(f"  ROUNDS  : {TOTAL_ROUNDS}")
    print(f"  AGENTS  : 🚀 Maxwell Hype (Gemini 2.5 Flash)")
    print(f"            🔬 Dr. Vera Doubt (Mistral Small Creative)")
    print(f"  HOST    : MiniMax Moderator (+ OpenRouter fallback)")
    print(f"{'═' * 66}{RESET}\n")


def wrap(text: str, width: int = 68) -> str:
    import textwrap
    return textwrap.fill(text, width=width)


def print_turn(round_num: int, label: str, color: str, text: str):
    print(f"\n{DIM}{SEP}{RESET}")
    print(f"{color}{BOLD}[Round {round_num}]  {label}{RESET}")
    for line in wrap(text).splitlines():
        print(f"  {color}{line}{RESET}")


def print_verdict(verdict: str, provider: str):
    print(f"\n{WHITE}{BOLD}{'═' * 66}")
    print(f"  🏆  FINAL VERDICT  —  judged by {provider}")
    print(f"{'═' * 66}{RESET}")
    for line in verdict.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("WINNER"):
            print(f"  {GREEN}{BOLD}{line}{RESET}")
        elif line.startswith("SCORE"):
            print(f"  {YELLOW}{line}{RESET}")
        elif line.startswith("REASON") or line.startswith("COMPROMISED"):
            print(f"  {WHITE}{line}{RESET}")
        else:
            print(f"  {line}")
    print(f"{WHITE}{BOLD}{'═' * 66}{RESET}\n")


# ── Markdown report helpers ──────────────────────────────────────────────────
def md_banner(topic: str) -> str:
    return (
        f"# 🎙️ AI Debate Arena\n\n"
        f"| | |\n|---|---|\n"
        f"| **Topic** | {topic} |\n"
        f"| **Rounds** | {TOTAL_ROUNDS} |\n"
        f"| **Agent 1** | 🚀 Maxwell Hype — Gemini 2.5 Flash |\n"
        f"| **Agent 2** | 🔬 Dr. Vera Doubt — Mistral Small Creative |\n"
        f"| **Host** | MiniMax / OpenRouter Moderator |\n\n"
        f"---\n\n"
        f"## Debate Transcript\n"
    )


def md_turn(round_num: int, label: str, text: str) -> str:
    return (
        f"\n### Round {round_num} — {label}\n\n"
        f"> {text}\n"
    )


def md_verdict(verdict: str, provider: str) -> str:
    result = f"\n---\n\n## 🏆 Final Verdict\n\n*Judged by {provider}*\n\n"
    for line in verdict.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("WINNER"):
            result += f"### {line}\n\n"
        elif line.startswith("SCORE"):
            result += f"**{line}**\n\n"
        else:
            result += f"{line}\n\n"
    return result


# ── Main ──────────────────────────────────────────────────────────────────────
def run_debate():
    # Validate keys
    missing = [k for k, v in {
        "gemini_api_key": GEMINI_KEY,
        "OpenRouter_API_KEY": OPENROUTER_KEY,
    }.items() if not v]
    if missing:
        print(f"{RED}Missing .env keys: {', '.join(missing)}{RESET}")
        return

    print_banner(DEBATE_TOPIC)
    maxwell = HypemanAgent(GEMINI_KEY)
    vera    = SkepticAgent(OPENROUTER_KEY)
    host    = HostModerator(MINIMAX_KEY, OPENROUTER_KEY)

    seed = (
        f'Today\'s motion: "{DEBATE_TOPIC}". '
        "Maxwell, you argue in favour. Vera, you argue against. Begin."
    )
    current_argument = seed
    transcript_parts: list[str] = []
    md_lines: list[str] = [md_banner(DEBATE_TOPIC)]

    with open(REPORT_FILE, "w", encoding="utf-8") as md:

        def save(text: str):
            md.write(text)
            md.flush()

        save(md_lines[0])

        for rnd in range(1, TOTAL_ROUNDS + 1):
            print(f"\n{DIM}  ── Round {rnd} / {TOTAL_ROUNDS} ──{RESET}")

            # — Maxwell's turn —
            print(f"{DIM}  Maxwell thinking...{RESET}", end="\r")
            maxwell_reply = maxwell.respond(DEBATE_TOPIC, current_argument)
            print_turn(rnd, maxwell.label, YELLOW, maxwell_reply)
            entry = md_turn(rnd, maxwell.label, maxwell_reply)
            save(entry)
            transcript_parts.append(f"Round {rnd} | Maxwell Hype:\n{maxwell_reply}")
            current_argument = maxwell_reply

            # — Vera's turn —
            print(f"{DIM}  Vera thinking...   {RESET}", end="\r")
            vera_reply = vera.respond(DEBATE_TOPIC, current_argument)
            print_turn(rnd, vera.label, CYAN, vera_reply)
            entry = md_turn(rnd, vera.label, vera_reply)
            save(entry)
            transcript_parts.append(f"Round {rnd} | Dr. Vera Doubt:\n{vera_reply}")
            current_argument = vera_reply

            # Small pause — respects Gemini's free-tier RPM (auto-retry handles the rest)
            time.sleep(2)

        # — Host verdict —
        print(f"\n{DIM}  Host reading full debate and deciding winner...{RESET}")
        full_transcript = "\n\n".join(transcript_parts)
        verdict, provider = host.pick_winner(DEBATE_TOPIC, full_transcript)
        print_verdict(verdict, provider)
        save(md_verdict(verdict, provider))

    print(f"{DIM}  Full report saved → {REPORT_FILE}{RESET}\n")


if __name__ == "__main__":
    run_debate()
