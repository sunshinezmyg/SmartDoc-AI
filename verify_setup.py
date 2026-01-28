from render_engine import DocRenderer
import json

def run_local_test():
    print("开始本地逻辑验证...")
    
    # 模拟 LLM 解析后的结构化数据
    mock_structure = [
        {"type": "title", "content": "关于 AI 自动排版系统的技术报告"},
        {"type": "paragraph", "content": "本文档由 SmartDoc-AI 自动生成，用于展示核心渲染引擎的能力。"},
        {"type": "heading", "level": 1, "content": "一、核心技术特性"},
        {"type": "paragraph", "content": "1. 完美支持中文字体：解决了 python-docx 默认无法设置宋体、微软雅黑等东亚字体的痛点。"},
        {"type": "list_item", "content": "底层 OXML 注入技术"},
        {"type": "list_item", "content": "RGB 颜色精确映射"},
        {"type": "heading", "level": 2, "content": "1.1 样式控制细节"},
        {"type": "paragraph", "content": "用户可以自定义字号、行间距以及段落对齐方式，实现所见即所得的排版效果。"}
    ]
    
    # 样式配置
    style_config = {
        "title": {"font": "微软雅黑", "size": 26, "color": "#2E75B6", "align": "center", "bold": True},
        "heading": {"font": "黑体", "size": 16, "color": "#C00000", "bold": True, "space_after": 10},
        "body": {"font": "宋体", "size": 11, "color": "#000000", "line_spacing": 1.5}
    }
    
    # 渲染
    renderer = DocRenderer()
    doc = renderer.create_document(mock_structure, style_config)
    
    output_file = "final_test.docx"
    doc.save(output_file)
    print(f"✅ 验证成功！已在当前目录生成测试文档: {output_file}")

if __name__ == "__main__":
    run_local_test()
