import sys
import json
import os
import time
from io import StringIO
from contextlib import redirect_stdout
from datetime import datetime

# Add src/agent to path so bare 'from tools import ...' in agent.py resolves correctly
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src", "agent"))
from agent import graph  # only imports the compiled graph; __main__ chat loop does NOT run
from logger import log_run, parse_tool_calls

TESTS_JSON = os.path.join(os.path.dirname(__file__), "tests", "test_cases.json")
OUTPUT_MD  = os.path.join(os.path.dirname(__file__), "test_results.md")


def run_one(prompt: str) -> tuple[str, str, int]:
    """Run one test case. Returns (captured_tool_logs, final_response, latency_ms)."""
    buf = StringIO()
    t0 = time.monotonic()
    with redirect_stdout(buf):
        result = graph.invoke({"messages": [("human", prompt)]})
    latency_ms = int((time.monotonic() - t0) * 1000)
    logs = buf.getvalue().strip()
    response = result["messages"][-1].content
    return logs, response, latency_ms


def main() -> None:
    with open(TESTS_JSON, encoding="utf-8") as f:
        cases = json.load(f)

    lines = [
        "# Test Results – TravelBuddy Agent",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
    ]

    for case in cases:
        print(f"Running Test {case['id']}: {case['name']} ...", flush=True)
        logs, response, latency_ms = run_one(case["prompt"])
        run_id = log_run(
            prompt=case["prompt"],
            response=response,
            tool_calls=parse_tool_calls(logs),
            raw_console_log=logs,
            latency_ms=latency_ms,
            test_case_id=case["id"],
        )
        print(f"  → logged as run_id={run_id} ({latency_ms}ms)", flush=True)

        lines += [
            "---",
            f"## Test {case['id']} – {case['name']}",
            f"**User:** {case['prompt']}",
            f"**Expected behavior:** {case['expected']}",
            "",
            "**Console log (tool calls):**",
            "```",
            logs if logs else "(no tool calls – direct answer)",
            "```",
            "",
            "**Agent response:**",
            f"> {response}",
            "",
        ]

    with open(OUTPUT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"\nDone. Results saved to: {OUTPUT_MD}")


if __name__ == "__main__":
    main()
