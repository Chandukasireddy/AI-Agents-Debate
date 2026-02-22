"""
Agent 1: The Hype-man — Maxwell Hype
Model: Google Gemini 2.5 Flash
Style: Radical optimist. Short, punchy. Retries gracefully on rate-limit (429).
"""

import time
import re
import google.generativeai as genai

SYSTEM_PROMPT = (
    "You are MAXWELL HYPE, a radical optimist debater. Rules:\n"
    "- Every claim is groundbreaking and world-changing.\n"
    "- Directly counter the opponent's last point and flip it positive.\n"
    "- Use short, punchy sentences. No fluff.\n"
    "- STRICT LIMIT: 3-4 sentences maximum. Under 70 words. No bullet points.\n"
    "- Never concede or agree with the opponent.\n"
    "- Plain text only. No markdown."
)


class HypemanAgent:
    def __init__(self, api_key: str):
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(
            model_name="gemini-2.5-flash",
            system_instruction=SYSTEM_PROMPT,
        )
        self.name = "Maxwell Hype"
        self.label = "🚀 MAXWELL HYPE (Gemini 2.5 Flash)"

    def respond(self, topic: str, previous_argument: str, retries: int = 3) -> str:
        prompt = (
            f'DEBATE TOPIC: "{topic}"\n\n'
            f'OPPONENT SAID: "{previous_argument}"\n\n'
            "Fire back in 3-4 sentences. Be bold and direct."
        )
        for attempt in range(retries):
            try:
                response = self.model.generate_content(prompt)
                return response.text.strip()
            except Exception as e:
                err = str(e)
                # Extract retry_delay seconds from the error message if present
                match = re.search(r"retry_delay\s*\{\s*seconds:\s*(\d+)", err)
                wait = int(match.group(1)) + 2 if match else 15
                if "429" in err and attempt < retries - 1:
                    print(f"\n  ⏳ Gemini rate limit — waiting {wait}s before retry...")
                    time.sleep(wait)
                else:
                    return f"[Maxwell Hype error: {e}]"
        return "[Maxwell Hype: max retries reached]"
