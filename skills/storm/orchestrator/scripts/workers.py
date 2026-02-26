"""
워커 관리 — subprocess 기반 비동기 작업 실행
"""
import asyncio
import os
from pathlib import Path
from typing import Optional, Callable, Awaitable
from protocol import Task, TaskStatus, now_ts


class WorkerProcess:
    """하나의 태스크를 실행하는 워커"""

    def __init__(self, task: Task, loop_dir: Path):
        self.task = task
        self.loop_dir = loop_dir
        self.process: Optional[asyncio.subprocess.Process] = None
        self.log_path = loop_dir / "workers" / f"{task.id}.log"
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def _build_command(self) -> str:
        """태스크 타입에 따라 실행 명령 생성"""
        t = self.task
        if t.worker == "shell":
            return t.command
        elif t.worker == "opencode":
            cmd = f'opencode run'
            if t.workdir:
                cmd += f' --dir {t.workdir}'
            cmd += f' "{t.command}"'
            return cmd
        elif t.worker == "claude":
            # 프롬프트를 임시 파일로 전달 (shell escaping 문제 회피)
            prompt_file = self.loop_dir / "workers" / f"{t.id}_prompt.txt"
            prompt_file.write_text(t.command)
            cmd = f'cat "{prompt_file}" | claude -p --allowedTools "Bash,Read,Write,Edit"'
            return cmd
        elif t.worker == "python":
            return f'python3 {t.command}'
        else:
            return t.command

    async def start(self) -> int:
        """워커 프로세스 시작, PID 반환"""
        cmd = self._build_command()
        workdir = self.task.workdir or None

        log_file = open(self.log_path, "w")

        self.process = await asyncio.create_subprocess_shell(
            cmd,
            stdout=log_file,
            stderr=asyncio.subprocess.STDOUT,
            cwd=workdir,
            env={**os.environ, "FORCE_COLOR": "0", "NO_COLOR": "1"},
        )

        self.task.pid = self.process.pid
        self.task.status = TaskStatus.RUNNING.value
        self.task.started_at = now_ts()
        return self.process.pid

    async def poll(self) -> Optional[int]:
        """종료 여부 확인. 실행 중이면 None, 끝났으면 return code"""
        if self.process is None:
            return None
        return self.process.returncode

    async def wait(self) -> int:
        """완료 대기"""
        if self.process is None:
            return -1
        return await self.process.wait()

    async def kill(self):
        """강제 종료"""
        if self.process and self.process.returncode is None:
            self.process.terminate()
            try:
                await asyncio.wait_for(self.process.wait(), timeout=5)
            except asyncio.TimeoutError:
                self.process.kill()

    def read_log_tail(self, lines: int = 20) -> str:
        """로그 마지막 N줄"""
        if not self.log_path.exists():
            return ""
        text = self.log_path.read_text(errors="replace")
        return "\n".join(text.splitlines()[-lines:])


class WorkerManager:
    """동시 실행 워커 풀 관리"""

    def __init__(self, loop_dir: Path, max_concurrent: int = 3):
        self.loop_dir = loop_dir
        self.max_concurrent = max_concurrent
        self.active: dict[str, WorkerProcess] = {}  # task_id → WorkerProcess

    @property
    def running_count(self) -> int:
        return len(self.active)

    def can_start(self) -> bool:
        return self.running_count < self.max_concurrent

    async def start_task(self, task: Task) -> WorkerProcess:
        """태스크 워커 시작"""
        wp = WorkerProcess(task, self.loop_dir)
        await wp.start()
        self.active[task.id] = wp
        # 타임아웃 설정
        if task.timeout > 0:
            asyncio.get_event_loop().call_later(
                task.timeout, lambda tid=task.id: asyncio.ensure_future(self._timeout_task(tid))
            )
        return wp

    async def _timeout_task(self, task_id: str):
        """타임아웃 초과 시 강제 종료"""
        if task_id in self.active:
            wp = self.active[task_id]
            if await wp.poll() is None:  # 아직 실행 중
                print(f"[Worker] ⏰ {task_id} timed out after {wp.task.timeout}s")
                await self.kill_task(task_id)
                wp.task.status = TaskStatus.FAILED.value
                wp.task.error = f"timeout after {wp.task.timeout}s"

    async def poll_all(self) -> list[tuple[str, int, str]]:
        """
        모든 활성 워커 폴링.
        완료된 워커 리스트 반환: [(task_id, return_code, log_tail)]
        """
        completed = []
        for task_id, wp in list(self.active.items()):
            rc = await wp.poll()
            if rc is not None:
                log_tail = wp.read_log_tail(30)
                completed.append((task_id, rc, log_tail))
                wp.task.finished_at = now_ts()
                if rc == 0:
                    wp.task.status = TaskStatus.DONE.value
                else:
                    wp.task.status = TaskStatus.FAILED.value
                    wp.task.error = f"exit code {rc}"
                del self.active[task_id]
        return completed

    async def kill_task(self, task_id: str):
        """특정 워커 강제 종료"""
        if task_id in self.active:
            await self.active[task_id].kill()
            self.active[task_id].task.status = TaskStatus.CANCELLED.value
            self.active[task_id].task.finished_at = now_ts()
            del self.active[task_id]

    async def kill_all(self):
        """모든 워커 종료"""
        for task_id in list(self.active.keys()):
            await self.kill_task(task_id)
