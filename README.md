# Code Study Buddy 🤖

An AI agent built with **Google's Agent Development Kit (ADK)** that helps you debug and understand broken Python code — by actually *running* it, not guessing.

Give it a snippet or an error message, and it will:
1. **Run your code** in a sandboxed subprocess to capture the real output/traceback
2. **Search the web** when it needs current docs or an unfamiliar error explained
3. Explain *why* the code failed, in plain language
4. Offer a corrected version — and verify it actually runs before telling you it's fixed

Built as a demo for the [codewithailabs](https://youtube.com/@codewithailabs) YouTube channel.

---

## What's inside

| File | What it does |
|---|---|
| `code_study_buddy/agent.py` | The agent definition — two tools: `run_python_code` (code execution) and a `search_docs` sub-agent (Google Search) wrapped as an `AgentTool` |
| `code_study_buddy/__init__.py` | Makes the folder discoverable by ADK (`from . import agent`) |
| `code_study_buddy/.env.example` | Template for your API credentials — copy this to `.env` |
| `requirements.txt` | Python dependencies |
| `.gitignore` | Keeps your real `.env` and local cache folders out of git |

---

## Prerequisites

- **Python 3.10 or newer**
- A free **Google AI Studio API key** (no credit card, no GCP billing needed)
- Git (to clone the repo)

---

## Step-by-step setup

### 1. Clone the repo

```bash
git clone https://github.com/codewithailabs/code-study-buddy.git
cd code-study-buddy
```

### 2. Check your Python version

```bash
python --version
```

If that command isn't recognized on Windows, try:
```bash
py --version
```
You need 3.10+. If it's missing entirely, install it from [python.org/downloads](https://www.python.org/downloads/) — during install, make sure to check **"Add python.exe to PATH"**.

### 3. Install dependencies

```bash
pip install -r requirements.txt
```
(On Windows, if `pip` isn't recognized, use `py -m pip install -r requirements.txt` instead.)

### 4. Get a free Gemini API key

1. Go to [aistudio.google.com/apikey](https://aistudio.google.com/apikey)
2. Sign in with any Google account
3. Click **Create API key** — no billing setup required for the free tier
4. Copy the key (starts with `AIza...`)

### 5. Set up your `.env` file

Copy the example file into a real `.env`:

```bash
# macOS/Linux
cp code_study_buddy/.env.example code_study_buddy/.env

# Windows
copy code_study_buddy\.env.example code_study_buddy\.env
```

The example file defaults to **Vertex AI**. For the free AI Studio key, open `code_study_buddy/.env` and edit it so it looks like this:

```env
GOOGLE_GENAI_USE_VERTEXAI=FALSE
GOOGLE_API_KEY=your-actual-key-here
```

Make sure `GOOGLE_CLOUD_PROJECT` and `GOOGLE_CLOUD_LOCATION` lines are removed or commented out — those are only needed if you're using Vertex AI instead of the free AI Studio key.

> ⚠️ **Never commit your real `.env` file.** The `.gitignore` already excludes it, but double-check before pushing any changes of your own.

### 6. Run the agent

From the **parent folder** (`code-study-buddy/`, not the `code_study_buddy/` subfolder):

```bash
adk web
```

If `adk` isn't recognized as a command, use:
```bash
python -m google.adk.cli web
```

You should see:
```
ADK Web Server started
For local testing, access at http://127.0.0.1:8000
```

### 7. Open it and test

Open **http://127.0.0.1:8000** in your browser. Select `code_study_buddy` from the dropdown, then paste in a broken snippet, for example:

```python
def add_numbers(a, b):
    return a + b

result = add_numbers(5, "10")
print(result)
```

Watch the **Events** panel on the right — you'll see it call `run_python_code`, capture the real traceback, explain the bug, and verify a fix.

Try a second example to see the `search_docs` tool fire:

```python
import pandas as pd

df = pd.DataFrame({"a": [1, 2, 3]})
result = df.iloc[10]
print(result)
```

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `'python' is not recognized` | Use `py` instead, or add Python to your PATH |
| `'adk' is not recognized` | Use `python -m google.adk.cli web` instead |
| `DefaultCredentialsError` | Your `.env` still has `GOOGLE_GENAI_USE_VERTEXAI=TRUE` or a missing/blank `GOOGLE_API_KEY` — double check both lines |
| Agent not showing up in the dropdown | Your agent code must live inside a **subfolder** named exactly `code_study_buddy`, with an `__init__.py` containing `from . import agent`. Running `adk web` from *inside* that subfolder (instead of its parent) also won't work — always run it one level up. |
| `404 model not found` error | The `MODEL` name in `agent.py` may be outdated/deprecated. Check the error message — Google's API usually tells you the current recommended replacement model to swap in. |

---

## Notes on the code-execution tool

`run_python_code` runs code on your machine in a separate Python process with a 30-second timeout. That stops runaway snippets, but it is not a security sandbox. Only run it on code you trust — don't expose this agent to untrusted public input without adding real sandboxing first.

---

## Credits

Built as a step-by-step tutorial for **[codewithailabs](https://youtube.com/@codewithailabs)** — full video walkthrough linked in the channel.

Questions or issues? Drop a comment on the video or open a GitHub issue.
