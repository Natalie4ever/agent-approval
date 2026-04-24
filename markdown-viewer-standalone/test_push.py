import requests

url = "http://127.0.0.1:8000/view"
headers = {"X-Token": "antigravity_secret"}
payload = {
    "markdown": """# 优化版最终测试
这是通过 **Python** 推送的最终验证内容。

## 渲染特性验证
- [x] GFM 任务列表支持
- [x] 代码高亮演示：

```python
def success():
    print("Optimization verified!")
```

> 此内容由 Python 测试脚本推送，验证了 FastAPI 后端与 Marked.js 前端的端到端链路。
"""
}

try:
    response = requests.post(url, json=payload, headers=headers)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")
