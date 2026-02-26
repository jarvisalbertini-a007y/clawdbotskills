#!/usr/bin/env python3
"""
오케스트레이터 메인 루프
쟈비스가 생성한 태스크를 비동기로 실행하고 결과를 보고한다.

Usage:
    python3 loop.py <loop_dir>
    python3 loop.py ~/clawd/loops/loop-us-pipeline-20260226-1630
"""
import asyncio
import json
import signal
import sys
from pathlib import Path

# orchestrator 모듈 경로
sys.path.insert(0, str(Path(__file__).parent))

from protocol import (
    LoopManifest, Task, TaskStatus,
    InboxType, OutboxType, Message, now_ts
)
from workers import WorkerManager
from bridge import OpenClawBridge
from agents import SubAgentManager


class OrchestratorLoop:
    def __init__(self, loop_dir: Path):
        self.loop_dir = loop_dir
        self.manifest_path = loop_dir / "manifest.json"
        self.manifest: LoopManifest = self._load_manifest()
        self.bridge = OpenClawBridge(
            loop_dir,
            wake_events=self.manifest.config.get("wake_on", [
                OutboxType.NEED_DECISION.value,
                OutboxType.ERROR.value,
                OutboxType.ALL_DONE.value,
            ])
        )
        self.workers = WorkerManager(
            loop_dir,
            max_concurrent=self.manifest.config.get("max_concurrent_workers", 3)
        )
        self.agents = SubAgentManager(loop_dir)
        self.auto_judge = self.manifest.config.get("auto_judge", True)
        self.running = False
        self.tick_interval = self.manifest.config.get("tick_interval", 5)

    def _load_manifest(self) -> LoopManifest:
        if not self.manifest_path.exists():
            print(f"[Loop] manifest.json not found in {self.loop_dir}")
            sys.exit(1)
        data = json.loads(self.manifest_path.read_text())
        return LoopManifest.from_dict(data)

    def _save_manifest(self):
        self.manifest_path.write_text(
            json.dumps(self.manifest.to_dict(), ensure_ascii=False, indent=2)
        )

    def _get_task(self, task_id: str) -> Task | None:
        for t in self.manifest.tasks:
            if t.id == task_id:
                return t
        return None

    # ─── 스케줄링 ───

    def _get_ready_tasks(self) -> list[Task]:
        """실행 가능한 태스크 (pending + 의존성 충족)"""
        done_ids = {t.id for t in self.manifest.tasks if t.status == TaskStatus.DONE.value}
        ready = []
        for t in self.manifest.tasks:
            if t.status != TaskStatus.PENDING.value:
                continue
            if all(dep in done_ids for dep in t.depends_on):
                ready.append(t)
        return ready

    # ─── Inbox 처리 ───

    async def _handle_inbox(self):
        messages = self.bridge.read_inbox()
        for msg in messages:
            await self._handle_inbox_msg(msg)

    async def _handle_inbox_msg(self, msg: Message):
        t = msg.type
        data = msg.data

        if t == InboxType.START.value:
            self.manifest.status = "running"
            print(f"[Loop] START received")

        elif t == InboxType.DECIDE.value:
            ref = data.get("ref", "")
            # 판단 결과로 blocked 태스크 해제
            for task in self.manifest.tasks:
                if task.status == TaskStatus.BLOCKED.value:
                    task.status = TaskStatus.PENDING.value
                    print(f"[Loop] Task {task.id} unblocked by decision {ref}")

        elif t == InboxType.ADD_TASK.value:
            task_data = data.get("task", {})
            task = Task(**task_data)
            self.manifest.tasks.append(task)
            print(f"[Loop] Task added: {task.id} - {task.name}")

        elif t == InboxType.UPDATE_TASK.value:
            task_id = data.get("task_id", "")
            updates = data.get("updates", {})
            task = self._get_task(task_id)
            if task:
                for k, v in updates.items():
                    if hasattr(task, k):
                        setattr(task, k, v)

        elif t == InboxType.CANCEL.value:
            task_id = data.get("task_id", "")
            await self.workers.kill_task(task_id)
            task = self._get_task(task_id)
            if task:
                task.status = TaskStatus.CANCELLED.value

        elif t == InboxType.SHUTDOWN.value:
            print(f"[Loop] SHUTDOWN received")
            self.running = False
            await self.workers.kill_all()

        self._save_manifest()

    # ─── 메인 틱 ───

    async def _tick(self):
        """한 번의 루프 틱"""
        # 1. inbox 처리
        await self._handle_inbox()

        if not self.running:
            return

        # 2. 완료된 워커 수집
        completed = await self.workers.poll_all()
        for task_id, rc, log_tail in completed:
            task = self._get_task(task_id)
            if not task:
                continue

            if rc == 0:
                # 검증 단계
                if task.validate:
                    valid = await self._run_validate(task)
                    if not valid:
                        await self._handle_task_failure(task, "validation failed")
                        continue

                summary = log_tail.splitlines()[-1] if log_tail.strip() else "완료"
                task.result_summary = summary[:200]
                self.bridge.emit_task_done(task_id, task.result_summary)
                print(f"[Loop] ✅ {task_id} done: {task.result_summary[:80]}")
            else:
                await self._handle_task_failure(task, log_tail[-500:] if log_tail else f"exit {rc}")

        # 3. 새 태스크 시작
        ready = self._get_ready_tasks()
        for task in ready:
            if not self.workers.can_start():
                break
            wp = await self.workers.start_task(task)
            self.bridge.emit_task_started(task.id, task.name)
            print(f"[Loop] 🚀 {task.id} started: {task.name} (pid={task.pid})")

        # 4. 서브에이전트 자동 판단 (NEED_DECISION이 있고 auto_judge가 켜져있을 때)
        if self.auto_judge:
            blocked = [t for t in self.manifest.tasks if t.status == TaskStatus.BLOCKED.value]
            # outbox에서 아직 미응답인 NEED_DECISION 확인
            # (간략화: blocked 태스크가 있으면 서브에이전트에 위임)
            for task in blocked:
                await self._auto_judge_task(task)

        # 5. 전체 완료 체크
        statuses = [t.status for t in self.manifest.tasks]
        if all(s in (TaskStatus.DONE.value, TaskStatus.CANCELLED.value, TaskStatus.FAILED.value) for s in statuses):
            done_count = statuses.count(TaskStatus.DONE.value)
            fail_count = statuses.count(TaskStatus.FAILED.value)
            self.manifest.status = "done"
            self.bridge.emit_all_done(f"{done_count} done, {fail_count} failed, total {len(statuses)}")
            self.running = False

        self._save_manifest()

    # ─── 검증 + 실패 처리 + 자동 판단 ───

    async def _run_validate(self, task: Task) -> bool:
        """태스크 완료 후 검증 명령 실행"""
        try:
            proc = await asyncio.create_subprocess_shell(
                task.validate,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=task.workdir or None,
            )
            await asyncio.wait_for(proc.wait(), timeout=30)
            if proc.returncode == 0:
                print(f"[Loop] ✔ {task.id} validation passed")
                return True
            else:
                print(f"[Loop] ✘ {task.id} validation failed (exit {proc.returncode})")
                return False
        except Exception as e:
            print(f"[Loop] ✘ {task.id} validation error: {e}")
            return False

    async def _handle_task_failure(self, task: Task, error: str):
        """태스크 실패 처리 — 재시도 / 스킵 / 쟈비스 깨움"""
        task.error = error[:500]

        if task.on_fail == "retry" and task.retry > 0:
            task.retry -= 1
            task.status = TaskStatus.PENDING.value
            task.error = ""
            print(f"[Loop] 🔄 {task.id} retrying ({task.max_retry - task.retry}/{task.max_retry})")
            return

        if task.on_fail == "skip":
            task.status = TaskStatus.CANCELLED.value
            print(f"[Loop] ⏭ {task.id} skipped")
            return

        # 기본: wake jarvis
        task.status = TaskStatus.FAILED.value
        self.bridge.emit_error(task.id, error[:200], f"workers/{task.id}.log")
        print(f"[Loop] ❌ {task.id} failed: {error[:80]}")

    async def _auto_judge_task(self, task: Task):
        """서브에이전트로 자동 판단"""
        print(f"[Loop] 🤖 Auto-judging blocked task: {task.id}")

        result = self.agents.judge(
            context=f"태스크 '{task.name}'이 블로킹됨. 에러: {task.error}",
            options=["proceed", "skip", "escalate"],
            ref=task.id,
        )

        if result["success"]:
            output = result["output"]
            print(f"[Loop] 🤖 Judge result for {task.id}: {output[:100]}")

            # 판단 결과를 context에 기록
            self.bridge._append_context(
                "서브에이전트(judge)",
                f"태스크 {task.id} 판단: {output[:300]}"
            )

            # JSON 파싱 시도
            try:
                import re
                json_match = re.search(r'\{.*\}', output, re.DOTALL)
                if json_match:
                    decision = json.loads(json_match.group())
                    d = decision.get("decision", "")
                    if d == "approve" or d == "proceed":
                        task.status = TaskStatus.PENDING.value
                        task.error = ""
                        print(f"[Loop] 🤖 {task.id} → unblocked by judge")
                    elif d == "reject" or d == "skip":
                        task.status = TaskStatus.CANCELLED.value
                        print(f"[Loop] 🤖 {task.id} → skipped by judge")
                    else:
                        # escalate to jarvis
                        self.bridge.emit_need_decision(
                            ref=task.id,
                            context=f"서브에이전트 판단 불확실: {output[:200]}",
                            options=["approve", "reject", "modify"]
                        )
            except Exception:
                # 파싱 실패 → 쟈비스에 에스컬레이션
                self.bridge.emit_need_decision(
                    ref=task.id,
                    context=f"자동 판단 실패, 수동 판단 필요: {output[:200]}",
                    options=["approve", "reject"]
                )
        else:
            # 서브에이전트 호출 실패 → 쟈비스에 에스컬레이션
            self.bridge.emit_need_decision(
                ref=task.id,
                context=f"서브에이전트 호출 실패: {result['output'][:200]}",
                options=["approve", "reject"]
            )

    # ─── 실행 ───

    async def run(self):
        """메인 루프 실행"""
        self.running = True
        self.manifest.status = "running"
        self._save_manifest()

        print(f"[Loop] === {self.manifest.id} ===")
        print(f"[Loop] Tasks: {len(self.manifest.tasks)}")
        print(f"[Loop] Tick interval: {self.tick_interval}s")
        print(f"[Loop] Max workers: {self.workers.max_concurrent}")
        print(f"[Loop] Starting...\n")

        # 시그널 핸들링
        loop = asyncio.get_event_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, lambda: asyncio.create_task(self._shutdown()))

        while self.running:
            try:
                await self._tick()
                await asyncio.sleep(self.tick_interval)
            except Exception as e:
                print(f"[Loop] Tick error: {e}")
                self.bridge.emit_error("loop", str(e))
                await asyncio.sleep(self.tick_interval)

        # 클린업
        await self.workers.kill_all()
        self.manifest.status = "done"
        self._save_manifest()
        print(f"\n[Loop] === Finished ===")

    async def _shutdown(self):
        print(f"\n[Loop] Shutdown signal received")
        self.running = False
        await self.workers.kill_all()


async def main():
    if len(sys.argv) < 2:
        print("Usage: python3 loop.py <loop_dir>")
        print("  e.g. python3 loop.py ~/clawd/loops/loop-test-001")
        sys.exit(1)

    loop_dir = Path(sys.argv[1]).expanduser().resolve()
    if not loop_dir.exists():
        print(f"Error: {loop_dir} does not exist")
        sys.exit(1)

    orch = OrchestratorLoop(loop_dir)
    await orch.run()


if __name__ == "__main__":
    asyncio.run(main())
