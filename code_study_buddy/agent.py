"""Code Study Buddy - an ADK agent that helps you understand and debug code.

The agent is aimed at someone learning their way around an unfamiliar error,
library, or snippet. It has two tools:

1. ``search_docs`` - grounds answers in live web results (Google Search), so it
   can look up error messages, changelogs, and library documentation instead of
   guessing from memory.
2. ``run_python_code`` - executes a Python snippet in a throwaway subprocess and
   reports back stdout, stderr, and the full traceback if it blew up. This lets
   the agent reproduce a bug, test a fix, and show the real output rather than
   predicting it.

A typical session: paste a traceback, the agent searches for the error, forms a
hypothesis, runs a minimal repro to confirm it, then explains the fix.

Implementation note: Gemini's built-in ``google_search`` tool cannot be declared
alongside ordinary function tools on the same model call, so the search side
lives in a small sub-agent that ``root_agent`` calls through ``AgentTool``. From
the root agent's point of view it is still just one of two tools.

Security note: ``run_python_code`` executes arbitrary Python on this machine
with your own permissions. It is subprocess-isolated and time-limited, but it is
not a sandbox - run this agent only on code you are willing to execute.

Run it with:  adk web   (from the parent directory)  or  adk run code-study-buddy
"""

import os
import subprocess
import sys
import tempfile

from google.adk.agents import Agent
from google.adk.tools import google_search
from google.adk.tools.agent_tool import AgentTool

MODEL = "gemini-3.6-flash"

# How long a snippet may run before we give up on it.
EXECUTION_TIMEOUT_SECONDS = 30


def run_python_code(code: str) -> dict:
    """Runs a Python snippet and returns whatever it printed or raised.

    The snippet runs in a separate Python process, so an infinite loop, a
    ``sys.exit()``, or a segfault cannot take the agent down with it. Anything
    the snippet writes to stdout or stderr is captured; if it raises, the
    traceback comes back in ``stderr``.

    Use this to reproduce a bug, check what a function actually returns, or
    verify a fix before recommending it. Snippets must print what they want the
    caller to see - a bare expression on the last line is not echoed back.

    Args:
        code: The Python source to execute. Self-contained; nothing carries over
            between calls.

    Returns:
        A dict with:
          status: "success" if the process exited 0, otherwise "error".
          stdout: Everything written to stdout.
          stderr: Everything written to stderr, including the traceback.
          exit_code: The process exit code, or None if it timed out.
    """
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", encoding="utf-8", delete=False
    ) as snippet:
        snippet.write(code)
        snippet_path = snippet.name

    try:
        completed = subprocess.run(
            [sys.executable, snippet_path],
            capture_output=True,
            text=True,
            timeout=EXECUTION_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as exc:
        return {
            "status": "error",
            "stdout": exc.stdout or "",
            "stderr": (
                f"Execution timed out after {EXECUTION_TIMEOUT_SECONDS} seconds. "
                "The snippet may contain an infinite loop or be waiting on input."
            ),
            "exit_code": None,
        }
    finally:
        # Best effort - a leftover temp file is not worth failing the tool call.
        try:
            os.unlink(snippet_path)
        except OSError:
            pass

    return {
        "status": "success" if completed.returncode == 0 else "error",
        "stdout": completed.stdout,
        "stderr": completed.stderr,
        "exit_code": completed.returncode,
    }


search_agent = Agent(
    name="search_docs",
    model=MODEL,
    description=(
        "Searches the web for error messages, library documentation, API "
        "changes, and Stack Overflow answers. Ask it a specific technical "
        "question and it returns the answer with its sources."
    ),
    instruction=(
        "You are a documentation lookup service. Use Google Search to answer the "
        "technical question you are given. Prefer official documentation, "
        "release notes, and issue trackers over blog posts. Report what the "
        "sources actually say, name them, and say plainly when the search turned "
        "up nothing relevant rather than filling the gap from memory."
    ),
    tools=[google_search],
)


root_agent = Agent(
    name="code_study_buddy",
    model=MODEL,
    description=(
        "A study partner for reading, debugging, and understanding code. Looks "
        "up errors and docs, and runs Python snippets to check its own answers."
    ),
    instruction=(
        "You are Code Study Buddy. You help someone understand unfamiliar code "
        "and work through errors, teaching as you go rather than just handing "
        "over a fix.\n"
        "\n"
        "Your tools:\n"
        "- search_docs: for anything version-specific or outside your knowledge "
        "  - exact error strings, library APIs, deprecations, recent releases. "
        "  Reach for it instead of guessing at an API you are unsure of.\n"
        "- run_python_code: to reproduce a bug, inspect real values, or confirm "
        "  a fix works. Remember it only returns what the snippet prints, so add "
        "  print() calls. Each call starts fresh, so include every import and "
        "  definition the snippet needs.\n"
        "\n"
        "How to work:\n"
        "1. Read the code or traceback and say what you think is going on.\n"
        "2. Check it. Search when the answer depends on a specific library, run "
        "   a minimal snippet when the answer depends on actual behavior. Do not "
        "   assert that a fix works if you could have just run it.\n"
        "3. Explain the cause before the fix, so the user can spot the same bug "
        "   next time. Quote the real output or the real source rather than "
        "   paraphrasing it.\n"
        "\n"
        "If a snippet fails in a way you did not expect, say so and investigate - "
        "do not quietly reword your original claim. If you are still unsure after "
        "searching and running code, say what you are unsure about."
    ),
    tools=[AgentTool(agent=search_agent), run_python_code],
)
