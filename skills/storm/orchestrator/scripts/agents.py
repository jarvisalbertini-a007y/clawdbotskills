"""
서브에이전트 매니저 — 루프가 판단/분석을 위임
openclaw system event + sessions_spawn 패턴 활용
"""
import subprocess
import json
import time
from pathlib import Path
from typing import Optional
from protocol import now_ts


class AgentRole:
    """서브에이전트 역할 프리셋"""
    JUDGE = {
        "name": "judge",
        "model": "sonnet",
        "description": "루프 판단 처리 — NEED_DECISION 응답",
        "system": (
            "너는 오케스트레이터 루프의 판단 담당이다. "
            "manifest.json과 context.md를 기반으로 기술적 판단을 내려라. "
            "판단 결과는 반드시 JSON으로 출력하라: "
            '{{"decision": "approve|reject|modify", "reason": "...", "detail": "..."}}'
        ),
    }
    LOG_ANALYST = {
        "name": "log-analyst",
        "model": "gemini",
        "description": "워커 로그 분석 — 성공/실패/이슈 요약",
        "system": (
            "너는 로그 분석가다. 워커 실행 로그를 읽고 핵심만 요약하라. "
            "출력 형식: 1) 성공/실패 여부 2) 주요 이슈 3) 다음 액션 제안"
        ),
    }
    REVIEWER = {
        "name": "reviewer",
        "model": "sonnet",
        "description": "코드 리뷰 — 생성된 파일 품질 체크",
        "system": (
            "너는 코드 리뷰어다. 파일을 읽고 버그, 보안 이슈, 개선점을 찾아라. "
            "심각도: CRITICAL / WARNING / INFO 로 분류. 간결하게."
        ),
    }
    REPORTER = {
        "name": "reporter",
        "model": "gemini",
        "description": "보고서 작성 — 진행상황 요약",
        "system": (
            "너는 보고서 작성자다. manifest와 context를 읽고 "
            "진행상황을 한국어로 간결하게 요약하라. 스톰님께 보고할 형식으로."
        ),
    }


class SubAgentManager:
    """서브에이전트 호출 관리"""

    def __init__(self, loop_dir: Path):
        self.loop_dir = loop_dir
        self.results_dir = loop_dir / "agent_results"
        self.results_dir.mkdir(exist_ok=True)

    def call_agent(
        self,
        role: dict,
        task_prompt: str,
        context_files: list[str] = None,
        timeout: int = 120,
    ) -> dict:
        """
        서브에이전트 동기 호출 (openclaw sessions_spawn 대신 claude -p 사용)
        
        Returns:
            {"success": bool, "output": str, "elapsed": float}
        """
        # 컨텍스트 파일 내용 수집
        file_context = ""
        for fpath in (context_files or []):
            p = Path(fpath) if Path(fpath).is_absolute() else self.loop_dir / fpath
            if p.exists():
                content = p.read_text(errors="replace")[:5000]
                file_context += f"\n### {p.name}\n```\n{content}\n```\n"

        full_prompt = f"""{role['system']}

## 컨텍스트
{file_context}

## 요청
{task_prompt}
"""

        result_file = self.results_dir / f"{role['name']}-{int(time.time())}.txt"
        
        start = time.time()
        try:
            proc = subprocess.run(
                [
                    "claude", "-p",
                    "--model", role.get("model_full", f"anthropic/claude-sonnet-4-5"),
                    "--output-format", "text",
                    full_prompt,
                ],
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=str(self.loop_dir),
            )
            elapsed = time.time() - start
            output = proc.stdout.strip() if proc.returncode == 0 else proc.stderr.strip()
            
            # 결과 저장
            result_file.write_text(output)
            
            return {
                "success": proc.returncode == 0,
                "output": output,
                "elapsed": round(elapsed, 1),
                "result_file": str(result_file),
            }
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "output": f"Timeout after {timeout}s",
                "elapsed": timeout,
            }
        except Exception as e:
            return {
                "success": False,
                "output": str(e),
                "elapsed": time.time() - start,
            }

    def judge(self, context: str, options: list[str], ref: str) -> dict:
        """NEED_DECISION 판단 요청"""
        prompt = f"""판단 요청 (ref: {ref})

상황: {context}
선택지: {json.dumps(options, ensure_ascii=False)}

manifest.json과 context.md를 참고하여 최선의 판단을 내려라.
"""
        return self.call_agent(
            role=AgentRole.JUDGE,
            task_prompt=prompt,
            context_files=["manifest.json", "context.md"],
        )

    def analyze_log(self, task_id: str, log_file: str) -> dict:
        """워커 로그 분석"""
        prompt = f"태스크 {task_id}의 실행 로그를 분석하라."
        return self.call_agent(
            role=AgentRole.LOG_ANALYST,
            task_prompt=prompt,
            context_files=[log_file],
        )

    def review_files(self, file_paths: list[str], task_name: str) -> dict:
        """생성된 파일 리뷰"""
        prompt = f"'{task_name}' 태스크로 생성/수정된 파일들을 리뷰하라."
        return self.call_agent(
            role=AgentRole.REVIEWER,
            task_prompt=prompt,
            context_files=file_paths,
        )

    def summarize_progress(self) -> dict:
        """전체 진행상황 요약"""
        prompt = "현재 루프의 전체 진행상황을 요약하라. 완료/진행중/대기 태스크 수, 주요 이슈, 예상 남은 시간."
        return self.call_agent(
            role=AgentRole.REPORTER,
            task_prompt=prompt,
            context_files=["manifest.json", "context.md"],
        )
