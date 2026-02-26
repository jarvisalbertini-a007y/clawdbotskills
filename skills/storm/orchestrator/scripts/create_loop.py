#!/usr/bin/env python3
"""
루프 생성 헬퍼 — 쟈비스가 호출
manifest.json + 디렉토리 구조 생성 후 루프 프로세스 시작
"""
import json
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))
from protocol import LoopManifest, Task, InboxType, now_ts, make_msg


def create_loop(
    loop_id: str,
    description: str,
    tasks: list[dict],
    workdir: str = "",
    config: dict = None,
) -> Path:
    """
    루프 디렉토리 생성 + manifest 작성

    Args:
        loop_id: 루프 ID (예: loop-us-pipeline-20260226)
        description: 설명
        tasks: [{"id": "t001", "name": "...", "worker": "shell", "command": "..."}]
        workdir: 기본 작업 디렉토리
        config: 루프 설정 (tick_interval, max_concurrent_workers 등)

    Returns:
        생성된 루프 디렉토리 경로
    """
    loops_dir = Path.home() / "clawd" / "loops"
    loop_dir = loops_dir / loop_id
    loop_dir.mkdir(parents=True, exist_ok=True)
    (loop_dir / "workers").mkdir(exist_ok=True)

    task_objs = []
    for t in tasks:
        task = Task(
            id=t["id"],
            name=t["name"],
            worker=t.get("worker", "shell"),
            command=t.get("command", ""),
            workdir=t.get("workdir", workdir),
            depends_on=t.get("depends_on", []),
        )
        task_objs.append(task)

    manifest = LoopManifest(
        id=loop_id,
        created=now_ts(),
        description=description,
        workdir=workdir,
        tasks=task_objs,
        config=config or {
            "tick_interval": 5,
            "wake_on": ["NEED_DECISION", "ERROR", "ALL_DONE"],
            "max_concurrent_workers": 3,
        },
    )

    manifest_path = loop_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest.to_dict(), ensure_ascii=False, indent=2))

    # inbox에 START 메시지
    inbox_path = loop_dir / "inbox.jsonl"
    start_msg = make_msg(InboxType.START.value)
    inbox_path.write_text(start_msg.to_json() + "\n")

    # context.md 초기화
    context_path = loop_dir / "context.md"
    context_path.write_text(f"# {loop_id}\n{description}\nCreated: {now_ts()}\n\n")

    print(f"✅ Loop created: {loop_dir}")
    print(f"   Tasks: {len(task_objs)}")
    print(f"   Start: python3 ~/clawd/orchestrator/loop.py {loop_dir}")

    return loop_dir


if __name__ == "__main__":
    # CLI 사용 예시
    if len(sys.argv) > 1 and sys.argv[1] == "--example":
        create_loop(
            loop_id="loop-test-001",
            description="테스트 루프",
            tasks=[
                {"id": "t001", "name": "Hello", "worker": "shell", "command": "echo hello && sleep 2 && echo done"},
                {"id": "t002", "name": "World", "worker": "shell", "command": "echo world", "depends_on": ["t001"]},
            ],
        )
