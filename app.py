import streamlit as st
import io
import json
import pandas as pd
import time
try:
    from smartdoc import (
        DocRenderer,
        parse_text_with_llm,
        read_file_content,
        extract_styles_from_template
    )
except ImportError as e:
    st.error(f"核心模块导入失败: {e}")
    st.stop()

# ----------------------------
# 1. Configuration & State Init
# ----------------------------
st.set_page_config(
    page_title="SmartDoc Pro",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="expanded" 
)

# Init Session State
if 'page' not in st.session_state: st.session_state['page'] = 'home'
if 'parsed_structure' not in st.session_state: st.session_state['parsed_structure'] = None
if 'extracted_style' not in st.session_state: st.session_state['extracted_style'] = {}

# Config File Logic
CONFIG_FILE = "config.json"
def load_config():
    try:
        with open(CONFIG_FILE, "r") as f: return json.load(f)
    except: return {}

def save_config(api_key, base_url, model_name):
    with open(CONFIG_FILE, "w") as f:
        json.dump({"api_key": api_key, "base_url": base_url, "model_name": model_name}, f)

local_cfg = load_config()

# ----------------------------
# 2. Advanced CSS
# ----------------------------
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Noto+Sans+SC:wght@400;500;700;900&display=swap');

    .stApp {
        background-color: #F0F7FF; 
        font-family: 'Plus Jakarta Sans', 'Noto Sans SC', sans-serif;
    }
    
    @keyframes fadeInUp {
        from { opacity: 0; transform: translateY(10px); }
        to { opacity: 1; transform: translateY(0); }
    }
    .animate-enter {
        animation: fadeInUp 0.4s ease-out forwards;
    }

    /* Navbar */
    .nav-container {
        padding: 0.8rem 2rem;
        background: linear-gradient(135deg, rgba(255, 255, 255, 0.95) 0%, rgba(248, 250, 252, 0.95) 100%);
        backdrop-filter: blur(12px);
        border-bottom: 2px solid transparent;
        border-image: linear-gradient(90deg, #3B82F6, #8B5CF6, #EC4899) 1;
        margin-bottom: 0.5rem;
        box-shadow: 0 2px 10px rgba(59, 130, 246, 0.1);
    }

    /* Panels */
    .panel-card {
        background: linear-gradient(135deg, #FFFFFF 0%, #FAFBFC 100%);
        border: 1px solid rgba(226, 232, 240, 0.6);
        border-radius: 16px;
        padding: 1.8rem;
        height: 100%;
        box-shadow: 0 8px 32px rgba(59, 130, 246, 0.12), 0 2px 8px rgba(0, 0, 0, 0.04);
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    .panel-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 12px 40px rgba(59, 130, 246, 0.18), 0 4px 12px rgba(0, 0, 0, 0.08);
        border-color: rgba(59, 130, 246, 0.3);
    }
    .panel-header {
        font-weight: 800;
        font-size: 1.35rem;
        color: #0F172A;
        margin-bottom: 1.2rem;
        display: flex; justify-content: space-between; align-items: center;
        padding-bottom: 0.8rem;
        background: linear-gradient(90deg, #3B82F6, #8B5CF6);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        border-bottom: 2px solid transparent;
        border-image: linear-gradient(90deg, #3B82F6 0%, #E0E7FF 100%) 1;
    }
    
    /* Input Area */
    .stTextArea textarea {
        border-radius: 12px;
        border: 2px solid #E2E8F0;
        font-size: 1.15rem;
        font-family: 'Noto Sans SC', sans-serif;
        padding: 1rem;
        transition: all 0.3s ease;
        background: linear-gradient(135deg, #FFFFFF 0%, #F8FAFC 100%);
    }
    .stTextArea textarea:focus {
        border-color: #3B82F6;
        box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.15), 0 4px 12px rgba(59, 130, 246, 0.1);
        transform: scale(1.01);
        background: #FFFFFF;
    }

    /* Preview Paper */
    .paper-preview {
        background: linear-gradient(135deg, #FFFFFF 0%, #FEFEFE 100%);
        padding: 3rem;
        height: 700px;
        overflow-y: auto;
        border-radius: 16px;
        box-shadow: 0 10px 40px rgba(0, 0, 0, 0.1), inset 0 1px 0 rgba(255, 255, 255, 0.9);
        font-family: 'Times New Roman', serif;
        border: 1px solid rgba(226, 232, 240, 0.5);
    }

    /* Streamlit Overrides */
    .stButton > button { 
        border-radius: 12px; 
        font-weight: 700; 
        font-size: 1.15rem;
        padding: 0.7rem 1.5rem;
        color: #FFFFFF;
        background: linear-gradient(135deg, #3B82F6 0%, #2563EB 100%);
        border: none;
        box-shadow: 0 4px 12px rgba(59, 130, 246, 0.3);
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1); 
    }
    .stButton > button:hover { 
        transform: translateY(-2px) scale(1.02); 
        background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%);
        box-shadow: 0 8px 20px rgba(59, 130, 246, 0.4); 
    }
    .stButton > button:active { 
        transform: translateY(0) scale(0.98); 
    }
    div[data-testid="stExpander"] details {
        border: 2px solid rgba(226, 232, 240, 0.8);
        border-radius: 10px;
        background: linear-gradient(135deg, #F8FAFC 0%, #FFFFFF 100%);
        margin-bottom: 0.8rem;
        transition: all 0.3s ease;
    }
    div[data-testid="stExpander"] details:hover {
        border-color: rgba(59, 130, 246, 0.5);
        box-shadow: 0 4px 12px rgba(59, 130, 246, 0.1);
    }
    /* Caption styling */
    .stCaption {
        font-size: 1rem;
        font-weight: 600;
        color: #475569;
        margin-top: 1rem;
        margin-bottom: 0.6rem;
    }
    
    /* Primary button styling for download */
    .stDownloadButton > button {
        background: linear-gradient(135deg, #10B981 0%, #059669 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
        font-weight: 700 !important;
        font-size: 1.15rem !important;
        padding: 0.7rem 1.5rem !important;
        border-radius: 12px !important;
        box-shadow: 0 4px 12px rgba(16, 185, 129, 0.3) !important;
    }
    .stDownloadButton > button:hover {
        background: linear-gradient(135deg, #059669 0%, #047857 100%) !important;
        box-shadow: 0 8px 20px rgba(16, 185, 129, 0.4) !important;
        transform: translateY(-2px) !important;
    }
    .stDownloadButton > button:disabled {
        background: linear-gradient(135deg, #9CA3AF 0%, #6B7280 100%) !important;
        color: #D1D5DB !important;
        cursor: not-allowed !important;
        box-shadow: none !important;
    }
</style>
""", unsafe_allow_html=True)

# ----------------------------
# 3. Router & Navigation
# ----------------------------

def navigate_to(page):
    st.session_state['page'] = page
    st.rerun()

def render_navbar():
    with st.container():
        c1, c2 = st.columns([1, 4])
        with c1:
            st.markdown('<div style="font-size:1.6rem; font-weight:900; color:#0F172A; display:flex; align-items:center; gap:8px;"><span>🔷</span> SmartDoc</div>', unsafe_allow_html=True)
        with c2:
            col_spacer, col_home, col_work, col_set = st.columns([5, 1, 1, 1])
            with col_home:
                if st.button("产品首页", key="nav_home"): navigate_to('home')
            with col_work:
                if st.button("创作中心", key="nav_work"): navigate_to('workspace')
            with col_set:
                if st.button("设置", key="nav_set"): navigate_to('settings')

# ----------------------------
# 4. View: Workspace (3-Column Layout)
# ----------------------------
def view_workspace():
    st.markdown('<div class="animate-enter">', unsafe_allow_html=True)
    
    # Optimized Layout: Style (Left) | Input (Center) | Preview (Right)
    col_style, col_input, col_preview = st.columns([1.3, 1.2, 1.5], gap="medium")

    # --- COLUMN 1: STYLE SETTINGS (Left) ---
    with col_style:
        st.markdown('''
        <div class="panel-card">
            <div class="panel-header" style="border-bottom:none;">🎨 排版控制台</div>
        ''', unsafe_allow_html=True)
        
        # 1. Presets
        st.markdown('<p style="font-size:1rem; font-weight:600; color:#475569; margin:1rem 0 0.6rem 0;">核心预设</p>', unsafe_allow_html=True)
        PRESETS = {
            "政务公文 (GB/T 9704)": {
                "title": {"font": "方正小标宋简体", "size": 36, "color": "#000000", "align": "center", "bold": False}, 
                "heading": {"font": "黑体", "size": 16, "color": "#000000", "bold": False, "space_before": 28, "space_after": 0},
                "body": {"font": "仿宋_GB2312", "size": 16, "color": "#000000", "line_spacing": 1.5, "first_line_indent": 32}
            },
            "高校论文 (Academic)": {
                "title": {"font": "黑体", "size": 22, "color": "#000000", "align": "center", "bold": True}, 
                "heading": {"font": "黑体", "size": 14, "color": "#000000", "bold": True, "space_before": 12, "space_after": 6},
                "body": {"font": "宋体", "size": 12, "color": "#000000", "line_spacing": 1.5, "first_line_indent": 24} 
            },
            "通用商务 (Business)": {
                "title": {"font": "微软雅黑", "size": 26, "color": "#1F2329", "align": "left", "bold": True},
                "heading": {"font": "微软雅黑", "size": 14, "color": "#333333", "bold": True, "space_before": 18, "space_after": 12},
                "body": {"font": "微软雅黑", "size": 10.5, "color": "#333333", "line_spacing": 1.25, "first_line_indent": 0}
            }
        }
        sel_preset = st.selectbox("选择标准", list(PRESETS.keys()), label_visibility="collapsed")
        curr = PRESETS[sel_preset]

        # 2. Template Extraction
        st.markdown('<p style="font-size:1rem; font-weight:600; color:#475569; margin:1rem 0 0.6rem 0;">高级功能</p>', unsafe_allow_html=True)
        with st.expander("📄 模板克隆 (Clone Style)"):
            u_tpl = st.file_uploader("上传 .docx", type=["docx"], key="style_upload")
            if u_tpl and st.button("提取样式"):
                try:
                    ext_style = extract_styles_from_template(u_tpl)
                    st.session_state['extracted_style'] = ext_style
                    st.success("样式已提取")
                except: st.error("提取失败")

        # 3. Fine Tuning
        st.markdown('<p style="font-size:1rem; font-weight:600; color:#475569; margin:1rem 0 0.6rem 0;">参数微调</p>', unsafe_allow_html=True)
        
        # Priority Logic
        def get_val(cat, key):
            if cat in st.session_state['extracted_style'] and key in st.session_state['extracted_style'][cat]:
                return st.session_state['extracted_style'][cat][key]
            return curr[cat].get(key)
        
        fonts = ['微软雅黑', '宋体', '黑体', '楷体', '仿宋', '仿宋_GB2312', '方正小标宋简体', 'Arial', 'Times New Roman']
        def safe_font(f): return f if f in fonts else fonts[0]

        with st.expander("📝 标题 (Title)"):
            t_font = st.selectbox("字体", fonts, index=fonts.index(safe_font(get_val('title', 'font'))), key="tf")
            t_size = st.number_input("字号", 12, 72, int(get_val('title', 'size')), key="ts")
            t_bold = st.checkbox("加粗", get_val('title', 'bold'), key="tb")
            t_align = st.selectbox("对齐", ["center", "left", "right"], index=["center", "left", "right"].index(get_val('title', 'align')), key="ta")

        with st.expander("📑 章节 (Heading)"):
            h_font = st.selectbox("字体", fonts, index=fonts.index(safe_font(get_val('heading', 'font'))), key="hf")
            h_size = st.number_input("字号", 9, 48, int(get_val('heading', 'size')), key="hs")
            h_bold = st.checkbox("加粗", get_val('heading', 'bold'), key="hb")
            h_sb = st.slider("段前距", 0, 50, int(get_val('heading', 'space_before')), key="hsb")

        with st.expander("📄 正文 (Body)"):
            b_font = st.selectbox("字体", fonts, index=fonts.index(safe_font(get_val('body', 'font'))), key="bf")
            b_size = st.number_input("字号", 8, 24, int(get_val('body', 'size')), key="bs")
            b_lines = st.slider("行距", 1.0, 3.0, float(get_val('body', 'line_spacing')), key="bl")
            b_indent = st.slider("缩进", 0, 50, int(get_val('body', 'first_line_indent')), key="bi")
            
        final_config = {
            "title": {"font": t_font, "size": t_size, "color": "#000000", "align": t_align, "bold": t_bold},
            "heading": {"font": h_font, "size": h_size, "color": "#000000", "bold": h_bold, "space_before": h_sb, "space_after": 6},
            "body": {"font": b_font, "size": b_size, "color": "#000000", "line_spacing": b_lines, "first_line_indent": b_indent}
        }
        
        st.markdown("<br>", unsafe_allow_html=True)
        if st.session_state.get('parsed_structure'):
            renderer = DocRenderer()
            doc = renderer.create_document(st.session_state['parsed_structure'], final_config)
            bio = io.BytesIO()
            doc.save(bio)
            bio.seek(0)
            st.download_button(f"📥 导出 Word", data=bio, file_name="SmartDoc_Output.docx", mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document", use_container_width=True)
        else:
            st.button("📥 导出 Word", disabled=True, use_container_width=True)
        
        st.markdown('</div>', unsafe_allow_html=True)

    # --- COLUMN 2: INPUT & UPLOAD (Center) ---
    with col_input:
        st.markdown('''
        <div class="panel-card">
            <div class="panel-header" style="border-bottom:none;">📄 输入源</div>
        ''', unsafe_allow_html=True)
        
        # Tabs for Text vs File
        tab1, tab2 = st.tabs(["文本编辑", "文件导入"])
        
        with tab1:
            raw_text = st.text_area("Input", height=500, placeholder="在此输入文档内容...", label_visibility="collapsed")
        
        with tab2:
            st.info("支持格式: .md, .txt, .docx")
            uploaded_file = st.file_uploader("选择文件", type=['md','txt','docx'], label_visibility="collapsed")
            if uploaded_file:
                ext = "." + uploaded_file.name.split('.')[-1]
                content = read_file_content(uploaded_file, ext)
                if content:
                    raw_text = content # Override text input if file loaded
                    st.success(f"已加载: {uploaded_file.name}")
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        if st.button("✨ 智能语义解析", type="primary", use_container_width=True):
            if not local_cfg.get("api_key"): st.error("请先在设置页配置 API Key")
            elif not raw_text: st.warning("内容为空")
            else:
                with st.spinner("AI 引擎正在重构文档结构..."):
                    structure = parse_text_with_llm(raw_text, local_cfg.get("api_key"), local_cfg.get("base_url"), local_cfg.get("model_name"))
                    st.session_state['parsed_structure'] = structure
                    st.rerun()
                    
        if st.button("🗑️ 清空", use_container_width=True):
            st.session_state['parsed_structure'] = None
            st.rerun()
        
        st.markdown('</div>', unsafe_allow_html=True)


    # --- COLUMN 3: PREVIEW (Right) ---
    with col_preview:
        st.markdown('<div class="panel-header" style="border-bottom:none; margin-bottom:1rem;">👁️ 效果预览</div>', unsafe_allow_html=True)
        
        structure = st.session_state.get('parsed_structure')
        if structure:
            # Construct a single HTML block to ensure containment
            full_html = '<div class="paper-preview">'
            
            for item in structure:
                itype = item.get('type')
                content = item.get('content')
                
                # Apply scaling factor to match "larger interface" request
                scale = 1.1 
                
                if itype == 'title':
                    s_size = int(t_size * scale)
                    full_html += f"<div style='text-align:{t_align}; font-size:{s_size}px; font-weight:{'bold' if t_bold else 'normal'}; margin-bottom:28px; font-family:{t_font},serif; line-height:1.2; color:#000;'>{content}</div>"
                elif itype == 'heading':
                    s_size = int(h_size * scale * 1.1)
                    full_html += f"<div style='font-size:{s_size}px; font-weight:{'bold' if h_bold else 'normal'}; margin-top:{h_sb}px; margin-bottom:12px; font-family:{h_font},serif; line-height:1.4; color:#000;'>{content}</div>"
                elif itype == 'paragraph':
                    s_size = int(b_size * scale + 2)
                    full_html += f"<div style='font-size:{s_size}px; line-height:{b_lines}; text-indent:{b_indent}px; margin-bottom:10px; font-family:{b_font},serif; color:#000;'>{content}</div>"
                elif itype == 'list_item':
                    s_size = int(b_size * scale + 2)
                    full_html += f"<div style='margin-left:20px; font-size:{s_size}px; font-family:{b_font},serif; color:#000;'>• {content}</div>"
                elif itype == 'table':
                    rows = item.get('rows', [])
                    if rows:
                        df = pd.DataFrame(rows[1:], columns=rows[0])
                        table_html = df.to_html(index=False, border=0, classes='preview-table')
                        full_html += f"<div style='margin: 16px 0;'>{table_html}</div>"
                elif itype == 'formula':
                    # Latex is hard to render inside raw HTML in Streamlit without breaking the container.
                    # We use a code-like style for now to keep it inside.
                    full_html += f"<div style='background:#f1f5f9; padding:8px; border-radius:4px; font-family:monospace; margin:8px 0; color:#333;'>{content}</div>"

            full_html += "</div>"
            
            # Inject Table CSS
            st.markdown("""
            <style>
                .preview-table { width: 100%; border-collapse: collapse; font-size: 0.9em; font-family: sans-serif; }
                .preview-table th { background-color: #f8f9fa; font-weight: bold; border: 1px solid #dee2e6; padding: 8px; text-align: left; }
                .preview-table td { border: 1px solid #dee2e6; padding: 8px; }
                .preview-table tr:nth-child(even) { background-color: #f8f9fa; }
            </style>
            """, unsafe_allow_html=True)
            
            st.markdown(full_html, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div class="paper-preview" style="display:flex; justify-content:center; align-items:center; color:#94a3b8;">
                <div style="text-align:center;">
                    <div style="font-size:3rem; margin-bottom:1rem;">📄</div>
                    <div>等待解析...<br>请在中间输入内容并点击“智能语义解析”</div>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
        st.markdown('</div>', unsafe_allow_html=True)

# ----------------------------
# 5. Other Views
# ----------------------------
def view_home():
    st.markdown("""
    <div class="animate-enter" style="text-align:center; padding: 4rem 1rem;">
        <h1 style="font-size:3.5rem; font-weight:900; color:#0F172A; margin-bottom:1.5rem;">
            重塑文档排版体验<br><span style="color:#3B82F6;">从语义理解开始</span>
        </h1>
        <p style="font-size:1.25rem; color:#475569; max-width:700px; margin:0 auto 2.5rem auto;">
            SmartDoc Pro 是一款基于大语言模型的智能排版引擎。像专家一样理解文档，自动处理公文、论文格式。
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Feature Introduction Section
    st.markdown("""
    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 1.5rem; padding: 2rem 0; margin-bottom: 3rem;">
        <div class="panel-card" style="text-align: center;">
            <div style="font-size: 2.5rem; margin-bottom: 1rem;">🤖</div>
            <h3 style="margin-bottom: 0.5rem; color: #1E293B; font-size: 1.2rem;">语义结构分析</h3>
            <p style="color: #64748B; font-size: 0.9rem;">利用 LLM 自动识别标题、章节、列表及正文，深度理解文档逻辑。</p>
        </div>
        <div class="panel-card" style="text-align: center;">
            <div style="font-size: 2.5rem; margin-bottom: 1rem;">🎨</div>
            <h3 style="margin-bottom: 0.5rem; color: #1E293B; font-size: 1.2rem;">模板克隆</h3>
            <p style="color: #64748B; font-size: 0.9rem;">上传 Word 即可自动提取其字体、字号等样式配置，实现风格一键迁移。</p>
        </div>
        <div class="panel-card" style="text-align: center;">
            <div style="font-size: 2.5rem; margin-bottom: 1rem;">🖌️</div>
            <h3 style="margin-bottom: 0.5rem; color: #1E293B; font-size: 1.2rem;">企业级排版</h3>
            <p style="color: #64748B; font-size: 0.9rem;">支持首行缩进、精准段间距控制，中文字体优化，符合专业办公标准。</p>
        </div>
        <div class="panel-card" style="text-align: center;">
            <div style="font-size: 2.5rem; margin-bottom: 1rem;">📝</div>
            <h3 style="margin-bottom: 0.5rem; color: #1E293B; font-size: 1.2rem;">零内容篡改</h3>
            <p style="color: #64748B; font-size: 0.9rem;">严格的 Prompt 约束，确保 AI 仅优化排版，绝不擅自修改原文内容。</p>
        </div>
        <div class="panel-card" style="text-align: center;">
            <div style="font-size: 2.5rem; margin-bottom: 1rem;">👁️</div>
            <h3 style="margin-bottom: 0.5rem; color: #1E293B; font-size: 1.2rem;">所见即所得</h3>
            <p style="color: #64748B; font-size: 0.9rem;">提供实时的文档结构化预览，支持 AI 自动摘要，生成效果一目了然。</p>
        </div>
    </div>
    """, unsafe_allow_html=True)

    c1, c2, c3 = st.columns([1, 1, 1])
    with c2:
        if st.button("🚀 立即进入工作台", type="primary", use_container_width=True): navigate_to('workspace')

def view_settings():
    st.markdown('<div class="animate-enter" style="max-width: 600px; margin: 2rem auto;">', unsafe_allow_html=True)
    st.markdown("## ⚙️ 系统设置")
    with st.container():
        k1 = st.text_input("API Key", value=local_cfg.get("api_key", ""), type="password")
        k2 = st.text_input("Base URL", value=local_cfg.get("base_url", "https://dashscope.aliyuncs.com/compatible-mode/v1"))
        k3 = st.text_input("Model Name", value=local_cfg.get("model_name", "qwen-plus"))
        if st.button("保存并生效", type="primary", use_container_width=True):
            save_config(k1, k2, k3)
            st.success("配置已更新")
    st.markdown('</div>', unsafe_allow_html=True)

# ----------------------------
# 6. Main Loop
# ----------------------------
render_navbar()

if st.session_state['page'] == 'home': view_home()
elif st.session_state['page'] == 'workspace': view_workspace()
elif st.session_state['page'] == 'settings': view_settings()
