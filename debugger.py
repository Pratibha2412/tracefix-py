import argparse
import ast
import difflib
import os
import shutil
import subprocess
import tempfile
from typing import TypedDict
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, END

load_dotenv()

llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite")

class DebugState(TypedDict):
    file_path: str
    code: str
    error: str
    fixed_code: str
    review_feedback: str
    status: str
    attempts: int
    max_attempts: int

def extract_text(content) -> str:
    if isinstance(content, list):
        text = "".join(
            part.get("text", "") if isinstance(part, dict) else str(part)
            for part in content
        )
    else:
        text = str(content)
    text = text.strip()
    if text.startswith("```"):
        lines = [line for line in text.splitlines() if not line.strip().startswith("```")]
        text = "\n".join(lines).strip()
    return text

def coder_agent(state: DebugState):
    print(f"Coder Agent: Fixing code (Attempt {state['attempts'] + 1}/{state['max_attempts']})...")
    prompt = f"""
    Fix the bugs and apply review feedback in this Python code.
    Return ONLY valid Python code with no markdown fences.

    Current Code:
    {state['code']}

    Previous Error:
    {state['error']}

    Reviewer Feedback:
    {state['review_feedback']}
    """
    response = llm.invoke(prompt)
    fixed = extract_text(response.content)
    return {
        "fixed_code": fixed,
        "attempts": state["attempts"] + 1,
    }

def tester_agent(state: DebugState):
    print("Tester Agent: Checking syntax and running tests...")
    code = state["fixed_code"]

    try:
        ast.parse(code)
    except SyntaxError as e:
        return {"status": "FAIL", "error": f"SyntaxError: {e}"}

    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tmp:
        tmp.write(code)
        tmp_path = tmp.name

    try:
        proc = subprocess.run(
            ["python", tmp_path],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if proc.returncode != 0:
            return {"status": "FAIL", "error": proc.stderr.strip() or proc.stdout.strip()}
        return {"status": "PASS", "error": ""}
    except subprocess.TimeoutExpired:
        return {"status": "FAIL", "error": "Execution timed out (possible infinite loop)."}
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

def reviewer_agent(state: DebugState):
    print("Reviewer Agent: Reviewing edge cases and clarity...")
    prompt = f"""
    Review this Python code briefly for edge cases, readability, and bugs.
    If it is solid, reply strictly with APPROVED.
    Otherwise reply with CHANGES_NEEDED: <short reason>.

    Code:
    {state['fixed_code']}
    """
    response = llm.invoke(prompt)
    feedback = extract_text(response.content)
    if feedback.startswith("APPROVED"):
        return {"status": "PASS", "review_feedback": ""}
    return {"status": "FAIL", "review_feedback": feedback}

def route_after_test(state: DebugState):
    if state["status"] == "FAIL":
        return END if state["attempts"] >= state["max_attempts"] else "coder"
    return "reviewer"

def route_after_review(state: DebugState):
    if state["status"] == "PASS":
        return END
    return "coder" if state["attempts"] < state["max_attempts"] else END

workflow = StateGraph(DebugState)
workflow.add_node("coder", coder_agent)
workflow.add_node("tester", tester_agent)
workflow.add_node("reviewer", reviewer_agent)

workflow.set_entry_point("coder")
workflow.add_edge("coder", "tester")
workflow.add_conditional_edges("tester", route_after_test)
workflow.add_conditional_edges("reviewer", route_after_review)

app = workflow.compile()

def main():
    parser = argparse.ArgumentParser(description="Multi-Agent Python Debugger")
    parser.add_argument("file", nargs="?", help="Path to Python file to debug")
    parser.add_argument("--apply", action="store_true", help="Backup and overwrite the target file")
    parser.add_argument("--max-attempts", type=int, default=3)
    args = parser.parse_args()

    if args.file:
        with open(args.file, "r", encoding="utf-8") as f:
            source_code = f.read()
        target_path = args.file
    else:
        target_path = ""
        source_code = "def divide(a, b):\n    return a / b\n\nprint(divide(10, 0))\n"

    result = app.invoke({
        "file_path": target_path,
        "code": source_code,
        "error": "Initial run / check requested",
        "fixed_code": "",
        "review_feedback": "",
        "status": "",
        "attempts": 0,
        "max_attempts": args.max_attempts,
    })

    print(f"\nSTATUS: {result['status']}")

    fixed_with_nl = result["fixed_code"].rstrip() + "\n"
    original_with_nl = source_code.rstrip() + "\n"

    diff = "".join(
        difflib.unified_diff(
            original_with_nl.splitlines(keepends=True),
            fixed_with_nl.splitlines(keepends=True),
            fromfile=args.file or "snippet.py",
            tofile=f"{args.file or 'snippet.py'} (fixed)",
        )
    )
    print("\nDIFF:\n")
    print(diff if diff else "No changes.")

    if args.file and args.apply and result["status"] == "PASS":
        backup_path = f"{args.file}.bak"
        shutil.copy2(args.file, backup_path)
        with open(args.file, "w", encoding="utf-8") as f:
            f.write(fixed_with_nl)
        print(f"\nSaved backup to {backup_path} and updated {args.file}.")

if __name__ == "__main__":
    main()