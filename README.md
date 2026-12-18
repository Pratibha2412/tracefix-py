# Auto-Debugger (Multi-Agent Python Debugger)

A multi-agent CLI debugging tool built with [LangGraph](https://github.com/langchain-ai/langgraph) and Google Gemini models.

## Architecture
- **Coder Agent:** Generates fixes using errors and reviewer feedback.
- **Tester Agent:** Validates syntax via `ast.parse` and executes the script in a temporary file with a timeout.
- **Reviewer Agent:** Checks edge cases and code clarity before marking `PASS`.

## Setup
1. Create and activate a virtual environment:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1