# SmartDoc AI 📄

SmartDoc AI 是一个基于 Python 的智能文档排版引擎。它利用 LLM (如 Qwen/DeepSeek/GPT) 深度理解非结构化文本的语义结构，并结合 `python-docx` 渲染引擎，一键生成排版完美、符合企业标准的 Word 文档。

![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=Streamlit&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)

## ✨ 核心特性

*   **🤖 语义结构分析**: 自动识别标题、章节、列表、正文，不依赖死板的正则匹配。
*   **🎨 风格/模板克隆**: 支持上传现有 Word 文档，自动提取其字体、字号、颜色等样式配置。
*   **🖌️ 企业级排版**: 支持首行缩进、段前段后间距、中文字体底层优化（解决 Word 中文字体显示问题）。
*   **📝 零内容篡改**: 严格的 Prompt 约束，确保 AI 只做排版，不改原文。
*   **👁️ 所见即所得**: 提供结构化预览和 AI 自动摘要功能。

## 🛠️ 安装与运行

1.  **克隆项目**
    ```bash
    git clone https://github.com/sunshinezmyg/SmartDoc-AI.git
    cd SmartDoc-AI
    ```

2.  **安装依赖**
    ```bash
    pip install -r requirements.txt
    ```

3.  **启动应用**
    ```bash
    streamlit run app.py
    ```

## ⚙️ 配置说明

启动后，在网页顶部输入您的 LLM API 信息：
*   **API Key**: 支持 OpenAI 格式的 Key (如 DeepSeek, Qwen/DashScope)。
*   **Base URL**: 如果使用国内模型，请填入对应的兼容端点（如 `https://dashscope.aliyuncs.com/compatible-mode/v1`）。

> **隐私提示**: 您的 API Key 仅保存在本地 `config.json` 中（该文件已被 gitignore），不会上传到云端。

## 📂 项目结构

*   `app.py`: Streamlit 前端主程序入口。
*   `smartdoc/`: 核心源码包
    *   `__init__.py`: 包定义与导出。
    *   `render_engine.py`: 封装 `python-docx` 的底层渲染逻辑。
    *   `llm_parser.py`: 负责与 LLM 交互和 JSON 数据清洗。
    *   `utils.py`: 文件读取与样式提取工具集。
*   `requirements.txt`: 项目依赖列表。

## License

MIT License