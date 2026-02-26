"""
OpenClaw 브릿지 — 루프 ↔ 쟈비스 연결
"""
import subprocess
import json
from pathlib import Path
from typing import Optional, List
from protocol import Message, OutboxType, make_msg, now_ts


class OpenClawBridge:
    """루프가 쟈비스를 깨우고 메시지를 교환하는 브릿지"""

    def __init__(self, loop_dir: Path, wake_events: Optional[List[str]] = None):
        self.loop_dir = loop_dir
        self.inbox_path = loop_dir / "inbox.jsonl"
        self.outbox_path = loop_dir / "outbox.jsonl"
        self.context_path = loop_dir / "context.md"
        self.wake_events = wake_events or [
            OutboxType.NEED_DECISION.value,
            OutboxType.ERROR.value,
            OutboxType.ALL_DONE.value,
        ]
        self._inbox_offset = 0  # 마지막으로 읽은 위치

        # 파일 초기화
        for p in [self.inbox_path, self.outbox_path]:
            if not p.exists():
                p.touch()
        if not self.context_path.exists():
            self.context_path.write_text(f"# Loop Context\nCreated: {now_ts()}\n\n")

    # ─── Outbox (루프 → 쟈비스) ───

    def emit(self, msg: Message):
        """outbox에 메시지 추가 + 필요시 쟈비스 깨움"""
        with open(self.outbox_path, "a") as f:
            f.write(msg.to_json() + "\n")

        # context.md에도 기록
        self._append_context(f"루프", f"[{msg.type}] {json.dumps(msg.data, ensure_ascii=False)[:200]}")

        # wake 이벤트면 쟈비스 깨움
        if msg.type in self.wake_events:
            self._wake_jarvis(msg)

    def emit_task_done(self, task_id: str, summary: str):
        self.emit(make_msg(OutboxType.TASK_DONE.value, task_id=task_id, summary=summary))

    def emit_task_started(self, task_id: str, name: str):
        self.emit(make_msg(OutboxType.TASK_STARTED.value, task_id=task_id, name=name))

    def emit_progress(self, task_id: str, pct: int, msg: str):
        self.emit(make_msg(OutboxType.PROGRESS.value, task_id=task_id, pct=pct, msg=msg))

    def emit_need_decision(self, ref: str, context: str, options: list[str] = None):
        self.emit(make_msg(
            OutboxType.NEED_DECISION.value,
            ref=ref, context=context, options=options or []
        ))

    def emit_error(self, task_id: str, msg: str, log_file: str = ""):
        self.emit(make_msg(OutboxType.ERROR.value, task_id=task_id, msg=msg, log=log_file))

    def emit_all_done(self, summary: str):
        self.emit(make_msg(OutboxType.ALL_DONE.value, summary=summary))

    # ─── Inbox (쟈비스 → 루프) ───

    def read_inbox(self) -> list[Message]:
        """새 inbox 메시지 읽기 (이전에 읽은 이후 추가된 것만)"""
        if not self.inbox_path.exists():
            return []

        messages = []
        with open(self.inbox_path, "r") as f:
            f.seek(self._inbox_offset)
            for line in f:
                line = line.strip()
                if line:
                    try:
                        messages.append(Message.from_json(line))
                    except Exception:
                        pass
            self._inbox_offset = f.tell()
        return messages

    # ─── Context ───

    def _append_context(self, who: str, text: str):
        ts = now_ts().split("T")[1][:5]  # HH:MM
        with open(self.context_path, "a") as f:
            f.write(f"\n## [{ts}] {who}\n{text}\n")

    def append_context_jarvis(self, text: str):
        """쟈비스가 context에 기록할 때"""
        self._append_context("쟈비스", text)

    # ─── Wake ───

    def _wake_jarvis(self, msg: Message, max_retries: int = 3):
        """openclaw system event로 쟈비스 깨움 (재시도 포함)"""
        loop_id = self.loop_dir.name
        summary = msg.data.get("summary", msg.data.get("context", msg.data.get("msg", "")))
        text = f"[{loop_id}] {msg.type}: {summary}"[:500]

        for attempt in range(max_retries):
            try:
                result = subprocess.run(
                    ["openclaw", "system", "event", "--text", text, "--mode", "now"],
                    capture_output=True, text=True, timeout=15,
                )
                if result.returncode == 0:
                    print(f"[Bridge] Wake sent (attempt {attempt+1}): {text[:80]}")
                    return
                else:
                    print(f"[Bridge] Wake attempt {attempt+1} failed: {result.stderr[:100]}")
            except subprocess.TimeoutExpired:
                print(f"[Bridge] Wake attempt {attempt+1} timed out")
            except Exception as e:
                print(f"[Bridge] Wake attempt {attempt+1} error: {e}")

            import time
            time.sleep(2)

        # 모든 재시도 실패 → 결과 파일에 기록 (쟈비스가 다음 턴에 확인)
        wake_fail_path = self.loop_dir / "wake_pending.json"
        wake_fail_path.write_text(json.dumps({
            "ts": now_ts(),
            "type": msg.type,
            "text": text,
            "retries_exhausted": True,
        }, ensure_ascii=False))
        print(f"[Bridge] Wake failed after {max_retries} retries, saved to wake_pending.json")
