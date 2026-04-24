import asyncio
import fitz
import json
import os
import sys
import base64
from typing import List, Dict, Any, Optional
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from beans.models import ocr_processor, do_text_chat
from beans.prompts import sts_prompt, sts_handle_prmopt, shenhe_8005029_handle_prompt


# 默认的静态测试数据（用于独立运行测试）
DEFAULT_JIAOYIHUAMIAN = {
    'results': {
        '凭证名称': '交易画面',
        '现汇账号/卡号': '410485369292',
        '汇款金额': '270.00',
        '汇款人名称': '厦门速恒国际物流有限公司',
        '汇款币种': '014-USD-美元',
        '收款人名称': '厦门天健供应链有限公司',
        '收款账号/卡号': '428679638710'
    }
}

# 模拟的AI审核结果（用于AI接口不可用时的测试）
MOCK_AI_RESPONSE = """---

## **判断结果汇总表**

| 步骤 | 判断内容 | 判断结果 | 原因 |
|------|-----------|-----------|------|
| 1 | 是否存在交易画面、境内汇款申请书凭证 | 通过 | 存在"交易画面"和"境内汇款申请书"两个凭证 |
| 2 | 输出使用的凭证所包含的栏位信息 | 通过 | 使用的凭证信息如下：<br>**境内汇款申请书**：汇款币种及金额、账号、汇款人名称及地址、收款人账号、收款人名称及地址、申请人签章、电子签章<br>**交易画面**：现汇账号/卡号、汇款金额、汇款人名称、汇款币种、收款人名称、收款账号/卡号 |
| 3 | 判断境内汇款申请书是否有申请人签章 | 不通过 | 申请人签章字段的值为空，表示没有签章 |
| 4 | 判断交易画面汇款人名称与境内汇款申请书客户名称是否一致 | 通过 | 两者均为"厦门速恒国际物流有限公司" |
| 5 | 判断交易画面现汇账号/卡号与境内汇款申请书账号是否一致 | 通过 | 两者均为"410485369292" |
| 6 | 判断交易画面汇款币种与境内汇款申请书汇款币种是否一致 | 通过 | 交易画面为"014-USD-美元"，境内汇款申请书为"USD270.00"，币种一致 |
| 7 | 判断交易画面汇款金额与境内汇款申请书汇款金额是否一致 | 通过 | 两者均为"270.00" |
| 8 | 判断交易画面收款人名称与境内汇款申请书收款人名称是否一致 | 通过 | 两者均为"厦门天健供应链有限公司" |
| 9 | 判断交易画面收款账号/卡号与境内汇款申请书收款人账号是否一致 | 通过 | 两者均为"428679638710" |

---

## **总体结论**

| 是否存在隐患 | 说明 |
|---------------|------|
| **存在隐患** | **原因**：测试测试更新境内汇款申请书缺少申请人签章，这是业务流程中的关键合规要素，缺少签章可能导致该笔汇款业务的合法性存疑，存在操作风险或合规风险。建议补充签章信息或核实是否已通过其他方式完成签章确认。 |"""

def json_to_markdown_basic(json_data, indent=0):
    """将JSON对象转换为Markdown格式"""
    markdown = ""
    
    if isinstance(json_data, dict):
        for key, value in json_data.items():
            markdown += "  " * indent + f"**{key}**: "
            if isinstance(value, (dict, list)):
                markdown += "\n" + json_to_markdown_basic(value, indent + 1)
            else:
                markdown += f"{value}\n"
    elif isinstance(json_data, list):
        for i, item in enumerate(json_data):
            markdown += "  " * indent + f"{i+1}. "
            if isinstance(item, (dict, list)):
                markdown += "\n" + json_to_markdown_basic(item, indent + 1)
            else:
                markdown += f"{item}\n"
    else:
        markdown += f"{json_data}\n"
    
    return markdown


async def images_handler(
    images: List[str],
    pdfs: List[str],
    jiaoyihuamian: Optional[Dict[str, Any]] = None,
    websocket=None,
    event_queue=None,
    use_mock: bool = False,
    progress_callback=None
) -> Optional[str]:
    """
    处理图片和PDF，返回AI审核结果

    Args:
        images: 图片路径列表
        pdfs: PDF路径列表
        jiaoyihuamian: 交易画面数据，如果不传则使用默认测试数据
        websocket: WebSocket连接（可选）
        event_queue: 事件队列（可选）
        use_mock: 是否使用模拟数据（AI接口不可用时设为True）
        progress_callback: 进度回调函数，签名: async def callback(step: str, status: str)

    Returns:
        AI返回的markdown格式审核结果，失败返回None
    """
    # 进度报告辅助函数
    async def report_progress(step: str, status: str):
        if progress_callback:
            try:
                await progress_callback(step, status)
            except Exception as e:
                print(f"⚠️ 进度回调异常: {e}")

    # 使用传入的交易画面数据，如果没有则使用默认测试数据
    if jiaoyihuamian is None:
        jiaoyihuamian = DEFAULT_JIAOYIHUAMIAN

    # 模拟模式：直接返回模拟数据
    if use_mock:
        await report_progress("初始化", "开始处理请求...")
        await asyncio.sleep(0.5)
        await report_progress("模拟模式", "使用预设模拟数据，跳过AI调用")
        await asyncio.sleep(0.3)
        await report_progress("完成", "返回模拟审核结果")
        return MOCK_AI_RESPONSE

    await report_progress("初始化", f"开始处理 {len(images)} 张图片, {len(pdfs)} 个PDF")

    images_base64 = {}
    for image_path in images:
        with open(image_path, "rb") as image_file:
            images_base64[os.path.basename(image_path)] = image_file.read()
    await report_progress("图片读取", f"已读取 {len(images_base64)} 张图片")

    for path in pdfs:
        doc = fitz.open(path)
        pages = ocr_processor.extract_pdf_pages(doc)
        file_name = os.path.basename(path)
        for k, v in pages.items():
            images_base64[file_name + f"_第{k}页"] = v
    await report_progress("PDF处理", f"已处理 {len(pdfs)} 个PDF")

    try:
        await report_progress("OCR识别", "正在识别图片内容...")
        results = await ocr_processor.process_pngs_async(images_base64, prompt_func=lambda k, v: sts_prompt)
        await report_progress("OCR完成", f"识别完成，共 {len(results)} 个结果")

        # 添加交易画面数据到结果中
        results.append(jiaoyihuamian)
        await report_progress("数据整合", "正在整合交易画面数据...")

        message = {}
        for item in results:
            data = item['results']
            try:
                for key, val, pos in data:
                    if key == "END" or key == 'END()':
                        continue
                    if key not in message or message[key] == "":
                        message[key] = dict(content=val, chapter_id=int(item['page_key']), area=[])
            except:
                print(data)

        md = "\n".join([json_to_markdown_basic(i['results']) for i in results])
        await report_progress("生成报告", "正在生成Markdown报告...")

        # 调用AI进行审核判断
        await report_progress("AI审核", "正在进行AI审核判断...")
        resp = do_text_chat(shenhe_8005029_handle_prompt + md)
        await report_progress("审核完成", "AI审核结果已生成")

        # 发送处理状态到事件队列（如果有）
        data = json.dumps({"status": "processing", "message": message}, ensure_ascii=False)
        if event_queue and websocket and data:
            event_queue.put((websocket, data))

        # 返回AI审核结果
        return resp

    except Exception as e:
        print(f"❌ 处理过程中发生错误: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

# 独立运行测试
if __name__ == "__main__":
    dir = "assets/test3/"
    images = [dir + i for i in os.listdir(dir) if i.endswith("png") or i.endswith("jpg")]
    pdfs = [dir + i for i in os.listdir(dir) if i.endswith("pdf")]

    print("🧪 独立运行测试模式")
    print(f"📷 图片: {images}")
    print(f"📄 PDF: {pdfs}")

    result = asyncio.run(images_handler(images, pdfs))
    if result:
        print("\n" + "=" * 50)
        print("📋 最终审核结果:")
        print("=" * 50)
        print(result)