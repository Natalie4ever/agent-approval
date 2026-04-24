# Markdown Viewer Standalone

极简版独立 Markdown 实时显示组件。

## 目录结构
- `server.py`: 后端服务（WS 广播 + HTTP 推送 API）。
- `manifest.json`, `background.js`, `display.html/js`: Chrome 插件文件。
- `test_push.ps1`: PowerShell 演示脚本。

## 使用步骤
1. **启动后端**：执行 `python server.py`。
2. **加载插件**：在 Chrome 中加载本项目文件夹。
3. **打开窗口**：点击插件图标。
4. **推送内容**：执行 `.\test_push.ps1` 或向 `http://localhost:8000/view` 发送 POST 请求。

## API 说明
- **URL**: `http://localhost:8000/view`
- **Method**: `POST`
- **Payload**: `{"markdown": "## 标题\n内容..."}`
