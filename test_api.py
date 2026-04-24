"""
测试脚本 - 模拟数据抓取部分发送请求到主服务
用于验证整个流程是否正常工作

当前默认使用模拟模式（USE_MOCK=True），无需AI接口
"""
import requests
import json

# 配置
MAIN_SERVER_URL = "http://127.0.0.1:8080"
API_TOKEN = "antigravity_secret"


def test_health():
    """测试服务是否运行"""
    try:
        response = requests.get(f"{MAIN_SERVER_URL}/")
        print(f"✅ 服务状态: {response.json()}")
        return True
    except Exception as e:
        print(f"❌ 服务未启动: {e}")
        return False


def test_with_mock():
    """
    测试模拟模式 - 使用预设的模拟数据
    无需图片和AI接口，直接返回模拟结果
    """
    print("\n" + "=" * 50)
    print("🧪 测试: 模拟模式（无需AI接口）")
    print("=" * 50)

    try:
        response = requests.post(
            f"{MAIN_SERVER_URL}/test",
            headers={"X-Token": API_TOKEN}
        )

        if response.status_code == 200:
            result = response.json()
            print(f"✅ 状态: {result['status']}")
            print(f"📝 消息: {result['message']}")
            if result.get('result'):
                print("\n📋 返回的Markdown结果:")
                print("-" * 50)
                print(result['result'])
            return True
        else:
            print(f"❌ 请求失败: {response.status_code} - {response.text}")
            return False

    except Exception as e:
        print(f"❌ 测试失败: {e}")
        return False


def test_process_with_mock():
    """
    测试处理接口 - 使用模拟数据
    """
    print("\n" + "=" * 50)
    print("🧪 测试: /process 接口（模拟模式）")
    print("=" * 50)

    payload = {
        "images": [],  # 模拟模式无需图片
        "pdfs": [],
        "jiaoyihuamian": {
            "results": {
                "凭证名称": "交易画面",
                "现汇账号/卡号": "123456789",
                "汇款金额": "1000.00",
                "汇款人名称": "测试公司A",
                "汇款币种": "USD-美元",
                "收款人名称": "测试公司B",
                "收款账号/卡号": "987654321"
            }
        },
        "use_mock": True  # 使用模拟数据
    }

    try:
        response = requests.post(
            f"{MAIN_SERVER_URL}/process",
            json=payload,
            headers={"X-Token": API_TOKEN},
            timeout=30
        )

        if response.status_code == 200:
            result = response.json()
            print(f"✅ 状态: {result['status']}")
            print(f"📝 消息: {result['message']}")
            if result.get('result'):
                print("\n📋 返回的Markdown结果:")
                print("-" * 50)
                print(result['result'])
            return True
        else:
            print(f"❌ 请求失败: {response.status_code} - {response.text}")
            return False

    except Exception as e:
        print(f"❌ 测试失败: {e}")
        return False


def test_markdown_viewer():
    """
    直接测试 markdown-viewer 接口
    """
    print("\n" + "=" * 50)
    print("🧪 测试: Markdown Viewer 接口")
    print("=" * 50)

    test_markdown = """---
## **测试标题**

这是一条**测试消息**，用于验证 markdown-viewer 是否正常工作。

### 检查项目
- ✅ 项目1: 正常
- ✅ 项目2: 正常
- ❌ 项目3: 异常

**结论**: 测试成功！
"""

    try:
        response = requests.post(
            "http://127.0.0.1:8000/view",
            json={"markdown": test_markdown},
            headers={"X-Token": "antigravity_secret"}
        )

        if response.status_code == 200:
            result = response.json()
            print(f"✅ 推送成功, 客户端数量: {result.get('clients', 0)}")
            print("📱 请检查浏览器插件是否显示了测试内容")
            return True
        else:
            print(f"❌ 推送失败: {response.status_code} - {response.text}")
            return False

    except Exception as e:
        print(f"❌ 测试失败: {e}")
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("🚀 开始测试 AI审核系统（模拟模式）")
    print("=" * 60)

    # 1. 测试服务健康状态
    print("\n📌 步骤1: 检查主服务状态")
    if not test_health():
        print("\n⚠️ 请先启动主服务: python main_server.py")
        exit(1)

    # 2. 测试模拟模式（会推送到插件）
    print("\n📌 步骤2: 测试完整流程（会推送到浏览器插件）")
    print("⚠️ 请确保已启动 markdown-viewer 服务并安装了浏览器插件")
    input("按回车继续...")
    test_with_mock()

    print("\n" + "=" * 60)
    print("🏁 测试完成!")
    print("=" * 60)
    print("\n💡 提示:")
    print("  - 浏览器插件应显示审核结果表格")
    print("  - 如需使用真实AI，修改 main_server.py 中的 USE_MOCK = False")