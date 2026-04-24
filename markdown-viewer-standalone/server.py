import asyncio, websockets, json, os
from fastapi import FastAPI, Request, HTTPException, Header
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# 配置
API_TOKEN = "antigravity_secret"
ACTIVE_CLIENTS = set()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

async def broadcast(content, msg_type="markdown"):
    if not ACTIVE_CLIENTS: return
    msg = json.dumps({"type": msg_type, "content": content})
    # 并发推送给所有客户端
    await asyncio.gather(*[c.send(msg) for c in ACTIVE_CLIENTS], return_exceptions=True)

@app.post("/view")
async def view_endpoint(request: Request, x_token: str = Header(None)):
    # 简单的 Token 验证
    if x_token != API_TOKEN:
        raise HTTPException(status_code=403, detail="Invalid Token")

    data = await request.json()
    content = data.get('markdown', '')
    await broadcast(content)
    return {"status": "ok", "clients": len(ACTIVE_CLIENTS)}

@app.post("/progress")
async def progress_endpoint(request: Request, x_token: str = Header(None)):
    """进度推送接口"""
    if x_token != API_TOKEN:
        raise HTTPException(status_code=403, detail="Invalid Token")

    data = await request.json()
    content = data.get('progress', '')
    await broadcast(content, "progress")
    return {"status": "ok", "clients": len(ACTIVE_CLIENTS)}

# 挂载静态文件用于测试 (访问 http://localhost:8000/display.html)
# 注意：挂载在 / 的静态文件路由应放在所有 API 之后
app.mount("/", StaticFiles(directory="."), name="static")


async def ws_handler(ws):
    ACTIVE_CLIENTS.add(ws)
    print(f"📡 新客户端连接 (Total: {len(ACTIVE_CLIENTS)})")
    try:
        await ws.wait_closed()
    finally:
        ACTIVE_CLIENTS.remove(ws)
        print(f"🔌 客户端断开 (Total: {len(ACTIVE_CLIENTS)})")

async def main():
    # 启动 WebSocket 服务 (强制使用 IPv4 127.0.0.1)
    ws_server = await websockets.serve(ws_handler, "127.0.0.1", 8889)
    print("🚀 WebSocket Server: ws://127.0.0.1:8889")

    # 启动 HTTP/API 服务 (Uvicorn)
    config = uvicorn.Config(app, host="127.0.0.1", port=8000, log_level="info")
    server = uvicorn.Server(config)
    
    print("🌍 HTTP API Server: http://127.0.0.1:8000/view")
    print(f"🔑 API Token: {API_TOKEN}")
    
    # 同时运行
    await server.serve()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass

