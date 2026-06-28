"""
AI Dungeon Master — a text adventure narrated by Gemini.

The key idea: an LLM has no memory between requests. So to keep a coherent
story, this app stores the entire conversation history in the Flask session and
sends all of it to the model on every turn. Each turn appends the player's
action and the model's narration to that history.

The API key is read automatically from the GEMINI_API_KEY environment variable
by genai.Client() — it is never written in this file or committed to the repo.
"""

import os
from flask import Flask, render_template, session, request, redirect, url_for
from google import genai
from google.genai import types

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET", "dev-secret-change-me")

MODEL = "gemini-2.5-flash"

# The system instruction defines the Dungeon Master's personality and rules.
# It is sent on every request via config, separate from the chat history.
DM_INSTRUCTION = (
    "You are a Dungeon Master running an interactive text adventure. "
    "Narrate vividly but concisely — 2 to 4 short paragraphs per turn, never more. "
    "Second person ('You see...'). End most turns by inviting the player to act, "
    "but never list explicit multiple-choice options — let them type freely. "
    "Honor the player's choices and keep the world internally consistent with "
    "everything established earlier in the adventure. Keep it PG-13. "
    "If the player tries something impossible or absurd, respond with in-world "
    "consequences rather than breaking character."
)


def get_client():
    """Create a Gemini client. Reads GEMINI_API_KEY from the environment."""
    # genai.Client() auto-detects GEMINI_API_KEY (or GOOGLE_API_KEY).
    return genai.Client()


def history_to_contents(history):
    """Convert our stored history into the SDK's Content format.

    history is a list of {"role": "user"|"model", "text": "..."} dicts.
    The SDK expects roles "user" and "model".
    """
    return [
        types.Content(role=turn["role"], parts=[types.Part(text=turn["text"])])
        for turn in history
    ]


def ask_dm(history):
    """Send the full history to Gemini and return the DM's narration text."""
    client = get_client()
    response = client.models.generate_content(
        model=MODEL,
        contents=history_to_contents(history),
        config=types.GenerateContentConfig(
            system_instruction=DM_INSTRUCTION,
            temperature=1.0,  # higher = more creative storytelling
            max_output_tokens=600,
        ),
    )
    return response.text


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/start", methods=["POST"])
def start():
    """Begin a new adventure from the chosen setting."""
    setting = request.form.get("setting", "").strip()
    if not setting:
        setting = "a mysterious adventure of your choosing"

    # The opening user message tells the DM the setting and asks it to begin.
    opening = (
        f"Begin a new text adventure set in: {setting}. "
        "Describe the opening scene and where I find myself."
    )
    history = [{"role": "user", "text": opening}]

    try:
        narration = ask_dm(history)
    except Exception as e:
        return render_template("error.html", message=str(e))

    history.append({"role": "model", "text": narration})
    session["history"] = history
    session["setting"] = setting
    return redirect(url_for("play"))


@app.route("/play", methods=["GET", "POST"])
def play():
    history = session.get("history")
    if not history:
        return redirect(url_for("home"))

    if request.method == "POST":
        action = request.form.get("action", "").strip()
        if action:
            history.append({"role": "user", "text": action})
            try:
                narration = ask_dm(history)
            except Exception as e:
                return render_template("error.html", message=str(e))
            history.append({"role": "model", "text": narration})
            session["history"] = history
        return redirect(url_for("play"))

    # Build a display-friendly transcript (skip the very first hidden setup
    # message, which is the behind-the-scenes "begin an adventure set in...").
    transcript = []
    for i, turn in enumerate(history):
        if i == 0:
            continue  # hide the setup prompt
        transcript.append(turn)

    return render_template(
        "play.html",
        transcript=transcript,
        setting=session.get("setting", "your adventure"),
    )


@app.route("/new")
def new():
    session.clear()
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(debug=True)
