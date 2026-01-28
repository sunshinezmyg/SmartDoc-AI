import re
from typing import List, Dict, Any, Optional, Union
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.text.paragraph import Paragraph
from docx.text.run import Run

class DocRenderer:
    """
    文档渲染引擎，负责将结构化数据渲染为 Word 文档 (.docx)。
    """

    def __init__(self):
        self.doc = Document()

    @staticmethod
    def hex_to_rgb(hex_str: str) -> Optional[RGBColor]:
        """
        将十六进制颜色字符串转换为 RGBColor 对象。
        支持 '#RRGGBB' 或 'RRGGBB' 格式。
        """
        if not hex_str:
            return None
        
        hex_str = hex_str.lstrip('#')
        if len(hex_str) != 6:
            return None
            
        try:
            r = int(hex_str[0:2], 16)
            g = int(hex_str[2:4], 16)
            b = int(hex_str[4:6], 16)
            return RGBColor(r, g, b)
        except ValueError:
            return None

    @staticmethod
    def set_chinese_font(run: Run, font_name: str):
        """
        设置中文字体。
        这是解决 python-docx 无法正确显示中文字体的关键函数。
        直接操作 OXML 底层元素，设置 w:eastAsia 属性。
        """
        run.font.name = font_name
        # 获取 run 的属性元素
        rPr = run._element.get_or_add_rPr()
        # 获取或创建 rFonts 元素
        rFonts = rPr.get_or_add_rFonts()
        # 设置东亚字体 (w:eastAsia)
        rFonts.set(qn('w:eastAsia'), font_name)

    def _apply_paragraph_style(self, paragraph: Paragraph, style_data: Dict[str, Any]):
        """
        将样式配置应用到段落及其 Run 上。
        """
        # 1. 对齐方式
        align_map = {
            'left': WD_ALIGN_PARAGRAPH.LEFT,
            'center': WD_ALIGN_PARAGRAPH.CENTER,
            'right': WD_ALIGN_PARAGRAPH.RIGHT,
            'justify': WD_ALIGN_PARAGRAPH.JUSTIFY
        }
        align_str = style_data.get('align', 'left').lower()
        if align_str in align_map:
            paragraph.alignment = align_map[align_str]

        # 2. 行间距
        if 'line_spacing' in style_data:
            paragraph.paragraph_format.line_spacing = style_data['line_spacing']
        
        # 3. 段前段后间距
        # 使用 get 获取，允许用户设为 0
        if 'space_before' in style_data:
            paragraph.paragraph_format.space_before = Pt(style_data['space_before'])
        else:
            # 默认段前 0
            paragraph.paragraph_format.space_before = Pt(0)
            
        if 'space_after' in style_data:
            paragraph.paragraph_format.space_after = Pt(style_data['space_after'])
        else:
            # 默认段后 6 (给一点呼吸感)
            paragraph.paragraph_format.space_after = Pt(6)

        # 4. 首行缩进 (单位：字符数，近似转换为 Pt)
        # 假设 1 字符宽约等于 字号大小。为了通用，这里输入单位假设为 Pt 或者 "2字符" 这种逻辑较复杂
        # 我们这里约定 config 里传入的是 "Pt" 数值。
        # 通常 2 字符缩进约等于 24Pt (如果是五号字10.5pt) ~ 21pt
        if 'first_line_indent' in style_data:
            paragraph.paragraph_format.first_line_indent = Pt(style_data['first_line_indent'])

    def _apply_run_style(self, run: Run, style_data: Dict[str, Any]):
        """
        应用字体、字号、颜色、粗体等样式到 Run。
        """
        # 字体名称
        font_name = style_data.get('font', '宋体')
        self.set_chinese_font(run, font_name)
        
        # 字号
        if 'size' in style_data:
            run.font.size = Pt(style_data['size'])
            
        # 颜色
        color_hex = style_data.get('color')
        if color_hex:
            rgb = self.hex_to_rgb(color_hex)
            if rgb:
                run.font.color.rgb = rgb
                
        # 粗体
        if 'bold' in style_data:
            run.font.bold = style_data['bold']

    def create_document(self, structure_data: List[Dict[str, Any]], style_config: Dict[str, Any]) -> Document:
        """
        主逻辑：根据结构化数据和样式配置生成 Document 对象。
        
        :param structure_data: JSON 列表，包含文档内容结构。
        :param style_config: 字典，包含各类型的样式定义。
        :return: 生成的 Document 对象。
        """
        # 重置文档 (或在 init 中创建新的)
        self.doc = Document()
        
        # 建立样式映射 fallback
        # 如果 config 中没有明确对应 type 的样式，尝试使用默认映射
        # 示例映射: 'paragraph' -> 'body'
        key_mapping = {
            'paragraph': 'body',
            'list_item': 'body'
        }

        for item in structure_data:
            item_type = item.get('type', 'paragraph')
            content = item.get('content', '')
            
            # 确定要使用的样式配置键名
            config_key = item_type
            if config_key not in style_config and config_key in key_mapping:
                config_key = key_mapping[config_key]
                
            # 获取该类型的样式配置，如果没有则使用空字典（默认样式）
            current_style = style_config.get(config_key, {})
            
            # 处理不同类型的元素
            if item_type == 'title':
                # 添加标题段落 (使用内置 Title 样式作为基础，再覆盖格式)
                p = self.doc.add_heading(level=0)
                # 清除默认内容，手动添加 Run 以便控制格式
                # add_heading 默认会加文字，如果不传 text 参数则为空
                # 但我们需要完全控制 Run 的样式，所以最好是 add_paragraph 然后设 style
                # 或者用 add_heading('') 然后 add_run
                pass  # 已经在 p 创建时处理
                
            elif item_type == 'heading':
                level = item.get('level', 1)
                # 限制 level 在 1-9 之间
                level = max(1, min(9, level))
                p = self.doc.add_heading(level=level)
                
            else:
                # 默认为普通段落
                p = self.doc.add_paragraph()

            # 应用段落级样式 (对齐、间距)
            self._apply_paragraph_style(p, current_style)

            # 添加内容 Run 并应用字符级样式 (字体、颜色、大小)
            # 注意：对于 Heading/Title，add_heading 可能会自动创建 Run，
            # 这里我们为了精确控制，最好清空原有 Run 或追加新的 Run。
            # 简单起见，我们直接在这个段落里 add_run
            
            # 如果是 Heading/Title 且我们想完全覆盖样式，
            # 需要注意 add_heading 产生的段落可能已有默认样式。
            # 自定义样式直接覆盖在 Run 上通常优先级更高。
            
            run = p.add_run(content)
            self._apply_run_style(run, current_style)

        return self.doc

if __name__ == "__main__":
    # 测试代码
    renderer = DocRenderer()
    
    # 模拟数据
    data = [
        {"type": "title", "content": "项目周报"},
        {"type": "heading", "level": 1, "content": "一、进展汇总"},
        {"type": "paragraph", "content": "本周完成了渲染引擎核心模块的开发。"},
        {"type": "heading", "level": 2, "content": "1.1 核心功能"},
        {"type": "paragraph", "content": "实现了中文字体完美支持。"}
    ]
    
    # 模拟配置
    config = {
        "title": {"font": "微软雅黑", "size": 24, "color": "#000000", "align": "center", "bold": True},
        "heading": {"font": "黑体", "size": 16, "color": "#444444", "bold": True, "space_after": 12},
        "body": {"font": "宋体", "size": 12, "color": "#333333", "line_spacing": 1.5}
    }
    
    doc = renderer.create_document(data, config)
    doc.save("test_output.docx")
    print("测试文档已生成: test_output.docx")
