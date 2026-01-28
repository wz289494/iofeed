# 🚀 IOFeed

<div align="center">

**Information is all you need**

一个智能化的 AI 资讯聚合平台，自动采集、处理并展示来自 Twitter、YouTube 和 arXiv 的最新 AI 领域动态。

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![React](https://img.shields.io/badge/React-19.2-blue.svg)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.9-blue.svg)](https://www.typescriptlang.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

[特性](#-特性) • [快速开始](#-快速开始) • [项目结构](#-项目结构) • [API 文档](#-api-文档) • [贡献](#-贡献)

</div>

---

## ✨ 特性

### 🎯 核心功能

- **📰 多源数据采集**
  - Twitter 动态：实时追踪 AI 领域大咖的最新动态
  - YouTube 视频：精选 AI 相关的深度访谈和技术分享
  - arXiv 论文：同步最新 AI 学术研究成果

- **🤖 智能数据处理**
  - 自动分类：将内容智能分类到不同领域
  - 质量评分：多维度评估内容质量（来源可靠性、信息完整度、信息质量）
  - 中文增强：自动生成中文标题和摘要
  - 去噪过滤：智能识别并过滤低质量内容

- **🎨 现代化界面**
  - 响应式设计：完美适配桌面端和移动端
  - 实时搜索：快速定位感兴趣的内容
  - 日期筛选：支持查看历史数据
  - 详情展示：点击卡片查看完整信息

### 🏗️ 技术架构

- **后端**：Python + FastAPI + MySQL + Redis
- **前端**：React 19 + TypeScript + Vite + Tailwind CSS
- **AI 处理**：通义千问 API（DashScope）
- **数据采集**：RSSHub + 自定义爬虫

---

## 🚀 快速开始

### 前置要求

- **Python**: 3.8+
- **Node.js**: 18+
- **MySQL**: 5.7+ 或 8.0+
- **Redis**: 5.0+

### 一键部署（Linux）

```bash
# 克隆项目
git clone <your-repo-url>
cd IOFeed

# 运行自动化脚本
chmod +x setup.sh
./setup.sh
```

脚本会自动完成：
1. ✅ 创建 Python 虚拟环境
2. ✅ 安装后端依赖
3. ✅ 安装前端依赖
4. ✅ 构建前端项目
5. ✅ 启动后端服务
6. ✅ 打开浏览器访问

### 手动部署

#### 1. 环境配置

创建 `.env` 文件：

```env
# MySQL 数据库密码
DB_PASSWORD_WINDOWS=你的MySQL密码
DB_PASSWORD_LINUX=你的MySQL密码

# 通义千问 API Key
QWEN_API_KEY=你的QWEN_API_KEY

# RSSHub 服务地址
RSSHUB_IP_TWITTER=http://your-rsshub-server:1200
RSSHUB_IP_YOUTUBE=http://your-rsshub-server:1200

# RSSHub API 密钥（可选，如果 RSSHub 需要认证）
RSSHUB_API_KEY=your_rsshub_api_key_here

# YouTube字幕服务地址（可选）
YOUTUBE_SUBTITLE_SERVICE_URL=http://your-subtitle-service:9000/youtubesubtitle

# 生产环境前端地址（可选，用于 CORS 配置）
PRODUCTION_FRONTEND_URL=http://your-production-domain:5173

# API签名密钥（用于请求签名校验，默认：IOFeed）
API_SIGNATURE_SECRET=IOFeed
```

#### 2. 数据库初始化

```sql
CREATE DATABASE `twitter` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE `youtube` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE `arxiv` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

#### 3. 后端启动

```bash
# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 启动服务
python main.py
```

后端服务将在 `http://localhost:8002` 启动。

#### 4. 前端启动

```bash
cd webui

# 安装依赖
npm install

# 开发模式
npm run dev

# 或生产构建
npm run build
npm run preview
```

前端服务将在 `http://localhost:5173` 启动。

---

## 📁 项目结构

```
IOFeed/
├── apis/                  # API 服务层
│   ├── app.py            # FastAPI 应用入口
│   └── api_ops.py        # API 业务逻辑
├── augmenter/             # 数据增强模块
│   ├── augmenter_twitter.py
│   ├── augmenter_youtube.py
│   └── augmenter_arxiv.py
├── config/                # 配置文件
│   ├── database.py       # 数据库配置
│   ├── llms.py           # LLM 配置
│   ├── prompt/           # AI 提示词模板
│   └── *.json            # 账号配置
├── core/                  # 核心处理流程
│   ├── twitter_core.py
│   ├── youtube_core.py
│   └── arxiv_core.py
├── crawler/               # 爬虫模块
│   ├── crawler_twitter.py
│   ├── crawler_youtube.py
│   └── crawler_arxiv.py
├── jobs/                  # 任务调度
│   └── scheduler.py      # 定时任务调度器
├── models/                # 数据模型
│   ├── twitter_scheme.py
│   ├── youtube_scheme.py
│   └── arxiv_scheme.py
├── parser/                # 数据解析
│   ├── parser_twitter.py
│   ├── parser_youtube.py
│   └── parser_arxiv.py
├── storager/              # 数据存储
│   ├── *_init.py         # 数据库初始化
│   └── *_save.py          # 数据保存
├── utils/                 # 工具模块
│   ├── sql.py            # MySQL 操作
│   ├── redis.py          # Redis 操作
│   ├── llm.py            # LLM 调用
│   └── logger.py         # 日志工具
├── webui/                 # 前端项目
│   ├── src/
│   │   ├── components/   # React 组件
│   │   ├── services/     # API 服务
│   │   └── utils/        # 工具函数
│   └── dist/             # 构建产物
├── logs/                  # 日志文件
├── main.py               # 主程序入口
└── requirements.txt      # Python 依赖
```

---

## 🔌 API 文档

启动后端服务后，访问以下地址查看 API 文档：

- **Swagger UI**: http://localhost:8002/docs
- **ReDoc**: http://localhost:8002/redoc

### 主要接口

#### `GET /home`
获取首页数据（今日+昨日）

**响应示例**：
```json
{
  "twitter": [...],
  "youtube": [...],
  "arxiv": [...]
}
```

#### `GET /getdata?date=MMDD`
根据日期查询数据

**参数**：
- `date`: 日期字符串，格式为 MMDD（如 0126）

**响应示例**：
```json
{
  "code": 200,
  "msg": "success",
  "data": {
    "twitter": [...],
    "youtube": [...],
    "arxiv": [...]
  }
}
```

### 请求频率限制

API 接口实施了请求频率限制，**每个IP地址每分钟最多允许10次请求**。

**限流响应头**：
- `X-RateLimit-Limit`: 时间窗口内允许的最大请求数（10）
- `X-RateLimit-Window`: 时间窗口大小（秒，60）
- `X-RateLimit-Remaining`: 当前窗口剩余请求次数

**超过限流时的响应**：
- 状态码：`429 Too Many Requests`
- 响应体：
```json
{
  "code": 429,
  "msg": "请求频率超限，每分钟最多允许 10 次请求",
  "data": null
}
```

**注意**：
- API 文档路径（`/docs`, `/redoc`, `/openapi.json`）不受限流限制
- 限流基于客户端 IP 地址识别
- 使用 Redis 存储限流计数，支持多实例部署
- 如果 Redis 不可用，系统会降级处理（允许所有请求），并记录警告日志

### 请求签名校验

API 接口实施了请求签名校验，防止爬虫直接模拟请求。

**签名算法**：
- 签名 = MD5(时间戳 + 密钥)
- 时间戳：Unix时间戳（秒）
- 密钥：从环境变量 `API_SIGNATURE_SECRET` 读取（默认：IOFeed）

**请求头要求**：
- `X-Timestamp`: Unix时间戳（秒）
- `X-Signature`: MD5签名（32位十六进制字符串）

**校验规则**：
1. 检查请求头是否包含 `X-Timestamp` 和 `X-Signature`
2. 验证时间戳是否在5分钟内（防止重放攻击）
3. 验证签名是否正确（使用相同算法重新计算并比较）

**签名失败时的响应**：
- 状态码：`403 Forbidden`
- 响应体：
```json
{
  "code": 403,
  "msg": "请求签名校验失败: [具体错误信息]",
  "data": null
}
```

**前端实现**：
前端每次请求会自动生成签名并添加到请求头，无需手动处理。签名生成逻辑在 `webui/src/utils/signature.ts` 中。

**注意**：
- API 文档路径（`/docs`, `/redoc`, `/openapi.json`）不进行签名校验
- 签名过期时间为5分钟，过期后需要重新生成
- 生产环境请修改 `API_SIGNATURE_SECRET` 为更安全的密钥

---

## 🎨 功能展示

### 数据分类

- **Twitter**: 模型更新、应用产品、技术报告、资本市场、前沿观点、趣味分享
- **arXiv**: 基础架构与预训练、推理加速与压缩、模型对齐与微调、能力增强工程、基于LLM的框架及应用、垂直领域实践、评测基准与数据集、伦理偏见与安全审核

### 数据增强

每条数据经过以下处理流程：
1. **去噪过滤**：使用 LLM 判断是否为高质量 AI 资讯
2. **智能分类**：自动分类到对应领域
3. **质量评分**：三维度评分（来源可靠性、信息完整度、信息质量）
4. **中文增强**：生成中文标题和摘要
5. **领域匹配**：匹配关心的领域标签

---

## ⚙️ 配置说明

### 调度器配置

在 `config/settings.py` 中配置：

```python
# 调度器执行间隔（分钟）
scheduler_interval_minutes = 60

# 关心领域（用|分隔）
concern = '翻译|notebooklm|文本创作benchmark|角色扮演|角色扮演benchmark'
```

### 账号配置

- `config/twitter_account.json`: Twitter 账号列表
- `config/youtube_account.json`: YouTube 频道列表

---

## 📊 数据流程

```
爬取 (Crawler) 
  ↓
解析 (Parser) 
  ↓
增强 (Augmenter) 
  ↓
校验 (Model) 
  ↓
存储 (Storager) 
  ↓
API 服务 
  ↓
前端展示
```

---

## 🛠️ 开发指南

### 后端开发

```bash
# 激活虚拟环境
source venv/bin/activate

# 安装开发依赖
pip install -r requirements.txt

# 运行测试
pytest

# 启动开发服务器
python main.py
```

### 前端开发

```bash
cd webui

# 安装依赖
npm install

# 启动开发服务器（支持热重载）
npm run dev

# 代码检查
npm run lint

# 构建生产版本
npm run build
```

---

## 📝 日志格式

项目使用统一的日志格式：

```
[2026-01-23 15:30:45.123] [INFO] [模块名] 日志内容
```

日志文件保存在 `logs/` 目录，按日期分割。

---

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

### 贡献流程

1. Fork 本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

---

## 📄 许可证

本项目采用 MIT 许可证。详见 [LICENSE](LICENSE) 文件。

---

## 🙏 致谢

- [FastAPI](https://fastapi.tiangolo.com/) - 现代化的 Python Web 框架
- [React](https://react.dev/) - 用于构建用户界面的 JavaScript 库
- [Tailwind CSS](https://tailwindcss.com/) - 实用优先的 CSS 框架
- [RSSHub](https://github.com/DIYgod/RSSHub) - 万物皆可 RSS
- [DashScope](https://dashscope.aliyun.com/) - 通义千问 API

---

## 📮 联系方式

如有问题或建议，欢迎通过以下方式联系：

- 提交 [Issue](https://github.com/your-username/IOFeed/issues)
- 发送邮件至：your-email@example.com

---

<div align="center">

**⭐ 如果这个项目对你有帮助，请给个 Star！**

Made with ❤️ by IOFeed Team

</div>
