---
name: windows-rpa
description: |
  Windows 桌面 RPA 自动化控制。使用场景：
  (1) 操作桌面应用程序（非 Web 应用）
  (2) 模拟鼠标键盘操作
  (3) 截图和图像识别
  (4) 窗口管理和应用启动
  (5) 剪贴板操作
  (6) Shell 命令执行
  
  NOT for: Web 应用操作（请使用 browser 工具）、Linux/Mac 系统
metadata:
  openclaw:
    emoji: "🖥️"
    os: ["win32"]
    requires:
      bins: ["python"]
      anyBins: ["pyautogui", "pywinauto"]
    install:
      - id: "pip-pyautogui"
        kind: "pip"
        package: "pyautogui pillow"
        bins: ["pyautogui"]
        label: "Install PyAutoGUI for mouse/keyboard automation"
      - id: "pip-pywinauto"
        kind: "pip"
        package: "pywinauto"
        bins: ["pywinauto"]
        label: "Install PyWinAuto for Windows UI Automation"
      - id: "pip-pyperclip"
        kind: "pip"
        package: "pyperclip"
        label: "Install Pyperclip for clipboard operations"
---

# Windows RPA 自动化

这个 skill 让 OpenClaw 能够直接操作 Windows 桌面，包括鼠标、键盘、窗口和应用程序。

## 核心能力

### 1. 鼠标操作

```
desktop_mouse_move(x=500, y=300)
desktop_mouse_click(x=500, y=300, button="left", clicks=1)
desktop_mouse_drag(start_x=100, start_y=100, end_x=500, end_y=500)
desktop_mouse_scroll(clicks=3)
desktop_mouse_position()
```

### 2. 键盘操作

```
desktop_keyboard_type(text="Hello World")
desktop_keyboard_press(key="enter")
desktop_keyboard_hotkey(keys=["ctrl", "c"])
```

### 3. 屏幕操作

```
desktop_screenshot()
desktop_screen_size()
desktop_locate_on_screen(image_path="button.png", confidence=0.9)
```

### 4. 窗口管理

```
desktop_window_list()
desktop_window_activate(title_pattern="记事本")
desktop_find_window(title_contains="Chrome")
```

### 5. 应用程序启动

```
desktop_launch_app(app_name="notepad")
desktop_launch_app(app_name="chrome")
```

### 6. 剪贴板

```
desktop_clipboard_get()
desktop_clipboard_set(text="要复制的内容")
```

## 使用示例

```
desktop_launch_app(app_name="notepad")
desktop_keyboard_type(text="这是一段自动输入的文字")
desktop_keyboard_hotkey(keys=["ctrl", "s"])
```
