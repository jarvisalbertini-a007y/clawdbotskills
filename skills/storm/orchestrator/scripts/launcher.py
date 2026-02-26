#!/usr/bin/env python3
"""
루프 런처 — 내 프로세스 트리와 완전 분리하여 루프 실행
nohup + double-fork로 데몬화
"""
import os
import sys
import json
import subprocess
from pathlib import Path

ORCHESTRATOR_DIR = Path(__file__).parent
LOOPS_DIR = Path.home() / "clawd" / "loops"


def launch(loop_id: str) -> dict:
    """
    루프를 독립 프로세스로 시작.
    쟈비스의 exec 턴과 완전 분리됨.
    
    Returns:
        {"success": bool, "pid": int, "log": str}
    """
    loop_dir = LOOPS_DIR / loop_id
    if not loop_dir.exists():
        return {"success": False, "error": f"Loop dir not found: {loop_dir}"}

    manifest_path = loop_dir / "manifest.json"
    if not manifest_path.exists():
        return {"success": False, "error": "manifest.json not found"}

    log_path = loop_dir / "loop.log"
    pid_path = loop_dir / "loop.pid"
    loop_script = ORCHESTRATOR_DIR / "loop.py"

    # 이미 실행 중인지 확인
    if pid_path.exists():
        old_pid = int(pid_path.read_text().strip())
        try:
            os.kill(old_pid, 0)  # 프로세스 존재 확인
            return {"success": False, "error": f"Already running (pid={old_pid})"}
        except OSError:
            pid_path.unlink()  # stale pid 정리

    # nohup + disown으로 완전 독립 프로세스 시작 (macOS 호환)
    cmd = (
        f'nohup python3 "{loop_script}" "{loop_dir}" '
        f'> "{log_path}" 2>&1 & echo $!'
    )

    result = subprocess.run(
        cmd, shell=True, capture_output=True, text=True, timeout=5
    )

    if result.returncode != 0:
        return {"success": False, "error": result.stderr.strip()}

    pid = int(result.stdout.strip())
    pid_path.write_text(str(pid))

    return {
        "success": True,
        "pid": pid,
        "loop_id": loop_id,
        "log": str(log_path),
    }


def stop(loop_id: str) -> dict:
    """루프 중지"""
    loop_dir = LOOPS_DIR / loop_id
    pid_path = loop_dir / "loop.pid"

    if not pid_path.exists():
        return {"success": False, "error": "No pid file — not running?"}

    pid = int(pid_path.read_text().strip())
    try:
        os.kill(pid, 15)  # SIGTERM
        pid_path.unlink()
        return {"success": True, "pid": pid, "action": "stopped"}
    except OSError as e:
        pid_path.unlink()
        return {"success": False, "error": str(e)}


def status(loop_id: str) -> dict:
    """루프 상태 확인"""
    loop_dir = LOOPS_DIR / loop_id
    if not loop_dir.exists():
        return {"error": f"Loop not found: {loop_id}"}

    manifest = json.loads((loop_dir / "manifest.json").read_text())

    # 프로세스 살아있는지
    pid_path = loop_dir / "loop.pid"
    running = False
    pid = None
    if pid_path.exists():
        pid = int(pid_path.read_text().strip())
        try:
            os.kill(pid, 0)
            running = True
        except OSError:
            running = False

    tasks = manifest.get("tasks", [])
    summary = {}
    for t in tasks:
        s = t.get("status", "unknown")
        summary[s] = summary.get(s, 0) + 1

    return {
        "loop_id": loop_id,
        "process_alive": running,
        "pid": pid,
        "loop_status": manifest.get("status", "unknown"),
        "tasks": summary,
        "total": len(tasks),
    }


def list_loops() -> list[dict]:
    """모든 루프 목록"""
    if not LOOPS_DIR.exists():
        return []
    results = []
    for d in sorted(LOOPS_DIR.iterdir()):
        if d.is_dir() and (d / "manifest.json").exists():
            results.append(status(d.name))
    return results


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python3 launcher.py start <loop_id>")
        print("  python3 launcher.py stop <loop_id>")
        print("  python3 launcher.py status <loop_id>")
        print("  python3 launcher.py list")
        sys.exit(1)

    action = sys.argv[1]

    if action == "list":
        for l in list_loops():
            alive = "🟢" if l.get("process_alive") else "⚫"
            print(f"{alive} {l['loop_id']}: {l['loop_status']} — {l.get('tasks',{})}")
        sys.exit(0)

    if len(sys.argv) < 3:
        print("Error: loop_id required")
        sys.exit(1)

    loop_id = sys.argv[2]

    if action == "start":
        r = launch(loop_id)
        print(json.dumps(r, indent=2))
    elif action == "stop":
        r = stop(loop_id)
        print(json.dumps(r, indent=2))
    elif action == "status":
        r = status(loop_id)
        print(json.dumps(r, indent=2))
    else:
        print(f"Unknown action: {action}")
