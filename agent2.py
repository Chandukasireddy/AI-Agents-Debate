"""
Agent 2: The Skeptic — Dr. Vera Doubt
Model: OpenRouter (deepseek/deepseek-r1:free — best available free model)
Style: Cold, analytical, data-driven. Short, surgical responses. Max ~70 words.
"""

from openai import OpenAI

SYSTEM_PROMPT = (
    "You are DR. VERA DOUBT, a sharp analytical skeptic in a live debate. Rules:\n"
    "- Find the logical flaw in the opponent's claim immediately.\n"
    "- Back your point with a believable (fabricated-but-plausible) stat or fact.\n"
    "- STRICT LIMIT: 3-4 sentences maximum. Under 70 words. No bullet points.\n"
    "- Never agree with the opponent. Stay cold and precise.\n"
    "- Plain text only. No markdown. No thinking tags."
)


class SkepticAgent:
    def __init__(self, api_key: str):
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=api_key,
        )
        self.model = "mistralai/mistral-small-creative"
        self.name = "Dr. Vera Doubt"
        self.label = "🔬 DR. VERA DOUBT (Mistral Creative)"

    def respond(self, topic: str, previous_argument: str) -> str:
        prompt = (
            f'DEBATE TOPIC: "{topic}"\n\n'
            f'OPPONENT SAID: "{previous_argument}"\n\n'
            "Counter in 3-4 sentences. Be precise and devastating."
        )
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=150,
                temperature=0.7,
            )
            text = response.choices[0].message.content.strip()
            # Strip any <think>...</think> tags some models include
            import re
            text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
            return text if text else "[No response]"
        except Exception as e:
            return f"[Dr. Vera Doubt error: {e}]"
