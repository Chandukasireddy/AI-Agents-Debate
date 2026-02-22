# 🎙️ AI Agents Debate Arena

An autonomous multi-agent debate system where two AI agents powered by **different LLMs** argue a topic for 10 rounds — then an impartial AI host reads the full transcript and declares a winner.

---

## 🧠 How It Works

```
HOST sets topic
     ↓
🚀 Agent 1 (Maxwell Hype)   ←─────────────────────┐
     ↓ argument                                    │
🔬 Agent 2 (Dr. Vera Doubt)                        │
     ↓ counter-argument                            │
     └──────── repeat for 10 rounds ───────────────┘
                    ↓
🎙️ Host reads full transcript → declares WINNER
```

Each round, Agent 1 fires an argument, Agent 2 counters it, and the output of each turn becomes the input to the next. After 10 complete exchanges, the host analyses the entire transcript and delivers a structured verdict.

---

## 🤖 Agents

| Role | Name | Persona | Model |
|---|---|---|---|
| Agent 1 | 🚀 **Maxwell Hype** | Radical optimist — every claim is groundbreaking | **Gemini 2.5 Flash** (Google AI Studio) |
| Agent 2 | 🔬 **Dr. Vera Doubt** | Cold analytical skeptic — dismantles with data | **mistral-small-creative** (OpenRouter) |
| Host/Judge | 🎙️ **The Moderator** | Impartial judge — reads all 10 rounds | **MiniMax-Text-01** → fallback OpenRouter |

---

## 🗂️ Project Structure

```
AI-Agents-Debate/
├── agent1.py          # Maxwell Hype — Gemini 2.5 Flash agent
├── agent2.py          # Dr. Vera Doubt — OpenRouter/Mistral agent
├── agent3.py          # (retired — placeholder comment only)
├── host-agent.py      # Orchestrator + MiniMax judge + report writer
├── requirements.txt   # Python dependencies
├── .env               # API keys (never commit this!)
├── .gitignore
└── debate_report_YYYYMMDD_HHMMSS.md   # Auto-generated per run
```

---

## ⚙️ Setup

### 1. Clone & activate environment

```bash
git clone <repo-url>
cd AI-Agents-Debate
conda activate genai   # or any Python 3.10+ environment
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

**Dependencies:**
```
google-generativeai   # Gemini (Agent 1)
openai                # OpenRouter + MiniMax (Agent 2 & Host)
python-dotenv         # .env loader
colorama              # Coloured terminal output
requests              # MiniMax native REST API
```

### 3. Configure API keys

Create a `.env` file in the project root:

```ini
gemini_api_key=your_google_ai_studio_key
OpenRouter_API_KEY=your_openrouter_key
minimax_api_key=your_minimax_key
```

| Key | Where to get it |
|---|---|
| `gemini_api_key` | [Google AI Studio](https://aistudio.google.com/app/apikey) — free tier available |
| `OpenRouter_API_KEY` | [OpenRouter.ai](https://openrouter.ai/keys) — `mistral-small-creative` is a paid model |
| `minimax_api_key` | [MiniMax Platform](https://www.minimaxi.com/) |

---

## 🚀 Running a Debate

### Set the topic

Open `host-agent.py` and change line 45:

```python
DEBATE_TOPIC = "Earth is flat"   # ← change this to anything
```

### Run

```bash
python host-agent.py
```

### Output

**Terminal** — colour-coded live output:
- 🟡 Yellow = Maxwell Hype (Gemini)
- 🔵 Cyan = Dr. Vera Doubt (Mistral)
- 🟢 Green = Winner declaration

**Markdown report** — saved automatically as:
```
debate_report_20260222_152816.md
```
A new timestamped file is created for every run — no overwriting.

---

## 📄 Sample Verdict Output

```
══════════════════════════════════════════════════════════════════
  🏆  FINAL VERDICT  —  judged by MiniMax
══════════════════════════════════════════════════════════════════
  WINNER: Dr. Vera Doubt
  REASON: Vera systematically dismantled Maxwell's claims with
  empirical evidence, maintaining rigorous consistency throughout.
  COMPROMISED: Yes — Maxwell's arguments devolved into circular
  jargon-laced handwaving with zero testable mechanisms.
  SCORE: Maxwell 2/10 | Vera 10/10
══════════════════════════════════════════════════════════════════
```

---

## 🔧 Configuration Reference

All key settings are at the top of `host-agent.py`:

| Variable | Default | Description |
|---|---|---|
| `DEBATE_TOPIC` | `"Earth is flat"` | The motion being debated |
| `TOTAL_ROUNDS` | `10` | Number of full exchanges |
| `REPORT_FILE` | `debate_report_{timestamp}.md` | Output file name |

---

## ⚠️ API Limits & Notes

### Gemini 2.5 Flash (Agent 1)
- **Free tier**: 5 requests/min, 20 requests/day
- The agent has **automatic retry logic** — it reads the `retry_delay` from the 429 error and waits the exact number of seconds before retrying (up to 3 attempts)
- To increase limits, add billing to your Google AI Studio account or switch to `gemini-2.0-flash` (15 RPM free)

### MiniMax Host
- Uses the native REST endpoint `/v1/text/chatcompletion_v2` directly (not the OpenAI-compatible wrapper)
- Tries both China (`api.minimax.chat`) and International (`api.minimaxi.chat`) endpoints automatically
- If MiniMax is unavailable, **automatically falls back** to OpenRouter (`mistral-small-creative`)

### OpenRouter (Agent 2 + fallback)
- `mistral-small-creative` is a paid model — cost is very low per debate
- Free fallback models (`deepseek-r1`, `mistral-small-3.1-24b:free`) are tried if needed

---

## 🏗️ Architecture Deep Dive

### `agent1.py` — HypemanAgent
```python
class HypemanAgent:
    model = "gemini-2.5-flash"      # Google Generative AI SDK
    max_words ≈ 70                  # Enforced via system prompt
    retry_on_429 = True             # Reads retry_delay from error
```

### `agent2.py` — SkepticAgent
```python
class SkepticAgent:
    model = "mistralai/mistral-small-creative"   # via OpenRouter
    max_tokens = 150                              # Hard API limit
    strips <think> tags = True                   # Clean output
```

### `host-agent.py` — HostModerator + Loop
```python
# Orchestration loop
for round in range(1, TOTAL_ROUNDS + 1):
    maxwell_reply = agent1.respond(topic, current_argument)
    vera_reply    = agent2.respond(topic, maxwell_reply)
    current_argument = vera_reply

# Verdict (after all rounds)
verdict = host.pick_winner(topic, full_transcript)
```

The host passes the **entire transcript** (all 10 rounds concatenated) in a single API call to MiniMax, which analyses the full debate arc before deciding.

---

## 🧩 Extending the System

### Add a new agent
1. Create `agent4.py` following the `HypemanAgent` / `SkepticAgent` pattern
2. Add it to the `agents` list in `host-agent.py`
3. The round-robin loop handles any number of agents automatically

### Change the judge model
In `host-agent.py`, edit `FALLBACK_MODELS`:
```python
FALLBACK_MODELS = [
    "mistralai/mistral-small-creative",
    "deepseek/deepseek-r1:free",
]
```

### Use a different Gemini model
In `agent1.py`, line 24:
```python
model_name="gemini-2.0-flash"    # higher free quota (15 RPM)
```

---

## 📝 License

MIT — feel free to fork, remix, and deploy your own debate arena.
