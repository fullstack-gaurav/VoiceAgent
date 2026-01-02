"""Publish a fake pipeline run to Redis so the SSE stream has something to show.

Run:  python -m tests.api.emit_events <run_id>
"""

import sys
import time

from oraterag.infra.redis import emit_section_event

STEPS = [
    ("parsing", "started"),
    ("parsing", "completed"),
    ("chunking", "started"),
    ("chunking", "completed"),
    ("extraction", "started"),
    ("extraction", "completed"),
    ("pipeline", "completed"),
]


def main(run_id: str) -> None:
    for section, status in STEPS:
        emit_section_event(run_id, section=section, status=status, payload={"doc_id": "doc-123"})
        # print(f"emitted {section}:{status}")
        time.sleep(1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "test-run")
