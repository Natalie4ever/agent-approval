# AI审核系统 - 部署与测试指南

## 项目架构

```
┌─────────────────┐      ┌─────────────────┐      ┌─────────────────┐
│   数据抓取部分    │ ───▶ │   数据处理部分    │ ───▶ │   数据输出部分    │
│   (别人实现)      │      │   (main_server)  │      │   (插件显示)      │
└─────────────────┘      └─────────────────┘      └─────────────────┘
        │                        │                        │
        │ POST /process          │ 内部调用               │ WebSocket推送
        ▼                        ▼                        ▼
   发送图片+交易画面         StsHandler处理           server.py广播
   数据到主服务             完成后推送结果           到浏览器插件
```

## 模拟模式

**当前默认开启模拟模式**，无需AI接口即可测试整个流程。

- `USE_MOCK = True`：使用预设的模拟数据返回结果
- `USE_MOCK = False`：调用真实AI接口

修改 `main_server.py` 中的 `USE_MOCK` 变量切换模式。

## 服务端口说明

| 服务 | 端口 | 说明 |
|------|------|------|
| main_server.py | 8080 | 主服务入口，数据抓取方调用 |
| markdown-viewer/server.py | 8000 | HTTP API，接收markdown内容 |
| markdown-viewer/server.py | 8889 | WebSocket，推送到浏览器插件 |

---

## 一、环境准备

### 1. 安装依赖

```bash
# 激活虚拟环境
.\venv\Scripts\activate

# 安装必要的依赖
pip install fastapi uvicorn httpx websockets
```

---

## 二、快速测试（模拟模式）

**无需AI接口，无需图片，可直接测试整个流程！**

### 步骤1：启动 markdown-viewer 服务（终端1）

```bash
cd markdown-viewer-standalone
python server.py
```

**预期输出：**
```
🚀 WebSocket Server: ws://127.0.0.1:8889
🌍 HTTP API Server: http://127.0.0.1:8000/view
```

### 步骤2：启动主服务（终端2）

```bash
python main_server.py
```

**预期输出：**
```
==================================================
🚀 AI审核处理服务启动中...
==================================================
📡 服务地址: http://127.0.0.1:8080
🔑 API Token: antigravity_secret
📄 处理接口: POST /process
🧪 测试接口: POST /test
🎭 模拟模式: 开启 (使用模拟数据)
==================================================
```

### 步骤3：安装浏览器插件

1. 打开 Chrome 浏览器
2. 访问 `chrome://extensions/`
3. 开启"开发者模式"
4. 点击"加载已解压的扩展程序"
5. 选择 `markdown-viewer-standalone` 目录

### 步骤4：运行测试

```bash
python test_api.py
```

或在浏览器访问 http://127.0.0.1:8080 检查服务状态。

### 步骤5：验证结果

浏览器插件窗口应自动弹出，显示包含"判断结果汇总表"的审核结果。

---

## 三、手动测试命令

### 测试健康检查
```bash
curl http://127.0.0.1:8080/
```

### 测试模拟数据
```bash
curl -X POST http://127.0.0.1:8080/test -H "X-Token: antigravity_secret"
```

### 测试 process 接口（模拟模式）
```bash
curl -X POST http://127.0.0.1:8080/process \
  -H "X-Token: antigravity_secret" \
  -H "Content-Type: application/json" \
  -d '{"images": [], "pdfs": [], "use_mock": true}'
```

### 直接测试 markdown-viewer
```bash
curl -X POST http://127.0.0.1:8000/view \
  -H "X-Token: antigravity_secret" \
  -H "Content-Type: application/json" \
  -d "{\"markdown\": \"# 测试\n这是测试消息\"}"
```

---

## 四、切换到真实AI模式

当AI接口可用时，修改 `main_server.py`：

```python
USE_MOCK = False  # 改为 False
```

然后准备测试图片到 `assets/test3/` 目录。

---

## 五、数据抓取方接口对接

数据抓取方需要调用以下接口：

### 接口信息

| 项目 | 值 |
|------|-----|
| URL | `POST http://127.0.0.1:8080/process` |
| Header | `X-Token: antigravity_secret` |
| Content-Type | `application/json` |

### 请求体格式

```json
{
  "images": ["图片绝对路径1", "图片绝对路径2"],
  "pdfs": ["PDF绝对路径1"],
  "jiaoyihuamian": {
    "results": {
      "凭证名称": "交易画面",
      "现汇账号/卡号": "xxx",
      "汇款金额": "xxx",
      "汇款人名称": "xxx",
      "汇款币种": "xxx",
      "收款人名称": "xxx",
      "收款账号/卡号": "xxx"
    }
  }
}
```

### 响应格式

```json
{
  "status": "success",
  "message": "处理完成并已推送",
  "result": "AI返回的markdown审核结果..."
}
```

---

## 六、常见问题

### Q1: 插件没有显示内容
- 检查 server.py 是否启动
- 检查浏览器控制台是否有 WebSocket 错误
- 确认 token 一致

### Q2: AI处理超时
- 检查 OCR 服务器 `http://21.229.136.22:9000` 是否可访问
- 增加请求超时时间

### Q3: 图片路径找不到
- 确保使用绝对路径或相对于项目根目录的正确路径
- 检查图片格式（支持 png, jpg, jpeg, pdf）

---

## 七、文件结构

```
agent-approval/
├── main_server.py          # 主服务入口（新建）
├── test_api.py             # 测试脚本（新建）
├── client/
│   ├── handler/
│   │   └── StsHandler.py   # 处理逻辑（已修改）
│   └── beans/
│       ├── models.py       # AI接口封装
│       └── prompts.py      # 提示词
├── assets/
│   └── test3/              # 测试图片目录
└── markdown-viewer-standalone/
    ├── server.py           # markdown推送服务
    ├── background.js       # 插件后台
    ├── display.html        # 显示页面
    └── manifest.json       # 插件配置
```