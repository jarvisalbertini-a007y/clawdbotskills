#!/usr/bin/env python3
"""
Windows RPA 自动化脚本
供 OpenClaw 调用的桌面控制工具

使用方法:
    python rpa.py screenshot
    python rpa.py mouse_move --x 500 --y 300
    python rpa.py mouse_click --x 500 --y 300 --button left
    python rpa.py keyboard_type --text "Hello World"
    python rpa.py launch --app notepad
"""

import sys
import json
import argparse
import subprocess
from pathlib import Path
from datetime import datetime

OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)


def check_pyautogui():
    try:
        import pyautogui
        return True
    except ImportError:
        return False


def cmd_screenshot(args):
    if not check_pyautogui():
        return {"status": "error", "message": "pyautogui not installed"}
    import pyautogui
    try:
        if args.region:
            region = json.loads(args.region)
            screenshot = pyautogui.screenshot(region=(region.get("x", 0), region.get("y", 0), region.get("width", 800), region.get("height", 600)))
        else:
            screenshot = pyautogui.screenshot()
        save_path = args.output or str(OUTPUT_DIR / f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
        screenshot.save(save_path)
        return {"status": "ok", "path": save_path, "size": {"width": screenshot.width, "height": screenshot.height}}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def cmd_mouse_move(args):
    if not check_pyautogui():
        return {"status": "error", "message": "pyautogui not installed"}
    import pyautogui
    try:
        pyautogui.moveTo(args.x, args.y, duration=args.duration)
        return {"status": "ok", "position": {"x": args.x, "y": args.y}}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def cmd_mouse_click(args):
    if not check_pyautogui():
        return {"status": "error", "message": "pyautogui not installed"}
    import pyautogui
    try:
        pyautogui.click(x=args.x, y=args.y, button=args.button, clicks=args.clicks)
        pos = pyautogui.position()
        return {"status": "ok", "action": "click", "button": args.button, "position": {"x": pos[0], "y": pos[1]}}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def cmd_keyboard_type(args):
    if not check_pyautogui():
        return {"status": "error", "message": "pyautogui not installed"}
    import pyautogui
    try:
        pyautogui.typewrite(args.text, interval=args.interval)
        return {"status": "ok", "action": "type", "length": len(args.text)}
    except Exception as e:
        try:
            import pyperclip
            pyperclip.copy(args.text)
            pyautogui.hotkey('ctrl', 'v')
            return {"status": "ok", "action": "type_via_clipboard", "length": len(args.text)}
        except:
            return {"status": "error", "message": str(e)}


def cmd_keyboard_hotkey(args):
    if not check_pyautogui():
        return {"status": "error", "message": "pyautogui not installed"}
    import pyautogui
    try:
        keys = args.keys.split(",")
        pyautogui.hotkey(*keys)
        return {"status": "ok", "action": "hotkey", "keys": keys}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def cmd_launch(args):
    app_paths = {"notepad": "notepad.exe", "word": "winword.exe", "excel": "excel.exe", "chrome": "chrome.exe", "firefox": "firefox.exe", "edge": "msedge.exe", "explorer": "explorer.exe", "cmd": "cmd.exe", "powershell": "powershell.exe", "paint": "mspaint.exe", "calc": "calc.exe"}
    app_path = app_paths.get(args.app.lower(), args.app)
    try:
        if args.args:
            subprocess.Popen(f'start "" "{app_path}" {args.args}', shell=True)
        else:
            subprocess.Popen(f'start "" "{app_path}"', shell=True)
        return {"status": "ok", "app": args.app, "path": app_path}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def cmd_window_list(args):
    try:
        result = subprocess.run(['powershell', '-Command', 'Get-Process | Where-Object {$_.MainWindowTitle} | Select-Object ProcessName, MainWindowTitle, Id | ConvertTo-Json'], capture_output=True, text=True, timeout=10)
        if result.returncode == 0 and result.stdout.strip():
            windows = json.loads(result.stdout)
            if not isinstance(windows, list):
                windows = [windows]
            return {"status": "ok", "windows": [{"process": w.get("ProcessName"), "title": w.get("MainWindowTitle"), "pid": w.get("Id")} for w in windows[:20]]}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def cmd_clipboard_get(args):
    try:
        result = subprocess.run(['powershell', '-Command', 'Get-Clipboard'], capture_output=True, text=True, timeout=5)
        return {"status": "ok", "content": result.stdout}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def cmd_clipboard_set(args):
    try:
        subprocess.run(['powershell', '-Command', f'Set-Clipboard -Value "{args.text}"'], capture_output=True, text=True, timeout=5)
        return {"status": "ok", "message": "Clipboard set"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def cmd_check(args):
    result = {"platform": sys.platform, "pyautogui": check_pyautogui(), "python": sys.version}
    if check_pyautogui():
        import pyautogui
        result["screen_size"] = {"width": pyautogui.size()[0], "height": pyautogui.size()[1]}
    return {"status": "ok", "environment": result}


def main():
    parser = argparse.ArgumentParser(description="Windows RPA Tool")
    subparsers = parser.add_subparsers(dest="command")
    
    p = subparsers.add_parser("screenshot")
    p.add_argument("--region")
    p.add_argument("--output", "-o")
    p.set_defaults(func=cmd_screenshot)
    
    p = subparsers.add_parser("mouse_move")
    p.add_argument("--x", type=int, required=True)
    p.add_argument("--y", type=int, required=True)
    p.add_argument("--duration", type=float, default=0.5)
    p.set_defaults(func=cmd_mouse_move)
    
    p = subparsers.add_parser("mouse_click")
    p.add_argument("--x", type=int)
    p.add_argument("--y", type=int)
    p.add_argument("--button", default="left")
    p.add_argument("--clicks", type=int, default=1)
    p.set_defaults(func=cmd_mouse_click)
    
    p = subparsers.add_parser("keyboard_type")
    p.add_argument("--text", required=True)
    p.add_argument("--interval", type=float, default=0.05)
    p.set_defaults(func=cmd_keyboard_type)
    
    p = subparsers.add_parser("keyboard_hotkey")
    p.add_argument("--keys", required=True)
    p.set_defaults(func=cmd_keyboard_hotkey)
    
    p = subparsers.add_parser("launch")
    p.add_argument("--app", required=True)
    p.add_argument("--args")
    p.set_defaults(func=cmd_launch)
    
    p = subparsers.add_parser("window_list")
    p.set_defaults(func=cmd_window_list)
    
    p = subparsers.add_parser("clipboard_get")
    p.set_defaults(func=cmd_clipboard_get)
    
    p = subparsers.add_parser("clipboard_set")
    p.add_argument("--text", required=True)
    p.set_defaults(func=cmd_clipboard_set)
    
    p = subparsers.add_parser("check")
    p.set_defaults(func=cmd_check)
    
    args = parser.parse_args()
    if args.command is None:
        parser.print_help()
        sys.exit(1)
    result = args.func(args)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
