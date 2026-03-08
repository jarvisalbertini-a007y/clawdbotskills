# Windows RPA 自动化 Skill

让 OpenClaw/龙虾能够直接操作 Windows 桌面的 RPA 自动化技能。

## 功能特性

- **鼠标操作**: 移动、点击、拖拽、滚轮
- **键盘操作**: 输入文本、按键、组合键
- **屏幕操作**: 截图、图像定位
- **窗口管理**: 列出窗口、激活窗口
- **应用启动**: 启动常用应用程序
- **剪贴板**: 读写剪贴板内容
- **Shell命令**: 执行 PowerShell/CMD 命令

## 安装

### 1. 安装依赖

```bash
pip install pyautogui pillow pywinauto pyperclip
```

### 2. 复制到 OpenClaw skills 目录

```bash
# Windows
xcopy /E /I windows-rpa %USERPROFILE%\.openclaw\skills\windows-rpa
```

### 3. 重启 OpenClaw

## 使用示例

### 鼠标操作

```
desktop_mouse_move --x 500 --y 300
desktop_mouse_click --x 500 --y 300 --button left
desktop_mouse_scroll --clicks 3
```

### 键盘操作

```
desktop_keyboard_type --text "Hello World"
desktop_keyboard_press --key enter
desktop_keyboard_hotkey --keys ctrl,c
```

### 应用启动

```
desktop_launch_app --app notepad
desktop_launch_app --app chrome --args "--incognito"
```

## 注意事项

1. **仅支持 Windows**: 此 skill 专为 Windows 设计
2. **需要 Python**: 确保系统已安装 Python 3.8+
3. **分辨率**: 坐标基于实际屏幕分辨率
4. **中文输入**: 自动使用剪贴板方式输入中文

## 许可证

MIT