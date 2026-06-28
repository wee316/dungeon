# AI Dungeon Master

A text-adventure game narrated by an AI. Type any setting — a haunted lighthouse, a derelict spaceship, a noir detective case — and a Gemini-powered Dungeon Master spins an interactive story that responds to whatever you type.

<!-- drop a screenshot or gif here -->

## The idea (and the thing it taught me)

An LLM has **no memory between requests** — each API call is independent. So to keep a coherent story where the AI remembers the sword you picked up three rooms ago, the app stores the **entire conversation history** in the Flask session and sends all of it to the model on every single turn.

That's the core pattern of any stateful AI app: keep a running list of messages (player action → AI narration → player action → …) and pass the whole list each time. Watching the history grow turn by turn is the whole lesson.

## How it works

1. You pick a setting on the home page.
2. The app sends an opening prompt to Gemini with a **system instruction** that defines the Dungeon Master's personality and rules.
3. Each turn: your typed action is appended to the history, the full history is sent to `gemini-2.5-flash`, and the narration that comes back is displayed and saved.
4. "New adventure" clears the session and starts fresh.

## Requirements

- Python 3.9+
- A free Google Gemini API key from [aistudio.google.com](https://aistudio.google.com)
- `flask`, `google-genai`

```bash
python -m pip install -r requirements.txt
```

## Setup — your API key (important)

The app reads your key from an environment variable. **Never put the key in the code or commit it to GitHub** — a leaked key gets abused fast.

**Windows (PowerShell):**
```powershell
[Environment]::SetEnvironmentVariable("GEMINI_API_KEY", "your-key-here", "User")
```
Then close and reopen your terminal/editor so the variable loads.

**macOS / Linux:**
```bash
export GEMINI_API_KEY="your-key-here"
```
(add it to your shell profile to make it permanent)

Verify it's set:
```bash
# Windows PowerShell
echo $env:GEMINI_API_KEY
# macOS / Linux
echo $GEMINI_API_KEY
```

The `google-genai` client picks up `GEMINI_API_KEY` automatically — the key never appears anywhere in the source.

## Running

```bash
python app.py
```

Then open `http://127.0.0.1:5000`.

## Notes

- Uses `gemini-2.5-flash`, which is on Google's free tier (roughly 1,500 requests/day as of 2026 — plenty for playing). If you hit a rate limit, wait a moment and retry.
- Free-tier prompts may be used by Google to improve their models, so don't type anything private into your adventures.
- The DM's behavior (tone, length, rules) is set by `DM_INSTRUCTION` in `app.py` — tweak it to change the storytelling style.

## Possible next steps

- Stream the narration so it appears word-by-word instead of all at once
- Add an inventory or character sheet the DM must respect
- Let the player save and resume adventures (would need a database)
- Deploy it — remember to set `GEMINI_API_KEY` and `FLASK_SECRET` as environment variables on the host, not in the code
