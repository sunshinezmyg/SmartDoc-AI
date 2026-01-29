import json
import re
from typing import List, Dict, Any
try:
    from openai import OpenAI
except ImportError:
    OpenAI = None  # 允许在未安装 openai 库时运行 mock 模式

def parse_text_with_llm(raw_text: str, api_key: str = None, base_url: str = None, model: str = "gpt-3.5-turbo") -> List[Dict[str, Any]]:
    """
    利用 LLM 将原始文本解析为结构化 JSON 数据。
    
    :param raw_text: 用户输入的原始文本。
    :param api_key: OpenAI 兼容 API Key。如果为空，则进入 Mock 模式。
    :param base_url: OpenAI 兼容 Base URL (如 DeepSeek, Moonshot 地址)。
    :param model: 模型名称。
    :return: 结构化的 JSON 列表。
    """

    # -----------------------
    # 1. Mock Mode (测试模式)
    # -----------------------
    if not api_key:
        print("[LLM Parser] 警告: 未提供 API Key，运行在 Mock 模式。返回预设测试数据。")
        return [
            {"type": "title", "content": "智能文档生成演示 (Mock Data)"},
            {"type": "paragraph", "content": "这是一个在没有 API Key 时自动返回的测试段落。它模拟了 LLM 解析后的结构化数据。"},
            {"type": "heading", "level": 1, "content": "第一章：项目背景"},
            {"type": "paragraph", "content": "本项目旨在利用 LLM 强大的自然语言理解能力，将混乱的草稿文本转化为排版精美的 Word 文档。"},
            {"type": "heading", "level": 2, "content": "1.1 核心技术"},
            {"type": "list_item", "content": "OpenAI 接口兼容 (DeepSeek/Moonshot)"},
            {"type": "list_item", "content": "Python-docx 自动化排版"},
            {"type": "list_item", "content": "OXML 底层字体控制"}
        ]

    # 检查依赖
    if OpenAI is None:
        raise ImportError("请先安装 openai 库: pip install openai")

    # -----------------------
    # 2. API Setup
    # -----------------------
    client = OpenAI(api_key=api_key, base_url=base_url)

    # -----------------------
    # 3. Prompt Engineering
    # -----------------------
    system_prompt = """
    你是一个专业的文档结构化分析助手。你的任务是将用户输入的非结构化文本解析为严格的 JSON 数组结构。

    【核心原则】
    1. **严禁修改原文**：输出 JSON 中的 "content" 字段必须与用户输入的对应文本完全一致，禁止任何形式的摘要、润色、纠错或删减。
    2. **严格顺序**：输出的 JSON 数组元素必须严格按照原文的段落/表格/公式出现顺序排列，绝不可打乱顺序或归类聚合。
    3. **完整性**：必须包含原文的所有信息，不要遗漏任何段落、表格或公式。
    4. **JSON 格式安全**：
       - 内容中的反斜杠 `\` 必须转义为 `\\\\`。
       - 内容中的双引号 `"` 必须转义为 `\\"`。
       - 确保所有字符串均符合 JSON 标准。

    请识别以下内容元素，并映射为对应的 type：
    1. "title": 文档的主标题（通常位于开头，概括全文）。
    2. "heading": 章节标题。必须包含 "level" 字段 (整数 1-3)。
    3. "paragraph": 普通正文段落。
    4. "list_item": 列表项（无序或有序列表）。
    5. "table": 表格数据。必须包含 "rows" 字段，二维数组格式 (List of List of Strings)。
       - **特别说明**：遇到 Markdown 格式表格（即包含 `|` 分隔符的文本块）时，必须解析为 `table` 类型，严禁保留为 `paragraph`。
    6. "formula": 数学公式，内容必须是标准 LaTeX 格式（不含首尾的 $ 符号）。

    输出格式要求：
    - 必须且只能输出一个 JSON 数组 (List of Objects)。
    - JSON 对象字段：
      - "type": (string) 上述类型之一。
      - "content": (string) 文本内容。对于 formula 类型，此处为 LaTeX 代码。
      - "level": (int, 可选) 仅当 type 为 heading 时必须存在。
      - "rows": (List[List[str]], 可选) 仅当 type 为 table 时必须存在。代表表格的行与列。
    
    防御性指令：
    - 不要包含任何 Markdown 代码块标记（如 ```json 或 ```）。
    - 不要包含任何解释性文字（如 "这是解析后的结果..."）。
    - 如果文本为空或无法解析，返回空数组 []。
    - 确保 JSON 格式合法。
    """

    # -----------------------
    # 4. LLM Call
    # -----------------------
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": raw_text}
            ],
            temperature=0.1, # 低温度以保证格式稳定
            max_tokens=4000
        )
        
        result_content = response.choices[0].message.content.strip()

    except Exception as e:
        print(f"[LLM Parser] API 调用失败: {e}")
        return []

    # -----------------------
    # 5. Parsing & Validation
    # -----------------------
    # 防御性清洗：去除可能存在的 Markdown 代码块包裹
    # 即使 Prompt 说了不要，模型偶尔还是会加，手动处理最保险
    if result_content.startswith("```"):
        # 移除开头的 ```json 或 ```
        result_content = re.sub(r"^```[a-zA-Z]*\n?", "", result_content)
        # 移除结尾的 ```
        result_content = re.sub(r"\n?```$", "", result_content)
    
    result_content = result_content.strip()

    try:
        data = json.loads(result_content)
        
        # 简单校验数据结构
        if not isinstance(data, list):
            print("[LLM Parser] 解析失败: LLM 返回的不是 JSON 列表。")
            return []
            
        # Post-process
        data = _post_process_markdown_tables(data)
        return data

    except json.JSONDecodeError as e:
        print(f"[LLM Parser] JSON 解码失败: {e}")
        # 尝试自动修复转义字符问题
        try:
            # 查找所有不合法的转义序列 (即 \ 后面不是 " \ / b f n r t u)
            # 这是一个常见的 LLM JSON 生成错误，特别是处理 Windows 路径或 LaTeX 公式时
            fixed_content = re.sub(r'\\(?![/u"\\bfnrt])', r'\\\\', result_content)
            data = json.loads(fixed_content)
            print(f"[LLM Parser] 自动修复 JSON 转义成功。")
            
            # Post-process
            data = _post_process_markdown_tables(data)
            return data
        except Exception as e2:
            print(f"[LLM Parser] 自动修复失败: {e2}")
            print(f"[LLM Parser] 原始返回内容 (前100字符): {result_content[:100]}...")
            return []

def _post_process_markdown_tables(data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    后处理：检查是否有被误识别为 paragraph 的 Markdown 表格，并进行转换。
    """
    for i, item in enumerate(data):
        if item.get('type') == 'paragraph':
            content = item.get('content', '').strip()
            # 简单判定：包含换行且每行都包含 | (至少2行)
            lines = [l.strip() for l in content.split('\n') if l.strip()]
            
            if len(lines) >= 2 and all('|' in line for line in lines):
                try:
                    rows = []
                    for line in lines:
                        # 去掉首尾可能的 |
                        cleaned_line = line.strip()
                        if cleaned_line.startswith('|'): cleaned_line = cleaned_line[1:]
                        if cleaned_line.endswith('|'): cleaned_line = cleaned_line[:-1]
                        
                        # 分割单元格
                        cells = [c.strip() for c in cleaned_line.split('|')]
                        
                        # 忽略 Markdown 分隔行 (如 ---|--- 或 :---:)
                        # 特征：只包含 - : | 空格
                        if re.match(r'^[\s\-\:|]+$', line):
                            continue
                            
                        rows.append(cells)
                    
                    if len(rows) >= 1:
                        data[i] = {
                            "type": "table", 
                            "rows": rows
                        }
                        print(f"[LLM Parser] Post-process: Detected missed Markdown table.")
                except Exception as ex:
                    print(f"[LLM Parser] Table post-process warning: {ex}")
    return data

def generate_summary(raw_text: str, api_key: str = None, base_url: str = None, model: str = "gpt-3.5-turbo") -> str:
    """
    生成文本的简要总结。
    """
    if not api_key:
        return "【演示总结】本文主要讨论了 SmartDoc-AI 的核心功能，包括渲染引擎、LLM 解析及前端交互的实现细节。（这是 Mock 模式下的自动回复）"
    
    if OpenAI is None:
        return "Error: OpenAI library not installed."

    client = OpenAI(api_key=api_key, base_url=base_url)
    
    prompt = f"请用精炼的语言（100字以内）总结以下文本的主要内容，提取关键信息：\n\n{raw_text[:2000]}" # 截断以防过长

    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "user", "content": prompt}
            ],
            temperature=0.5,
            max_tokens=200
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"总结生成失败: {str(e)}"


if __name__ == "__main__":
    # 简单的本地测试
    print("Testing Mock Mode:")
    mock_data = parse_text_with_llm("test content")
    print(json.dumps(mock_data, ensure_ascii=False, indent=2))