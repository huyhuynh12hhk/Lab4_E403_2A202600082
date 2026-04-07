"""
Structured run logger — writes each agent turn as a JSONL record.

Output: logs/runs.jsonl
Each line = one complete agent turn, ready for analysis or fine-tuning export.
"""

import json
import os
import time
import uuid
from datetime import datetime
from pathlib import Path

LOGS_DIR = Path(__file__).parent.parent.parent / "logs"
RUNS_FILE = LOGS_DIR / "runs.jsonl"


def _ensure_dir() -> None:
    LOGS_DIR.mkdir(exist_ok=True)


def log_run(
    *,
    prompt: str,
    response: str,
    tool_calls: list[str],          # e.g. ["search_flights", "search_hotels"]
    raw_console_log: str,           # the captured stdout from agent_node
    latency_ms: int,
    test_case_id: int | None = None,
    rating: int | None = None,      # 1=good, 0=bad — fill in after review
    notes: str = "",
) -> str:
    """Append one run record to logs/runs.jsonl. Returns the run_id."""
    _ensure_dir()
    run_id = str(uuid.uuid4())[:8]

    record = {
        "run_id": run_id,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "test_case_id": test_case_id,
        # ── core conversation ──────────────────────────────────────────────
        "prompt": prompt,
        "response": response,
        # ── tool usage ────────────────────────────────────────────────────
        "tool_calls": tool_calls,
        "tool_call_count": len(tool_calls),
        "used_tools": len(tool_calls) > 0,
        "raw_log": raw_console_log,
        # ── performance ───────────────────────────────────────────────────
        "latency_ms": latency_ms,
        # ── quality signals (fill in post-review) ─────────────────────────
        "rating": rating,           # 1 = good, 0 = bad, None = not reviewed
        "notes": notes,
    }

    with open(RUNS_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

    return run_id


def parse_tool_calls(raw_log: str) -> list[str]:
    """Extract tool names from the captured stdout log."""
    tools = []
    for line in raw_log.splitlines():
        if line.startswith("Gọi tool:"):
            # e.g. "Gọi tool: search_flights({'origin': ...})"
            name = line.split("Gọi tool:")[1].strip().split("(")[0]
            tools.append(name)
    return tools


def export_finetune_jsonl(output_path: str = "logs/finetune_export.jsonl") -> int:
    """
    Export rated runs (rating=1) as OpenAI fine-tuning JSONL.
    Format: {"messages": [{"role": "user", ...}, {"role": "assistant", ...}]}
    Returns number of records exported.
    """
    _ensure_dir()
    if not RUNS_FILE.exists():
        print("No runs logged yet.")
        return 0

    count = 0
    with open(RUNS_FILE, encoding="utf-8") as src, \
         open(output_path, "w", encoding="utf-8") as dst:
        for line in src:
            record = json.loads(line)
            if record.get("rating") == 1:
                ft_record = {
                    "messages": [
                        {"role": "user",      "content": record["prompt"]},
                        {"role": "assistant", "content": record["response"]},
                    ]
                }
                dst.write(json.dumps(ft_record, ensure_ascii=False) + "\n")
                count += 1

    print(f"Exported {count} fine-tuning records → {output_path}")
    return count
