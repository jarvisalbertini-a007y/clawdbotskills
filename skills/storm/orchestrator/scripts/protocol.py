"""
오케스트레이터 통신 프로토콜
쟈비스 ↔ 루프 간 JSONL 기반 메시징
"""
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Optional, List, Dict, Any
from datetime import datetime
import json


# ─── 이벤트 타입 ───

class InboxType(str, Enum):
    """쟈비스 → 루프"""
    START = "START"
    DECIDE = "DECIDE"
    ADD_TASK = "ADD_TASK"
    UPDATE_TASK = "UPDATE_TASK"
    CANCEL = "CANCEL"
    SHUTDOWN = "SHUTDOWN"


class OutboxType(str, Enum):
    """루프 → 쟈비스"""
    TASK_STARTED = "TASK_STARTED"
    TASK_DONE = "TASK_DONE"
    PROGRESS = "PROGRESS"
    NEED_DECISION = "NEED_DECISION"
    ERROR = "ERROR"
    ALL_DONE = "ALL_DONE"
    LOG = "LOG"


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    CANCELLED = "cancelled"
    BLOCKED = "blocked"  # 판단 대기


class WorkerType(str, Enum):
    SHELL = "shell"        # 단순 shell 명령
    OPENCODE = "opencode"  # opencode run
    CLAUDE = "claude"      # claude -p
    PYTHON = "python"      # python script


# ─── 데이터 모델 ───

@dataclass
class Task:
    id: str
    name: str
    worker: str = "shell"
    command: str = ""
    workdir: str = ""
    depends_on: List[str] = field(default_factory=list)
    status: str = TaskStatus.PENDING.value
    pid: Optional[int] = None
    result_summary: str = ""
    error: str = ""
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    # 확장 필드
    timeout: int = 300              # 워커 타임아웃 (초)
    retry: int = 0                  # 남은 재시도 횟수
    max_retry: int = 0             # 최대 재시도
    validate: Optional[str] = None  # 검증 명령 (shell), 성공=exit 0
    on_fail: str = "wake"           # 실패 시: wake(쟈비스 깨움), retry, skip

    def to_dict(self):
        return {k: v for k, v in asdict(self).items() if v is not None and v != "" and v != []}


@dataclass
class LoopManifest:
    id: str
    created: str
    status: str = "idle"  # idle, running, paused, done, error
    description: str = ""
    workdir: str = ""
    tasks: List[Task] = field(default_factory=list)
    config: Dict[str, Any] = field(default_factory=lambda: {
        "tick_interval": 5,
        "wake_on": ["NEED_DECISION", "ERROR", "ALL_DONE"],
        "max_concurrent_workers": 3,
    })

    def to_dict(self):
        d = asdict(self)
        d["tasks"] = [t.to_dict() if isinstance(t, Task) else t for t in self.tasks]
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "LoopManifest":
        tasks = [Task(**t) if isinstance(t, dict) else t for t in d.get("tasks", [])]
        config = d.get("config", {})
        return cls(
            id=d["id"],
            created=d["created"],
            status=d.get("status", "idle"),
            description=d.get("description", ""),
            workdir=d.get("workdir", ""),
            tasks=tasks,
            config=config,
        )


# ─── JSONL 메시지 ───

@dataclass
class Message:
    ts: str
    type: str
    data: Dict[str, Any] = field(default_factory=dict)

    def to_json(self) -> str:
        return json.dumps({"ts": self.ts, "type": self.type, **self.data}, ensure_ascii=False)

    @classmethod
    def from_json(cls, line: str) -> "Message":
        d = json.loads(line.strip())
        ts = d.pop("ts")
        typ = d.pop("type")
        return cls(ts=ts, type=typ, data=d)


def now_ts() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def make_msg(typ: str, **kwargs) -> Message:
    return Message(ts=now_ts(), type=typ, data=kwargs)
