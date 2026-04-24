"""
主服务入口 - 整合数据抓取、处理、输出三部分
数据抓取 -> POST /process -> StsHandler处理 -> 推送到markdown-viewer -> 浏览器插件显示

模拟模式：当AI接口不可用时，设置 USE_MOCK = True，将返回预设的模拟数据
"""
import asyncio
import json
import os
import sys
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, Request, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import httpx

# 添加项目路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from client.handler.StsHandler import images_handler

# ========== 配置 ==========
API_TOKEN = "antigravity_secret"  # API访问令牌
MARKDOWN_VIEWER_URL = "http://127.0.0.1:8000/view"  # markdown-viewer server地址
MARKDOWN_VIEWER_TOKEN = "antigravity_secret"  # markdown-viewer的token
MARKDOWN_VIEWER_PROGRESS_URL = "http://127.0.0.1:8000/progress"  # markdown-viewer 进度推送地址

# 🎭 模拟模式开关：AI接口不可用时设为 True
USE_MOCK = True  # True=使用模拟数据, False=调用真实AI接口
# ==========================

app = FastAPI(title="AI审核处理服务", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ProcessRequest(BaseModel):
    """处理请求的数据模型"""
    images: List[str] = []  # 图片路径列表
    pdfs: List[str] = []    # PDF路径列表
    jiaoyihuamian: Optional[Dict[str, Any]] = None  # 交易画面数据


class ProcessResponse(BaseModel):
    """处理响应的数据模型"""
    status: str
    message: str
    result: Optional[str] = None  # AI返回的markdown结果


async def push_to_markdown_viewer(content: str) -> bool:
    """
    将处理结果推送到 markdown-viewer 服务

    Args:
        content: markdown内容

    Returns:
        是否推送成功
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                MARKDOWN_VIEWER_URL,
                json={"markdown": content},
                headers={"X-Token": MARKDOWN_VIEWER_TOKEN},
                timeout=10.0
            )
            if response.status_code == 200:
                print(f"✅ 结果已推送到 markdown-viewer")
                return True
            else:
                print(f"❌ 推送失败: {response.text}")
                return False
    except Exception as e:
        print(f"❌ 推送异常: {str(e)}")
        return False


async def push_progress_to_viewer(step: str, status: str) -> bool:
    """
    将处理进度推送到 markdown-viewer 服务

    Args:
        step: 当前步骤名称
        status: 进度状态描述

    Returns:
        是否推送成功
    """
    try:
        async with httpx.AsyncClient() as client:
            progress_content = f"**[{step}]** {status}"
            response = await client.post(
                MARKDOWN_VIEWER_PROGRESS_URL,
                json={"progress": progress_content},
                headers={"X-Token": MARKDOWN_VIEWER_TOKEN},
                timeout=10.0
            )
            if response.status_code == 200:
                print(f"📍 进度推送: [{step}] {status}")
                return True
            else:
                print(f"⚠️ 进度推送失败: {response.text}")
                return False
    except Exception as e:
        print(f"⚠️ 进度推送异常: {str(e)}")
        return False


@app.get("/")
async def root():
    """健康检查接口"""
    return {"status": "running", "service": "AI审核处理服务"}


@app.post("/process", response_model=ProcessResponse)
async def process_endpoint(request: Request, x_token: str = Header(None)):
    """
    主处理接口 - 数据抓取部分调用此接口

    请求头:
        X-Token: API访问令牌

    请求体:
        {
            "images": ["图片路径1", "图片路径2"],
            "pdfs": ["PDF路径1"],
            "jiaoyihuamian": {
                "results": {
                    "凭证名称": "交易画面",
                    "现汇账号/卡号": "xxx",
                    ...
                }
            },
            "use_mock": false  # 可选，覆盖全局USE_MOCK设置
        }
    """
    # Token验证
    if x_token != API_TOKEN:
        raise HTTPException(status_code=403, detail="Invalid Token")

    try:
        data = await request.json()
        images = data.get("images", [])
        pdfs = data.get("pdfs", [])
        jiaoyihuamian = data.get("jiaoyihuamian")
        # 允许请求中覆盖全局模拟设置
        use_mock = data.get("use_mock", USE_MOCK)

        print(f"📥 收到处理请求: {len(images)} 张图片, {len(pdfs)} 个PDF")
        if use_mock:
            print(f"🎭 模拟模式: 开启")

        # 调用处理逻辑（传入进度回调）
        result = await images_handler(
            images=images,
            pdfs=pdfs,
            jiaoyihuamian=jiaoyihuamian,
            use_mock=use_mock,
            progress_callback=push_progress_to_viewer
        )

        if result:
            # 推送到 markdown-viewer
            await push_to_markdown_viewer(result)
            return ProcessResponse(
                status="success",
                message="处理完成并已推送",
                result=result
            )
        else:
            return ProcessResponse(
                status="error",
                message="处理失败，未返回结果"
            )

    except Exception as e:
        print(f"❌ 处理异常: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/test")
async def test_endpoint(request: Request, x_token: str = Header(None)):
    """
    测试接口 - 使用模拟数据测试整个流程
    无需准备图片，直接返回预设的审核结果
    """
    if x_token != API_TOKEN:
        raise HTTPException(status_code=403, detail="Invalid Token")

    print(f"🧪 测试模式: 使用模拟数据")

    try:
        # 直接使用模拟模式，无需图片
        result = await images_handler(
            images=[],
            pdfs=[],
            use_mock=True,
            progress_callback=push_progress_to_viewer
        )

        if result:
            await push_to_markdown_viewer(result)
            return {"status": "success", "message": "测试完成（模拟数据）", "result": result}
        else:
            return {"status": "error", "message": "处理失败"}

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    print("=" * 50)
    print("🚀 AI审核处理服务启动中...")
    print("=" * 50)
    print(f"📡 服务地址: http://127.0.0.1:8080")
    print(f"🔑 API Token: {API_TOKEN}")
    print(f"📄 处理接口: POST /process")
    print(f"🧪 测试接口: POST /test")
    print(f"🎭 模拟模式: {'开启 (使用模拟数据)' if USE_MOCK else '关闭 (调用真实AI)'}")
    print("=" * 50)

    uvicorn.run(app, host="127.0.0.1", port=8080)
