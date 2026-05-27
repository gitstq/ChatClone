# 🧬 ChatClone

<p align="center">
  <strong>Lightweight AI Chat Persona Training Engine</strong><br>
  轻量级AI聊天分身训练引擎
</p>

<p align="center">
  <a href="#-项目介绍">📖 介绍</a> ·
  <a href="#-核心特性">✨ 特性</a> ·
  <a href="#-快速开始">🚀 快速开始</a> ·
  <a href="#-详细使用指南">📖 指南</a> ·
  <a href="#english">English</a> ·
  <a href="#繁體中文">繁體中文</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9+-blue.svg" alt="Python">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License">
  <img src="https://img.shields.io/badge/GPU-Not_Required-success.svg" alt="Zero GPU">
  <img src="https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg" alt="Cross Platform">
</p>

---

<a id="-项目介绍"></a>
## 🎉 项目介绍

**ChatClone** 是一款轻量级AI聊天分身训练引擎，让你可以通过上传聊天记录，训练出一个模仿你对话风格的AI数字分身。

### 💡 核心价值
- **解决痛点**：想要一个"另一个自己"的AI助手？ChatClone帮你实现
- **零GPU依赖**：基于提示词工程+风格分析方案，普通电脑即可运行
- **隐私优先**：全程本地运行，数据不离开你的电脑

### 🌟 差异化亮点
- 相比需要GPU微调的方案，ChatClone采用**智能风格分析+系统提示词**方案，零算力门槛
- 内置**多平台数据解析器**，支持微信、Telegram、WhatsApp等主流格式
- 开箱即用的**Web UI**，创建、训练、对话一站式完成
- **风格分析报告**：可视化展示聊天风格特征（表情使用、语气、活跃时段等）

### 🔮 灵感来源
受GitHub热门项目WeClone启发，参考其"聊天记录训练AI分身"的产品理念，采用完全不同的技术路线独立自研开发。

---

<a id="-核心特性"></a>
## ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🌐 **多平台支持** | 支持微信、Telegram、WhatsApp、通用JSON/CSV/TXT等多种聊天数据格式 |
| 🔒 **隐私优先** | 全程本地运行，数据不离开你的电脑，不依赖任何云服务 |
| ⚡ **零GPU依赖** | 基于提示词工程+风格分析方案，普通电脑即可运行 |
| 🎨 **风格分析** | 智能分析聊天风格特征：语气、用词习惯、表情使用、活跃时段等 |
| 🤖 **多模型兼容** | 支持OpenAI、Claude、Gemini等所有OpenAI兼容API |
| 🖥️ **内置Web UI** | 开箱即用的Web界面，创建、训练、对话一站式完成 |
| 📊 **分析报告** | 可视化展示聊天风格分析结果，包含多项关键指标 |
| 💬 **对话系统** | 与你的AI分身实时对话，体验"另一个你"的对话风格 |
| 📋 **CLI工具** | 提供完整的命令行工具，支持自动化和脚本集成 |
| 🧩 **插件化架构** | 模块化设计，易于扩展新的数据源和功能 |

---

<a id="-快速开始"></a>
## 🚀 快速开始

### 📋 环境要求

- **Python** 3.9 或更高版本
- **操作系统**：Windows / macOS / Linux
- **依赖**：核心功能零外部依赖，Web UI需要Flask

### 📦 安装

```bash
# 克隆仓库
git clone https://github.com/gitstq/ChatClone.git
cd ChatClone

# 安装（核心功能，零外部依赖）
pip install -e .

# 安装（含Web UI）
pip install -e ".[web]"

# 安装（含开发工具）
pip install -e ".[all]"
```

### 🖥️ 启动Web UI

```bash
# 启动Web服务
chatclone serve

# 指定端口
chatclone serve -p 8080

# 指定数据目录
chatclone serve -d /path/to/data
```

打开浏览器访问 `http://localhost:7860` 即可使用。

### 📋 CLI使用

```bash
# 分析聊天文件并创建分身
chatclone create chat_history.txt -n "我的分身"

# 查看所有分身
chatclone list

# 分析聊天风格
chatclone analyze chat_history.txt

# 分析指定发送者
chatclone analyze chat_history.txt -s "Alice"

# 导出分析结果
chatclone create chat_history.txt -n "MyClone" -o output.json
```

---

<a id="-详细使用指南"></a>
## 📖 详细使用指南

### 1️⃣ 准备聊天数据

支持以下格式的聊天记录文件：

**微信导出 (.txt)**
```
2024-01-15 10:30:45 张三
你好呀！最近怎么样？
2024-01-15 10:31:02 李四
挺好的，谢谢关心！😊
```

**Telegram导出 (.json)**
Telegram Desktop导出的`result.json`文件，自动解析。

**WhatsApp导出 (.txt)**
WhatsApp导出的聊天记录文件，自动解析。

**通用JSON格式**
```json
[
  {"sender": "Alice", "content": "Hello!", "timestamp": "2024-01-01"},
  {"sender": "Bob", "content": "Hi there!", "timestamp": "2024-01-01"}
]
```

**通用CSV格式**
```csv
sender,content,timestamp
Alice,Hello!,2024-01-01
Bob,Hi there!,2024-01-01
```

**通用TXT格式**
```
Alice: Hello, how are you?
Bob: I'm fine, thanks!
```

### 2️⃣ 配置LLM API

在Web UI的"模型配置"页面，或通过环境变量配置：

```bash
# 环境变量方式
export OPENAI_API_KEY="sk-your-key"
export OPENAI_BASE_URL="https://api.openai.com/v1"
export OPENAI_MODEL="gpt-3.5-turbo"
```

支持所有OpenAI兼容的API端点：
- OpenAI (GPT-3.5/GPT-4)
- Claude (通过代理)
- Gemini (通过代理)
- DeepSeek
- 本地LLM (Ollama, LM Studio等)

### 3️⃣ 创建分身

**Web UI方式：**
1. 打开Web UI
2. 点击"创建分身"
3. 填写名称、上传聊天文件
4. 点击"创建分身"
5. 等待分析完成

**CLI方式：**
```bash
chatclone create my_chat.txt -n "我的数字分身" -s "我的名字"
```

### 4️⃣ 与分身对话

创建完成后，在Web UI中点击分身即可开始对话。AI将模仿目标发送者的对话风格进行回复。

### 5️⃣ 查看风格分析

点击对话页面的"分析"按钮，查看详细的风格分析报告，包括：
- 📊 消息统计
- 📏 平均消息长度
- 😊 表情使用率
- ❗ 感叹号/问号使用频率
- 👔 正式程度评分
- 📚 词汇丰富度
- ⏰ 活跃时段分布
- 😀 常用表情排行
- 👋 常用问候语
- 💬 高频语句

---

## 💡 设计思路与迭代规划

### 🎯 设计理念
- **零门槛**：不需要GPU、不需要深度学习知识，普通用户也能使用
- **隐私优先**：所有数据本地处理，不依赖任何云服务
- **模块化**：核心功能零依赖，Web UI可选安装
- **可扩展**：插件化架构，易于添加新的数据源和功能

### 🔧 技术选型
- **Python**：生态丰富、开发效率高
- **SQLite**：轻量级本地数据库，无需额外安装
- **Flask**：轻量级Web框架，按需安装
- **纯标准库**：核心解析和分析功能零外部依赖

### 📅 迭代规划
- [ ] v1.1：支持更多聊天平台格式（Discord、Slack、LINE等）
- [ ] v1.2：添加对话导出功能（JSON/CSV/TXT）
- [ ] v1.3：支持批量文件导入
- [ ] v1.4：添加多语言风格分析优化
- [ ] v2.0：支持本地小模型（通过llama.cpp集成）

---

## 📦 打包与部署指南

### 本地运行
```bash
pip install -e ".[web]"
chatclone serve
```

### Docker部署
```bash
# 构建镜像
docker build -t chatclone .

# 运行容器
docker run -d -p 7860:7860 -v chatclone_data:/app/data chatclone
```

### 生产部署
```bash
# 使用gunicorn
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:7860 "chatclone.web:create_app()"
```

---

## 🤝 贡献指南

欢迎贡献代码！请遵循以下步骤：

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'feat: add amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 发起 Pull Request

### 提交规范
- `feat:` 新增功能
- `fix:` 修复问题
- `docs:` 文档更新
- `refactor:` 代码重构
- `test:` 测试相关
- `chore:` 构建/工具链更新

---

## 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源。

---

<a id="english"></a>
## 🌍 English

<p align="center">
  <strong>ChatClone - Lightweight AI Chat Persona Training Engine</strong>
</p>

### 🎉 Introduction

**ChatClone** is a lightweight AI chat persona training engine that lets you create an AI digital clone by uploading your chat history. The AI learns your unique communication style and can chat just like you.

### 💡 Core Value
- **Zero GPU Required**: Uses prompt engineering + style analysis, runs on any computer
- **Privacy First**: All data stays local, no cloud dependency
- **Multi-Platform**: Supports WeChat, Telegram, WhatsApp, and generic formats

### 🌟 Differentiation
Unlike GPU-heavy fine-tuning approaches, ChatClone uses **intelligent style analysis + system prompts** — zero compute barrier, instant persona creation.

### ✨ Key Features

| Feature | Description |
|---------|-------------|
| 🌐 **Multi-Platform** | WeChat, Telegram, WhatsApp, JSON, CSV, TXT |
| 🔒 **Privacy First** | 100% local, no cloud dependency |
| ⚡ **Zero GPU** | Prompt engineering + style analysis |
| 🎨 **Style Analysis** | Emoji usage, tone, vocabulary, activity patterns |
| 🤖 **Multi-Model** | OpenAI, Claude, Gemini, any compatible API |
| 🖥️ **Web UI** | Built-in web interface |
| 📊 **Analytics** | Visual style analysis reports |
| 💬 **Chat System** | Real-time conversation with your clone |
| 📋 **CLI Tool** | Full command-line interface |

### 🚀 Quick Start

```bash
# Install
git clone https://github.com/gitstq/ChatClone.git
cd ChatClone
pip install -e ".[web]"

# Start Web UI
chatclone serve
# Open http://localhost:7860

# CLI usage
chatclone create chat.txt -n "My Clone"
chatclone list
chatclone analyze chat.txt
```

### 📖 Supported Formats

**WeChat (.txt)**, **Telegram (.json)**, **WhatsApp (.txt)**, **Generic JSON**, **CSV**, **TXT**

### ⚙️ LLM Configuration

```bash
export OPENAI_API_KEY="sk-your-key"
export OPENAI_BASE_URL="https://api.openai.com/v1"
export OPENAI_MODEL="gpt-3.5-turbo"
```

Compatible with: OpenAI, Claude (proxy), Gemini (proxy), DeepSeek, Ollama, LM Studio, etc.

### 📦 Deployment

```bash
# Local
pip install -e ".[web]" && chatclone serve

# Production
gunicorn -w 4 -b 0.0.0.0:7860 "chatclone.web:create_app()"
```

### 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit (`git commit -m 'feat: add amazing feature'`)
4. Push (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### 📄 License

[MIT License](LICENSE)

---

<a id="繁體中文"></a>
## 🌍 繁體中文

<p align="center">
  <strong>ChatClone - 輕量級AI聊天分身訓練引擎</strong>
</p>

### 🎉 專案介紹

**ChatClone** 是一款輕量級AI聊天分身訓練引擎，讓你可以透過上傳聊天記錄，訓練出一個模仿你對話風格的AI數位分身。

### 💡 核心價值
- **零GPU依賴**：基於提示詞工程+風格分析方案，普通電腦即可運行
- **隱私優先**：全程本地運行，資料不離開你的電腦
- **多平台支援**：支援微信、Telegram、WhatsApp等多種格式

### 🌟 差異化亮點
相比需要GPU微調的方案，ChatClone採用**智慧風格分析+系統提示詞**方案，零算力門檻。

### ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🌐 **多平台支援** | 微信、Telegram、WhatsApp、通用JSON/CSV/TXT |
| 🔒 **隱私優先** | 全程本地運行，不依賴雲端服務 |
| ⚡ **零GPU依賴** | 提示詞工程+風格分析，普通電腦即可 |
| 🎨 **風格分析** | 智慧分析表情使用、語氣、詞彙、活躍時段等 |
| 🤖 **多模型相容** | 支援OpenAI、Claude、Gemini等相容API |
| 🖥️ **內建Web UI** | 開箱即用的網頁介面 |
| 📊 **分析報告** | 可視化風格分析結果 |
| 💬 **對話系統** | 與AI分身即時對話 |
| 📋 **CLI工具** | 完整的命令列工具 |

### 🚀 快速開始

```bash
# 安裝
git clone https://github.com/gitstq/ChatClone.git
cd ChatClone
pip install -e ".[web]"

# 啟動Web UI
chatclone serve
# 開啟 http://localhost:7860

# CLI使用
chatclone create chat.txt -n "我的分身"
chatclone list
chatclone analyze chat.txt
```

### 📖 支援格式

**微信 (.txt)**、**Telegram (.json)**、**WhatsApp (.txt)**、**通用JSON**、**CSV**、**TXT**

### ⚙️ LLM配置

```bash
export OPENAI_API_KEY="sk-your-key"
export OPENAI_BASE_URL="https://api.openai.com/v1"
export OPENAI_MODEL="gpt-3.5-turbo"
```

相容：OpenAI、Claude（代理）、Gemini（代理）、DeepSeek、Ollama、LM Studio等。

### 📦 部署

```bash
# 本地運行
pip install -e ".[web]" && chatclone serve

# 生產環境
gunicorn -w 4 -b 0.0.0.0:7860 "chatclone.web:create_app()"
```

### 🤝 貢獻指南

1. Fork 本倉庫
2. 建立特性分支 (`git checkout -b feature/amazing-feature`)
3. 提交變更 (`git commit -m 'feat: add amazing feature'`)
4. 推送分支 (`git push origin feature/amazing-feature`)
5. 發起 Pull Request

### 📄 開源協議

[MIT License](LICENSE)

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>
