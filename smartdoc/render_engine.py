import re
from typing import List, Dict, Any, Optional, Union
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.oxml.ns import qn
from docx.oxml import parse_xml
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.text.paragraph import Paragraph
from docx.text.run import Run
import latex2mathml.converter
from mathml2omml import convert as convert_mathml_to_omml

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
        """
        run.font.name = font_name
        rPr = run._element.get_or_add_rPr()
        rFonts = rPr.get_or_add_rFonts()
        rFonts.set(qn('w:eastAsia'), font_name)

    def _render_formula_omml(self, paragraph: Paragraph, latex_content: str):
        """
        将 LaTeX 转换为 OMML 并插入段落。
        """
        try:
            # 1. LaTeX -> MathML
            mathml = latex2mathml.converter.convert(latex_content)
            
            # 2. MathML -> OMML (XML String)
            omml_str = convert_mathml_to_omml(mathml)
            
            # 3. 插入到段落
            # Defensive cleaning: sometimes libraries return byte string
            if isinstance(omml_str, bytes):
                omml_str = omml_str.decode('utf-8')

            # Fix Namespace: mathml2omml output often lacks the xmlns definition for 'm' prefix
            if 'xmlns:m' not in omml_str:
                omml_str = omml_str.replace(
                    '<m:oMath', 
                    '<m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"', 
                    1
                )
                omml_str = omml_str.replace(
                    '<m:oMathPara', 
                    '<m:oMathPara xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"', 
                    1
                )
                
            omml_element = parse_xml(omml_str)
            paragraph._p.append(omml_element)
            
        except Exception as e:
            print(f"[Formula Error] {e} | Content: {latex_content[:20]}...")
            # Fallback: Just text
            run = paragraph.add_run(latex_content)
            run.italic = True
            run.font.color.rgb = RGBColor(255, 0, 0) # Red to indicate error, or just gray

    def _apply_paragraph_style(self, paragraph: Paragraph, style_data: Dict[str, Any]):
        """
        将样式配置应用到段落及其 Run 上。
        """
        align_map = {
            'left': WD_ALIGN_PARAGRAPH.LEFT,
            'center': WD_ALIGN_PARAGRAPH.CENTER,
            'right': WD_ALIGN_PARAGRAPH.RIGHT,
            'justify': WD_ALIGN_PARAGRAPH.JUSTIFY
        }
        align_str = style_data.get('align', 'left').lower()
        if align_str in align_map:
            paragraph.alignment = align_map[align_str]

        if 'line_spacing' in style_data:
            paragraph.paragraph_format.line_spacing = style_data['line_spacing']
        
        if 'space_before' in style_data:
            paragraph.paragraph_format.space_before = Pt(style_data['space_before'])
        else:
            paragraph.paragraph_format.space_before = Pt(0)
            
        if 'space_after' in style_data:
            paragraph.paragraph_format.space_after = Pt(style_data['space_after'])
        else:
            paragraph.paragraph_format.space_after = Pt(6)

        if 'first_line_indent' in style_data:
            paragraph.paragraph_format.first_line_indent = Pt(style_data['first_line_indent'])

    def _apply_run_style(self, run: Run, style_data: Dict[str, Any]):
        """
        应用字体、字号、颜色、粗体等样式到 Run。
        """
        font_name = style_data.get('font', '宋体')
        self.set_chinese_font(run, font_name)
        
        if 'size' in style_data:
            run.font.size = Pt(style_data['size'])
            
        color_hex = style_data.get('color')
        if color_hex:
            rgb = self.hex_to_rgb(color_hex)
            if rgb:
                run.font.color.rgb = rgb
                
        if 'bold' in style_data:
            run.font.bold = style_data['bold']

    def create_document(self, structure_data: List[Dict[str, Any]], style_config: Dict[str, Any]) -> Document:
        """
        主逻辑：根据结构化数据和样式配置生成 Document 对象。
        """
        self.doc = Document()
        
        key_mapping = {
            'paragraph': 'body',
            'list_item': 'body'
        }

        for item in structure_data:
            item_type = item.get('type', 'paragraph')
            content = item.get('content', '')
            
            config_key = item_type
            if config_key not in style_config and config_key in key_mapping:
                config_key = key_mapping[config_key]
                
            current_style = style_config.get(config_key, {})
            
            if item_type == 'title':
                p = self.doc.add_heading(level=0)
                # Title special handling handled by runs below
                
            elif item_type == 'heading':
                level = item.get('level', 1)
                level = max(1, min(9, level))
                p = self.doc.add_heading(level=level)

            elif item_type == 'table':
                rows_data = item.get('rows', [])
                if rows_data and len(rows_data) > 0:
                    num_rows = len(rows_data)
                    num_cols = len(rows_data[0])
                    table = self.doc.add_table(rows=num_rows, cols=num_cols)
                    table.style = 'Table Grid'
                    table.autofit = True 

                    for r_idx, row_data in enumerate(rows_data):
                        row_cells = table.rows[r_idx].cells
                        # Header Row Styling (First Row)
                        is_header = (r_idx == 0)
                        
                        for c_idx, cell_text in enumerate(row_data):
                            if c_idx < len(row_cells):
                                cell = row_cells[c_idx]
                                cell_p = cell.paragraphs[0]
                                
                                # Center align for headers
                                if is_header:
                                    cell_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                                    # Optional: Shading could be added here via OXML, 
                                    # but bold + center is usually enough for "Better".
                                else:
                                    cell_p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                                
                                cell_run = cell_p.add_run(str(cell_text))
                                
                                # Apply Body Style but override bold for header
                                body_style = style_config.get('body', {}).copy()
                                if is_header:
                                    body_style['bold'] = True
                                    body_style['size'] = body_style.get('size', 12) # Same size or slightly larger
                                
                                self._apply_run_style(cell_run, body_style)
                continue
            
            elif item_type == 'formula':
                # OMML Formula Rendering
                p = self.doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER # Center the equation
                self._render_formula_omml(p, content)
                continue

            else:
                p = self.doc.add_paragraph()

            # Apply paragraph formatting
            self._apply_paragraph_style(p, current_style)

            # Add text run
            run = p.add_run(content)
            self._apply_run_style(run, current_style)

        return self.doc

if __name__ == "__main__":
    pass