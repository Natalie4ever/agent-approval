import aiohttp
import asyncio
import base64
from typing import List, Dict, Any
import json
import time
import requests
from tqdm import tqdm  # 进度条

SERVER_URL = "http://21.229.136.22:9000"

class AsyncPDFOCR:
    def __init__(self, server_url: str, max_concurrent: int = 10):
        """
        初始化异步PDF OCR处理器
        
        Args:
            server_url:OCR服务器地址
            max_concurrent: 最大并发请求数
        """
        self.server_url = server_url
        self.max_concurrent = max_concurrent
        self.semaphore = asyncio.Semaphore(max_concurrent)
    
    def extract_pdf_pages(self, doc) -> Dict[str, bytes]:
        """提取PDF的所有页面为图像字节流"""
        pages = {}
        for page_num in range(len(doc)):
            page = doc[page_num]
            pix = page.get_pixmap(dpi=150)
            img_bytes = pix.tobytes("png")
            pages[str(page_num)] = img_bytes
            
        doc.close()
        return pages
    
    async def send_page_for_ocr(self, session: aiohttp.ClientSession, 
                               page_data: bytes, page_key: str, prompt: str, **kwargs) -> Dict[str, Any]:
        """异步发送单个页面到OCR服务器"""
        async with self.semaphore:  # 控制并发数
            print(f"正在处理第 {page_key} 页")
            try:
                encoded_string = base64.b64encode(page_data).decode('utf-8')
                
                url = f"{self.server_url}/vlm/v1/chat/completions"
                payload = {
                    "model": "Cot-VL",
                    "temperature":0.1,
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt},
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:image/png;base64,{encoded_string}"
                                    }
                                },
                            ],
                        }
                    ]
                }

                start_time = time.time()
                async with session.post(
                    url,
                    json=payload,
                ) as response:
                    
                    response.raise_for_status()
                    result = await response.json()
                    end_time = time.time()
                    print(f"处理 {page_key} 页所需时间 {end_time-start_time}")
                    data = result['choices'][0]['message']['content']
                    data = data.replace("```json", "").replace("```", "").replace("\n", "").replace(" ", "")
                    return {"results": json.loads(data), "page_key": page_key}
                    
            except Exception as e:
                return str(e)
    
    async def process_pdf_async(self, doc, prompt: str, **kwargs) -> List[Dict[str,Any]]:
        pages = self.extract_pdf_pages(doc)
        return await self.process_pngs_async(pages, lambda k,v : prompt + f"当前为第 {str(k)} 页/ 共 {len(pages.values())} 页", **kwargs)

    async def process_pngs_async(self, images: Dict[str, str], prompt_func: callable, **kwargs) -> List[Dict[str, Any]]:
        """异步处理所有页面"""
        print(f"共 {len(images.values())} 页")
        results = []
        connector = aiohttp.TCPConnector(limit=self.max_concurrent)
        
        async with aiohttp.ClientSession(connector=connector) as session:
            tasks = []
            for page_key, page_data in images.items():
                task = self.send_page_for_ocr(session, page_data, page_key, prompt_func(page_key, page_data), **kwargs)
                tasks.append(task)
            
            # 使用进度条显示处理进度
            for task in tqdm(asyncio.as_completed(tasks), total=len(tasks), 
                            desc="处理进度"):
                result = await task
                results.append(result)
        
        # 按页码排序
        # results.sort(key=lambda x: x['page_num'])
        return results

def do_text_chat(prompt):
    
    url = f"{SERVER_URL}/v1/chat/completions"
    data = {
        "model": "Qwen3-Long",
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.1,
    }
    
    try:
        s = time.time()
        response = requests.post(url, json=data)
        print(f"状态码: {response.status_code}")
        e = time.time()
        print(e - s)
        
        if response.status_code == 200:
            result = response.json()
            data = result['choices'][0]['message']['content']
            return data
        else:
            print(f"错误响应: {response.text}")
            
    except requests.exceptions.RequestException as e:
        print(f"请求失败: {e}")

ocr_processor = AsyncPDFOCR(
    server_url=SERVER_URL,
    max_concurrent=20  # 可以设置更高的并发数
)