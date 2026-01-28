import streamlit as st
import io
import json
import time
from smartdoc import (
    DocRenderer,
    parse_text_with_llm,
    generate_summary,
    read_file_content,
    extract_styles_from_template
)

# ----------------------------
# 1. 页面配置与 CSS 注入
# ----------------------------
st.set_page_config(
    page_title="SmartDoc AI Enterprise",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- 自定义 CSS (企业级风格) ---
st.markdown("""
<style>
    /* Google Fonts */
    @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@400;500;700&family=Roboto+Mono:wght@400;500&display=swap');
    
    html, body, [class*="css"]  {
        font-family: 'Noto Sans SC', sans-serif;
    }

    /* 顶部 Banner */
    .header-banner {
        background: linear-gradient(120deg, #2b5876 0%, #4e4376 100%);
        padding: 2rem 2rem;
        border-radius: 0 0 16px 16px;
        color: white;
        margin-bottom: 2rem;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    }
    .header-title {
        font-size: 2.5rem;
        font-weight: 700;
        margin: 0;
    }
    .header-subtitle {
        font-size: 1rem;
        opacity: 0.9;
        margin-top: 0.5rem;
        font-weight: 300;
    }

    /* 卡片容器 */
    .stCard {
        background-color: white;
        padding: 1.5rem;
        border-radius: 12px;
        border: 1px solid #e0e0e0;
        box-shadow: 0 2px 5px rgba(0,0,0,0.05);
        margin-bottom: 1.5rem;
    }

    /* 侧边栏优化 */
    [data-testid="stSidebar"] {
        background-color: #f8f9fa;
        border-right: 1px solid #dee2e6;
    }
    
    /* 状态标签 */
    .badge {
        display: inline-block;
        padding: 0.25em 0.6em;
        font-size: 0.75em;
        font-weight: 700;
        line-height: 1;
        text-align: center;
        white-space: nowrap;
        vertical-align: baseline;
        border-radius: 0.375rem;
        background-color: #e9ecef;
        color: #495057;
    }
    .badge-primary { background-color: #cce5ff; color: #004085; }
    .badge-success { background-color: #d4edda; color: #155724; }
    
    /* 按钮微调 */
    .stButton > button {
        border-radius: 8px;
        height: 3em;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)

# ----------------------------
# 2. 状态管理与配置持久化
# ----------------------------
CONFIG_FILE = "config.json"

def load_config():
    try:
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    except:
        return {}

def save_config(api_key, base_url, model_name):
    with open(CONFIG_FILE, "w") as f:
        json.dump({
            "api_key": api_key,
            "base_url": base_url,
            "model_name": model_name
        }, f)

# 初始化加载
local_cfg = load_config()

if 'extracted_style' not in st.session_state:
    st.session_state['extracted_style'] = {}
if 'parsed_structure' not in st.session_state:
    st.session_state['parsed_structure'] = None

# ----------------------------
# 3. 预设逻辑
# ----------------------------

# 预设风格配置
PRESETS = {
    "默认商务": {
        "title": {"font": "微软雅黑", "size": 24, "color": "#000000", "align": "center", "bold": True},
        "heading": {"font": "黑体", "size": 16, "color": "#333333", "space_before": 12, "space_after": 6},
        "body": {"font": "宋体", "size": 12, "color": "#333333", "line_spacing": 1.5, "first_line_indent": 24}
    },
    "红头公文": {
        "title": {"font": "方正小标宋简体", "size": 36, "color": "#FF0000", "align": "center", "bold": True}, # 模拟
        "heading": {"font": "黑体", "size": 16, "color": "#000000", "space_before": 18, "space_after": 12},
        "body": {"font": "仿宋", "size": 14, "color": "#000000", "line_spacing": 1.8, "first_line_indent": 28}
    },
    "学术论文": {
        "title": {"font": "黑体", "size": 22, "color": "#000000", "align": "center", "bold": True},
        "heading": {"font": "Arial", "size": 14, "color": "#000000", "space_before": 12, "space_after": 6},
        "body": {"font": "Times New Roman", "size": 10.5, "color": "#000000", "line_spacing": 1.25, "first_line_indent": 21}
    }
}

# ----------------------------
# 3. 侧边栏布局
# ----------------------------
with st.sidebar:
    st.image("https://img.icons8.com/color/96/000000/microsoft-word-2019--v2.png", width=64)
    st.markdown("### 样式控制台")
    
    # 3.1 预设选择
    st.markdown("#### 1. 风格预设")
    selected_preset = st.selectbox(
        "选择预设风格", 
        list(PRESETS.keys()), 
        index=0,
        help="💡 预设仅调整字体、字号、颜色、间距等视觉外观，**绝不会修改您的文档原文内容**。"
    )
    current_preset = PRESETS[selected_preset]
    
    # 3.2 模板导入
    st.markdown("#### 2. 模板克隆 (高级)")
    template_file = st.file_uploader("上传 .docx 提取样式", type=["docx"], label_visibility="collapsed")
    if template_file:
        if st.button("🪄 提取样式"):
            with st.spinner("分析中..."):
                extracted = extract_styles_from_template(template_file)
                st.session_state['extracted_style'] = extracted
                st.success("已覆盖当前配置！")

    st.markdown("---")
    
    # 3.3 细节微调 (使用 Expander)
    st.markdown("#### 3. 参数微调")
    
    # 辅助函数：获取值 (优先级: 提取 > 预设)
    def get_val(cat, key):
        if cat in st.session_state['extracted_style'] and key in st.session_state['extracted_style'][cat]:
            return st.session_state['extracted_style'][cat][key]
        return current_preset[cat].get(key)

    font_options = ['微软雅黑', '宋体', '黑体', '楷体', '仿宋', 'Arial', 'Times New Roman']
    def ensure_font(f): return f if f in font_options else font_options[0]

    with st.expander("📝 标题 (Title)"):
        t_font = st.selectbox("字体", font_options, index=font_options.index(ensure_font(get_val('title', 'font'))), key="t_font")
        t_size = st.number_input("字号", 18, 72, int(get_val('title', 'size')), key="t_size")
        t_color = st.color_picker("颜色", get_val('title', 'color'), key="t_color")
        t_align = st.selectbox("对齐", ["center", "left", "right"], index=["center", "left", "right"].index(get_val('title', 'align')), key="t_align")

    with st.expander("📑 章节 (Heading)"):
        h_font = st.selectbox("字体", font_options, index=font_options.index(ensure_font(get_val('heading', 'font'))), key="h_font")
        h_size = st.number_input("字号", 12, 48, int(get_val('heading', 'size')), key="h_size")
        h_color = st.color_picker("颜色", get_val('heading', 'color'), key="h_color")

    with st.expander("📄 正文 (Body)"):
        b_font = st.selectbox("字体", font_options, index=font_options.index(ensure_font(get_val('body', 'font'))), key="b_font")
        b_size = st.number_input("字号", 8, 24, int(get_val('body', 'size')), key="b_size")
        b_lines = st.slider("行距", 1.0, 3.0, float(get_val('body', 'line_spacing')), 0.1, key="b_lines")
        b_indent = st.slider("首行缩进 (Pt)", 0, 48, int(get_val('body', 'first_line_indent')), key="b_indent")

    # 组装最终 Config
    final_config = {
        "title": {"font": t_font, "size": t_size, "color": t_color, "align": t_align, "bold": True},
        "heading": {"font": h_font, "size": h_size, "color": h_color, "bold": True, "space_before": 12, "space_after": 6},
        "body": {"font": b_font, "size": b_size, "color": "#333333", "line_spacing": b_lines, "first_line_indent": b_indent}
    }

# ----------------------------
# 4. 主界面
# ----------------------------

# Top Banner
st.markdown("""
<div class="header-banner">
    <div class="header-title">SmartDoc AI <span style="font-size:0.5em; vertical-align:middle; background:rgba(255,255,255,0.2); padding:2px 8px; border-radius:4px;">Enterprise</span></div>
    <div class="header-subtitle">企业级智能文档重排系统 | 语义分析 · 格式清洗 · 完美输出</div>
</div>
""", unsafe_allow_html=True)

# API Config Bar
with st.container():
    col1, col2, col3, col4 = st.columns([2, 2, 1, 0.6])
    with col1:
        api_key = st.text_input("🔑 API Key", type="password", 
                               value=local_cfg.get("api_key", ""),
                               placeholder="sk-...", help="OpenAI/DashScope API Key")
    with col2:
        base_url = st.text_input("🌐 Base URL", 
                                value=local_cfg.get("base_url", "https://dashscope.aliyuncs.com/compatible-mode/v1"))
    with col3:
        model_name = st.text_input("🤖 Model", value=local_cfg.get("model_name", "qwen-plus"))
    with col4:
        st.write("") # 占位对齐
        st.write("") # 占位对齐
        if st.button("💾 保存", help="记住配置，下次自动填充"):
            save_config(api_key, base_url, model_name)
            st.toast("配置已保存到本地！", icon="💾")

st.markdown("---")

# Main Workspace
col_input, col_process = st.columns([1, 1], gap="medium")

raw_text = ""

# --- Left: Input ---
with col_input:
    st.markdown("### 1. 输入源 (Input)")
    st.markdown('<div class="stCard">', unsafe_allow_html=True) # Start Card
    
    input_tab1, input_tab2 = st.tabs(["📝 文本编辑", "📂 文件导入"])
    
    with input_tab1:
        text_input = st.text_area("直接粘贴文本", height=300, placeholder="在此输入会议纪要、周报草稿等...")
        if text_input: raw_text = text_input
        
    with input_tab2:
        uploaded_file = st.file_uploader("支持 .txt / .md / .docx", type=['txt', 'md', 'docx'])
        if uploaded_file:
            file_ext = "." + uploaded_file.name.split('.')[-1]
            raw_text = read_file_content(uploaded_file, file_ext)
            if raw_text:
                st.info(f"已读取: {uploaded_file.name} ({len(raw_text)} 字符)")
    
    st.markdown('</div>', unsafe_allow_html=True) # End Card
    
    if raw_text:
        if st.button("🔍 分析结构 (Analyze Structure)", use_container_width=True):
            with st.spinner("AI 正在解析文档语义结构..."):
                structure = parse_text_with_llm(raw_text, api_key, base_url, model_name)
                st.session_state['parsed_structure'] = structure
                st.toast("解析完成！请在右侧预览。", icon="✅")

# --- Right: Preview & Output ---
with col_process:
    st.markdown("### 2. 预览与生成 (Preview & Export)")
    st.markdown('<div class="stCard">', unsafe_allow_html=True) # Start Card
    
    if st.session_state['parsed_structure']:
        data = st.session_state['parsed_structure']
        
        # Tabs for Preview
        prev_tab1, prev_tab2 = st.tabs(["👁️ 结构预览", "📊 AI 摘要"])
        
        with prev_tab1:
            st.caption(f"共识别出 {len(data)} 个文档元素")
            # 简单的可视化渲染
            preview_container = st.container(height=300)
            with preview_container:
                for item in data:
                    t = item.get('type')
                    c = item.get('content')
                    if t == 'title':
                        st.markdown(f"# {c}")
                    elif t == 'heading':
                        level = item.get('level', 1)
                        st.markdown(f"{'#' * (level+1)} {c}")
                    elif t == 'list_item':
                        st.markdown(f"- {c}")
                    else:
                        st.markdown(c)
                        
        with prev_tab2:
             if st.button("生成摘要"):
                 with st.spinner("总结中..."):
                     summary = generate_summary(raw_text, api_key, base_url, model_name)
                     st.info(summary)

        st.markdown("---")
        
        # Action Button
        col_act1, col_act2 = st.columns([2, 1])
        with col_act1:
            st.markdown("**准备就绪。** 点击按钮应用左侧样式并导出。")
        with col_act2:
            if st.button("🚀 导出 Word", type="primary", use_container_width=True):
                renderer = DocRenderer()
                doc = renderer.create_document(data, final_config)
                
                doc_io = io.BytesIO()
                doc.save(doc_io)
                doc_io.seek(0)
                
                st.download_button(
                    label="⬇️ 点击下载",
                    data=doc_io,
                    file_name="SmartDoc_Export.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    use_container_width=True,
                    type="primary"
                )
    else:
        st.markdown(
            """
            <div style="text-align: center; padding: 40px; color: #888;">
                <p>Waiting for analysis...</p>
                <small>请先在左侧输入内容并点击“分析结构”</small>
            </div>
            """, unsafe_allow_html=True
        )

    st.markdown('</div>', unsafe_allow_html=True) # End Card

# Footer
st.markdown("---")
st.caption("SmartDoc AI Enterprise © 2026 | Developed by Gemini | Powered by Streamlit & Python-docx")