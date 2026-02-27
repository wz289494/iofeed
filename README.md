# 🚀 IOFeed

<div align="center">

**Information is all you need**

一个智能化的 AI 资讯聚合平台，自动采集、处理并展示来自 Twitter、YouTube 和 arXiv 的最新 AI 领域动态。

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![React](https://img.shields.io/badge/React-19.2-blue.svg)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.9-blue.svg)](https://www.typescriptlang.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

[特性](#-特性) • [快速开始](#-快速开始) • [架构设计](#-架构设计) • [安全措施](#-安全措施) • [部署指南](#-部署指南) • [API 文档](#-api-文档) • [故障排查](#-故障排查)

</div>

---

## 📋 目录

- [特性](#-特性)
- [快速开始](#-快速开始)
- [架构设计](#-架构设计)
- [安全措施](#-安全措施)
- [部署指南](#-部署指南)
- [API 文档](#-api-文档)
- [配置说明](#-配置说明)
- [开发指南](#-开发指南)
- [故障排查](#-故障排查)
- [性能优化](#-性能优化)
- [监控与日志](#-监控与日志)
- [贡献指南](#-贡献指南)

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

- **后端**：Python 3.8+ + FastAPI + MySQL + Redis
- **前端**：React 19 + TypeScript + Vite + Tailwind CSS
- **AI 处理**：通义千问 API（DashScope）
- **数据采集**：RSSHub + 自定义爬虫
- **任务调度**：Schedule（定时任务）
- **日志系统**：自定义格式化日志（按日期分割）

---

## 🚀 快速开始

### 前置要求

- **Python**: 3.8+ （推荐 3.10+）
- **Node.js**: 18+ （推荐 20.19以上）
- **MySQL**: 5.7+ 或 8.0+
- **Redis**: 5.0+ （用于缓存和限流）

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

创建 `.env` 文件（**重要：不要将 `.env` 文件提交到版本控制系统**）：

```env
# ============================================
# 数据库配置
# ============================================
# MySQL 数据库密码（Windows环境）
DB_PASSWORD_WINDOWS=你的MySQL密码

# MySQL 数据库密码（Linux环境）
DB_PASSWORD_LINUX=你的MySQL密码

# ============================================
# AI 服务配置
# ============================================
# 通义千问 API Key（必需）
# 获取地址：https://dashscope.aliyun.com/
QWEN_API_KEY=你的QWEN_API_KEY

# ============================================
# RSSHub 服务配置
# ============================================
# Twitter RSSHub 服务地址
RSSHUB_IP_TWITTER=http://your-rsshub-server:1200

# YouTube RSSHub 服务地址
RSSHUB_IP_YOUTUBE=http://your-rsshub-server:1200

# RSSHub API 密钥（可选，如果 RSSHub 需要认证）
RSSHUB_API_KEY=your_rsshub_api_key_here

# ============================================
# 其他服务配置
# ============================================
# YouTube字幕服务地址（可选）
YOUTUBE_SUBTITLE_SERVICE_URL=http://your-subtitle-service:9000/youtubesubtitle

# ============================================
# 生产环境配置
# ============================================
# 生产环境前端地址（必需，用于 CORS 配置）
# 格式：http://your-domain.com:port 或 https://your-domain.com
PRODUCTION_FRONTEND_URL=http://your-production-domain:5173

# API签名密钥（必需，用于请求签名校验）
# 生产环境请使用强随机字符串（建议32位以上）
# 前端代码中也需要使用相同的密钥
API_SIGNATURE_SECRET=IOFeed
```

**⚠️ 安全提示**：
- 生产环境必须修改 `API_SIGNATURE_SECRET` 为强随机字符串
- 不要将 `.env` 文件提交到 Git 仓库
- 定期轮换 API 密钥和数据库密码

#### 2. 数据库初始化

创建数据库（MySQL）：

```sql
-- 创建数据库（如果不存在）
CREATE DATABASE IF NOT EXISTS `twitter` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE IF NOT EXISTS `youtube` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE IF NOT EXISTS `arxiv` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- 创建数据库用户（可选，推荐）
CREATE USER 'iofeed_user'@'localhost' IDENTIFIED BY 'strong_password_here';
GRANT ALL PRIVILEGES ON twitter.* TO 'iofeed_user'@'localhost';
GRANT ALL PRIVILEGES ON youtube.* TO 'iofeed_user'@'localhost';
GRANT ALL PRIVILEGES ON arxiv.* TO 'iofeed_user'@'localhost';
FLUSH PRIVILEGES;
```

**注意**：数据库表会在首次运行时自动创建，无需手动创建表结构。

#### 3. Redis 配置

确保 Redis 服务正在运行：

```bash
# 检查 Redis 是否运行
redis-cli ping
# 应该返回: PONG

# 如果需要启动 Redis（Linux）
sudo systemctl start redis
sudo systemctl enable redis  # 设置开机自启
```

#### 4. 后端启动

```bash
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Linux/Mac:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 启动服务
python main.py
```

后端服务将在 `http://localhost:8002` 启动。

**生产环境启动**（使用 Gunicorn + Uvicorn）：

```bash
# 安装 Gunicorn
pip install gunicorn

# 启动服务（多进程）
gunicorn -w 4 -k uvicorn.workers.UvicornWorker apis.app:app --bind 0.0.0.0:8002

# 或使用 systemd 管理（推荐）
# 创建 /etc/systemd/system/iofeed.service
```

#### 5. 前端启动

**开发模式**：

```bash
cd webui

# 安装依赖
npm install

# 启动开发服务器（支持热重载）
npm run dev
```

前端服务将在 `http://localhost:5173` 启动。

**生产构建**：

```bash
cd webui

# 构建生产版本
npm run build

# 预览构建结果
npm run preview

# 或使用 Nginx 部署 dist 目录
```

---

## 🏛️ 架构设计

### 系统架构图

```
┌─────────────────────────────────────────────────────────────┐
│                        前端层 (React)                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │  首页    │  │  搜索    │  │  日期筛选 │  │  详情页  │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTP/HTTPS (签名 + 限流)
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                    API 层 (FastAPI)                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │
│  │ CORS 中间件  │  │ 签名验证中间件│  │ 限流中间件    │    │
│  └──────────────┘  └──────────────┘  └──────────────┘    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │
│  │  /home       │  │  /getdata    │  │  /docs        │    │
│  └──────────────┘  └──────────────┘  └──────────────┘    │
└──────────────────────┬──────────────────────────────────────┘
                       │
        ┌──────────────┼──────────────┐
        ▼              ▼              ▼
┌─────────────┐ ┌─────────────┐ ┌─────────────┐
│   MySQL     │ │   Redis     │ │   LLM API   │
│  (数据存储)  │ │  (缓存+限流) │ │ (通义千问)  │
└─────────────┘ └─────────────┘ └─────────────┘
        ▲
        │
┌─────────────────────────────────────────────────────────────┐
│                   数据处理层                                 │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  │
│  │ 爬虫模块  │→ │ 解析模块  │→ │ 增强模块  │→ │ 存储模块  │  │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘  │
└──────────────────────┬──────────────────────────────────────┘
                       │
        ┌──────────────┼──────────────┐
        ▼              ▼              ▼
┌─────────────┐ ┌─────────────┐ ┌─────────────┐
│   RSSHub    │ │   RSSHub    │ │   arXiv     │
│  (Twitter)  │ │  (YouTube)  │ │  (论文)     │
└─────────────┘ └─────────────┘ └─────────────┘
```

### 数据流程

```
1. 定时任务触发 (Scheduler)
   ↓
2. 数据爬取 (Crawler)
   - Twitter: RSSHub API
   - YouTube: RSSHub API
   - arXiv: 官方 RSS Feed
   ↓
3. 数据解析 (Parser)
   - RSS/XML 解析
   - 数据清洗和标准化
   ↓
4. 数据增强 (Augmenter)
   - 去噪过滤（LLM判断）
   - 智能分类（LLM分类）
   - 质量评分（LLM评分）
   - 中文增强（LLM翻译）
   - 领域匹配（关键词匹配）
   ↓
5. 数据校验 (Model)
   - Pydantic 模型验证
   - 数据完整性检查
   ↓
6. 数据存储 (Storager)
   - MySQL 持久化存储
   - Redis 缓存（首页数据）
   ↓
7. API 服务 (FastAPI)
   - 签名验证
   - 限流控制
   - 数据查询和返回
   ↓
8. 前端展示 (React)
   - 数据渲染
   - 用户交互
```

### 模块说明

#### 后端模块

- **`apis/`**: API 服务层
  - `app.py`: FastAPI 应用入口，中间件配置
  - `api_ops.py`: API 业务逻辑，数据查询

- **`crawler/`**: 爬虫模块
  - 负责从 RSSHub 和 arXiv 获取原始数据

- **`parser/`**: 解析模块
  - 解析 RSS/XML 格式数据，转换为结构化数据

- **`augmenter/`**: 增强模块
  - 调用 LLM API 进行数据增强（分类、评分、翻译等）

- **`core/`**: 核心处理流程
  - 整合爬虫、解析、增强、存储的完整流程

- **`models/`**: 数据模型
  - Pydantic 模型定义，数据校验

- **`storager/`**: 存储模块
  - 数据库初始化、数据保存

- **`utils/`**: 工具模块
  - SQL 操作、Redis 操作、LLM 调用、日志工具、签名工具、限流工具

- **`jobs/`**: 任务调度
  - 定时任务调度器：按间隔执行三渠道采集；每天 09:00 执行昨日一键阅读摘要并写入各库 `summary` 表

- **`config/`**: 配置文件
  - 数据库配置、LLM 配置、提示词模板

#### 前端模块

- **`src/components/`**: React 组件
  - UI 组件、业务组件

- **`src/services/`**: API 服务
  - 与后端 API 交互

- **`src/utils/`**: 工具函数
  - 签名生成、常量定义

- **`src/types/`**: TypeScript 类型定义

---

## 🔒 安全措施

### 1. 请求签名验证

**目的**：防止未授权的 API 访问和爬虫直接模拟请求。

**实现**：
- 使用基于时间戳的 MD5 签名算法
- 签名算法：`MD5(时间戳 + 密钥)`
- 签名有效期：5 分钟（防止重放攻击）

**请求头要求**：
```
X-Timestamp: 1738123456
X-Signature: a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6
```

**验证流程**：
1. 检查请求头是否包含 `X-Timestamp` 和 `X-Signature`
2. 验证时间戳是否在 5 分钟内
3. 使用相同算法重新计算签名并比较
4. 使用安全的字符串比较（防止时序攻击）

**前端实现**：
- 前端代码自动生成签名并添加到每个请求
- 签名密钥与后端保持一致（当前硬编码，生产环境建议使用环境变量）

**安全建议**：
- ✅ 生产环境必须修改 `API_SIGNATURE_SECRET` 为强随机字符串（32位以上）
- ✅ 定期轮换签名密钥
- ⚠️ 考虑使用 HMAC-SHA256 替代 MD5（更安全）

### 2. 请求频率限制（Rate Limiting）

**目的**：防止 API 滥用和 DDoS 攻击。

**实现**：
- 基于 IP 地址的限流
- 使用 Redis 存储限流计数（支持多实例部署）
- 时间窗口：1 分钟
- 最大请求数：10 次/分钟/IP

**限流响应头**：
```
X-RateLimit-Limit: 10
X-RateLimit-Window: 60
X-RateLimit-Remaining: 5
```

**超过限流时的响应**：
- 状态码：`429 Too Many Requests`
- 自动记录警告日志

**降级策略**：
- 如果 Redis 不可用，系统会降级处理（允许所有请求）
- 记录警告日志，便于监控

**安全建议**：
- ✅ 生产环境建议使用更严格的限流策略
- ✅ 考虑实现基于用户身份的限流（如果添加用户系统）
- ✅ 监控限流触发情况，及时发现异常流量

### 3. CORS 配置

**目的**：控制跨域请求，防止 CSRF 攻击。

**实现**：
- 明确指定允许的前端域名
- 只允许必要的 HTTP 方法（GET, OPTIONS）
- 只允许必要的请求头（Content-Type, X-Timestamp, X-Signature）
- 支持凭证传递（allow_credentials=True）

**配置**：
```python
cors_origins = [
    "http://localhost:5173",  # 开发环境
    "http://localhost:3000",  # 开发环境
    "http://127.0.0.1:5173",  # 开发环境
    # 生产环境通过 PRODUCTION_FRONTEND_URL 配置
]
```

**安全建议**：
- ✅ 生产环境必须设置 `PRODUCTION_FRONTEND_URL`
- ✅ 不要使用通配符 `*` 作为允许的来源
- ✅ 使用 HTTPS 协议（生产环境）

### 4. SQL 注入防护

**目的**：防止 SQL 注入攻击。

**实现**：
- 使用参数化查询（Prepared Statements）
- 所有用户输入都通过参数传递，不直接拼接 SQL
- 数据库名和表名使用白名单验证（不直接使用用户输入）

**示例**：
```python
# ✅ 正确：使用参数化查询
cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))

# ❌ 错误：字符串拼接（本项目不使用）
cursor.execute(f"SELECT * FROM users WHERE id = {user_id}")
```

**安全建议**：
- ✅ 继续使用参数化查询
- ✅ 对数据库名和表名进行白名单验证
- ✅ 定期进行安全审计

### 5. 敏感信息保护

**目的**：防止敏感信息泄露。

**实现**：
- 使用环境变量存储敏感配置（`.env` 文件）
- `.env` 文件已添加到 `.gitignore`
- 日志中不记录敏感信息（密码、密钥等）
- 数据库密码、API 密钥等不硬编码在代码中

**安全建议**：
- ✅ 不要将 `.env` 文件提交到版本控制系统
- ✅ 使用强密码策略（数据库密码、API 密钥）
- ✅ 定期轮换密钥和密码
- ✅ 使用密钥管理服务（如 AWS Secrets Manager、HashiCorp Vault）

### 6. 输入验证

**目的**：防止恶意输入和格式错误。

**实现**：
- 使用 Pydantic 模型进行数据验证
- API 参数验证（日期格式、类型检查）
- 前端输入验证（TypeScript 类型检查）

**示例**：
```python
# 日期格式验证
if len(date) != 4 or not date.isdigit():
    return JSONResponse(status_code=400, content={"msg": "日期格式错误"})
```

### 7. 错误处理

**目的**：防止信息泄露，提供友好的错误提示。

**实现**：
- 统一的错误响应格式
- 不向客户端暴露详细的系统错误信息
- 详细的错误日志记录（服务端）

**错误响应格式**：
```json
{
  "code": 500,
  "msg": "服务器错误: [通用错误信息]",
  "data": null
}
```

### 8. 日志安全

**目的**：防止日志泄露敏感信息。

**实现**：
- 统一的日志格式：`[时间] [级别] [模块] 消息`
- 日志文件按日期分割
- 不记录敏感信息（密码、密钥、完整 SQL 语句）

**日志格式**：
```
[2026-01-23 15:30:45.123] [INFO] [api_app] 获取home数据成功
```

**安全建议**：
- ✅ 定期清理旧日志文件
- ✅ 限制日志文件访问权限
- ✅ 使用日志聚合服务（如 ELK Stack）

### 9. 依赖安全

**目的**：防止使用有安全漏洞的依赖包。

**安全建议**：
- ✅ 定期更新依赖包到最新版本
- ✅ 使用 `safety` 或 `pip-audit` 检查已知漏洞
- ✅ 使用 `npm audit` 检查前端依赖漏洞
- ✅ 关注安全公告，及时修复漏洞

**检查命令**：
```bash
# Python 依赖安全检查
pip install safety
safety check -r requirements.txt

# Node.js 依赖安全检查
cd webui
npm audit
npm audit fix
```

### 10. 生产环境安全清单

**部署前检查**：

- [ ] 修改 `API_SIGNATURE_SECRET` 为强随机字符串
- [ ] 设置 `PRODUCTION_FRONTEND_URL` 为正确的前端地址
- [ ] 使用强密码（数据库、Redis）
- [ ] 启用 HTTPS（使用 Nginx 反向代理 + SSL 证书）
- [ ] 配置防火墙（只开放必要端口）
- [ ] 设置数据库用户权限（最小权限原则）
- [ ] 配置日志轮转和清理
- [ ] 设置监控和告警
- [ ] 定期备份数据库
- [ ] 配置自动更新和安全补丁

---

## 📦 部署指南

### 开发环境部署

参考 [快速开始](#-快速开始) 章节。

### 🌐 云服务器部署（推荐）

本部分详细介绍如何在云服务器（阿里云、腾讯云、AWS 等）上部署 IOFeed。

#### 1. 云服务器准备

**服务器配置推荐**：
- **CPU**: 2 核及以上
- **内存**: 4GB 及以上（推荐 8GB）
- **磁盘**: 40GB 及以上 SSD
- **带宽**: 3Mbps 及以上
- **操作系统**: Ubuntu 22.04 LTS（推荐）或 Ubuntu 20.04 LTS / CentOS 7+ / Debian 11+

**购买云服务器后，记录以下信息**：
- 服务器公网 IP 地址
- 服务器 root 密码或 SSH 密钥
- 服务器所在区域

#### 2. 安全组配置

在云服务器控制台配置安全组，开放以下端口：

| 端口 | 协议 | 说明 | 是否必需 |
|------|------|------|---------|
| 22 | TCP | SSH 远程连接 | ✅ 必需 |
| 80 | TCP | HTTP 访问 | ✅ 必需 |
| 443 | TCP | HTTPS 访问 | ✅ 必需（生产环境） |
| 8002 | TCP | 后端 API（仅内网访问） | ⚠️ 建议仅允许内网或本地访问 |
| 3306 | TCP | MySQL（仅内网访问） | ⚠️ 建议仅允许内网或本地访问 |
| 6379 | TCP | Redis（仅内网访问） | ⚠️ 建议仅允许内网或本地访问 |

**安全建议**：
- 生产环境建议将 8002、3306、6379 端口仅开放给内网或特定 IP
- 使用 SSH 密钥登录，禁用密码登录（更安全）
- 定期更新系统和软件包

#### 3. 域名解析（可选但推荐）

如果已有域名，在域名服务商处添加 DNS 解析：

```
类型    主机记录    记录值
A       @          <你的服务器公网IP>
A       www        <你的服务器公网IP>
```

**示例**：
- 域名：`iofeed.example.com`
- 记录值：`123.45.67.89`（你的服务器 IP）

#### 4. 连接服务器

使用 SSH 连接到服务器：

```bash
# 使用密码登录
ssh root@<你的服务器IP>

# 或使用 SSH 密钥登录（更安全）
ssh -i ~/.ssh/your_key.pem root@<你的服务器IP>
```

#### 5. 系统初始化

**更新系统**：
```bash
# Ubuntu/Debian
sudo apt update && sudo apt upgrade -y

# CentOS
sudo yum update -y
```

**创建非 root 用户（推荐）**：
```bash
# 创建用户
sudo adduser iofeed
sudo usermod -aG sudo iofeed

# 切换到新用户
su - iofeed
```

**安装基础软件**：
```bash
# Ubuntu/Debian 系统
# 安装 Python 3.10+
sudo apt install python3.10 python3.10-venv python3-pip python3-dev build-essential -y

# 安装 Node.js 20+
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs

# 验证安装
python3 --version  # 应显示 Python 3.10.x 或更高
node --version      # 应显示 v20.x.x 或更高
npm --version       # 应显示 10.x.x 或更高

# 安装 MySQL 8.0
sudo apt install mysql-server -y

# 配置 MySQL（设置 root 密码）
sudo mysql_secure_installation
# 按提示操作：
# - 设置 root 密码（记住这个密码，后续配置 .env 需要）
# - 移除匿名用户：Y
# - 禁止 root 远程登录：Y（生产环境推荐）
# - 移除测试数据库：Y
# - 重新加载权限表：Y

# 安装 Redis
sudo apt install redis-server -y

# 配置 Redis（可选：设置密码）
sudo nano /etc/redis/redis.conf
# 找到 # requirepass foobared，取消注释并修改为：
# requirepass <你的Redis密码>
# 保存后重启 Redis
sudo systemctl restart redis-server
sudo systemctl enable redis-server

# 验证 Redis
redis-cli ping
# 如果设置了密码，使用：redis-cli -a <你的Redis密码> ping

# 安装 Nginx
sudo apt install nginx -y
sudo systemctl enable nginx
sudo systemctl start nginx

# 验证 Nginx
sudo systemctl status nginx
# 浏览器访问 http://<你的服务器IP> 应看到 Nginx 欢迎页面
```

**CentOS 系统**：
```bash
# 安装 EPEL 仓库
sudo yum install epel-release -y

# 安装 Python 3.10+
sudo yum install python3 python3-pip python3-devel gcc -y

# 安装 Node.js 20+
curl -fsSL https://rpm.nodesource.com/setup_20.x | sudo bash -
sudo yum install -y nodejs

# 安装 MySQL
sudo yum install mysql-server -y
sudo systemctl start mysqld
sudo systemctl enable mysqld
sudo mysql_secure_installation

# 安装 Redis
sudo yum install redis -y
sudo systemctl start redis
sudo systemctl enable redis

# 安装 Nginx
sudo yum install nginx -y
sudo systemctl start nginx
sudo systemctl enable nginx
```

#### 6. 项目部署

**克隆项目**：
```bash
# 创建项目目录
sudo mkdir -p /opt/iofeed
sudo chown -R $USER:$USER /opt/iofeed

# 克隆项目（替换为你的仓库地址）
cd /opt
git clone <your-repo-url> iofeed
# 或直接上传项目文件到 /opt/iofeed

cd iofeed
```

**配置 Python 环境**：
```bash
# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 升级 pip
pip install --upgrade pip

# 安装依赖
pip install -r requirements.txt
pip install gunicorn  # 生产环境必需
```

**配置环境变量**：
```bash
# 创建 .env 文件
cp .env.example .env
nano .env  # 或使用 vi .env
```

**重要配置项**（根据你的实际情况修改）：
```env
# 数据库配置（Linux环境）
DB_PASSWORD_LINUX=<你的MySQL root密码>

# 通义千问 API Key（必需）
QWEN_API_KEY=<你的通义千问API密钥>

# RSSHub 服务地址（如果使用自建RSSHub）
RSSHUB_IP_TWITTER=http://<RSSHub服务器IP>:1200
RSSHUB_IP_YOUTUBE=http://<RSSHub服务器IP>:1200

# 生产环境前端地址（重要！）
# 如果有域名：https://iofeed.example.com
# 如果只有IP：http://<你的服务器IP>:5173
PRODUCTION_FRONTEND_URL=https://iofeed.example.com

# API签名密钥（生产环境必须修改为强随机字符串）
API_SIGNATURE_SECRET=<生成一个32位以上的随机字符串>
```

**生成强随机密钥**：
```bash
# 方法1：使用 openssl
openssl rand -hex 32

# 方法2：使用 Python
python3 -c "import secrets; print(secrets.token_hex(32))"
```

**初始化数据库**：
```bash
# 登录 MySQL
mysql -u root -p

# 在 MySQL 中执行
CREATE DATABASE IF NOT EXISTS `twitter` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE IF NOT EXISTS `youtube` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE IF NOT EXISTS `arxiv` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

# 创建专用数据库用户（推荐，更安全）
CREATE USER 'iofeed_user'@'localhost' IDENTIFIED BY '<强密码>';
GRANT ALL PRIVILEGES ON twitter.* TO 'iofeed_user'@'localhost';
GRANT ALL PRIVILEGES ON youtube.* TO 'iofeed_user'@'localhost';
GRANT ALL PRIVILEGES ON arxiv.* TO 'iofeed_user'@'localhost';
FLUSH PRIVILEGES;
EXIT;

# 如果使用专用用户，需要修改 .env 中的数据库配置
# 在 config/database.py 中可能需要调整连接参数
```

#### 7. 前端构建

```bash
cd /opt/iofeed/webui

# 安装依赖
npm install

# 构建生产版本
npm run build

# 验证构建结果
ls -la dist/
# 应该看到 index.html 和其他静态文件

# 设置正确的文件权限
sudo chown -R www-data:www-data /opt/iofeed/webui/dist
```

#### 8. Nginx 配置

**创建 Nginx 配置文件**：
```bash
sudo nano /etc/nginx/sites-available/iofeed
```

**配置文件内容**（根据你的域名修改）：

```nginx
# HTTP 配置（临时，用于申请 SSL 证书）
server {
    listen 80;
    server_name iofeed.example.com;  # 替换为你的域名，或使用服务器IP
    
    # 前端静态文件
    location / {
        root /opt/iofeed/webui/dist;
        try_files $uri $uri/ /index.html;
        index index.html;
    }
    
    # 后端 API 代理
    location /api {
        proxy_pass http://127.0.0.1:8002;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # WebSocket 支持（如果需要）
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        
        # 超时设置
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
    
    # 静态资源缓存
    location ~* \.(jpg|jpeg|png|gif|ico|css|js|svg|woff|woff2|ttf|eot)$ {
        root /opt/iofeed/webui/dist;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }
}

# HTTPS 配置（生产环境推荐，需要先申请 SSL 证书）
# 取消下面的注释并配置 SSL 证书后使用
# server {
#     listen 443 ssl http2;
#     server_name iofeed.example.com;  # 替换为你的域名
#     
#     # SSL 证书路径（使用 Let's Encrypt）
#     ssl_certificate /etc/letsencrypt/live/iofeed.example.com/fullchain.pem;
#     ssl_certificate_key /etc/letsencrypt/live/iofeed.example.com/privkey.pem;
#     
#     # SSL 安全配置
#     ssl_protocols TLSv1.2 TLSv1.3;
#     ssl_ciphers 'ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384';
#     ssl_prefer_server_ciphers on;
#     ssl_session_cache shared:SSL:10m;
#     ssl_session_timeout 10m;
#     
#     # 前端静态文件
#     location / {
#         root /opt/iofeed/webui/dist;
#         try_files $uri $uri/ /index.html;
#         index index.html;
#     }
#     
#     # 后端 API 代理
#     location /api {
#         proxy_pass http://127.0.0.1:8002;
#         proxy_set_header Host $host;
#         proxy_set_header X-Real-IP $remote_addr;
#         proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
#         proxy_set_header X-Forwarded-Proto $scheme;
#     }
#     
#     # 静态资源缓存
#     location ~* \.(jpg|jpeg|png|gif|ico|css|js|svg|woff|woff2|ttf|eot)$ {
#         root /opt/iofeed/webui/dist;
#         expires 30d;
#         add_header Cache-Control "public, immutable";
#     }
# }
# 
# # HTTP 重定向到 HTTPS
# server {
#     listen 80;
#     server_name iofeed.example.com;
#     return 301 https://$server_name$request_uri;
# }
```

**启用配置**：
```bash
# 创建软链接
sudo ln -s /etc/nginx/sites-available/iofeed /etc/nginx/sites-enabled/

# 删除默认配置（可选）
sudo rm /etc/nginx/sites-enabled/default

# 测试配置
sudo nginx -t

# 如果测试通过，重载 Nginx
sudo systemctl reload nginx
```

启用配置：
```bash
sudo ln -s /etc/nginx/sites-available/iofeed /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

#### 9. SSL 证书配置（Let's Encrypt，推荐）

**前提条件**：
- 已有域名并已解析到服务器 IP
- 服务器 80 端口已开放
- Nginx 已配置并运行

**安装 Certbot**：
```bash
# Ubuntu/Debian
sudo apt install certbot python3-certbot-nginx -y

# CentOS
sudo yum install certbot python3-certbot-nginx -y
```

**申请 SSL 证书**：
```bash
# 替换为你的域名
sudo certbot --nginx -d iofeed.example.com -d www.iofeed.example.com

# 按提示操作：
# - 输入邮箱地址（用于证书到期提醒）
# - 同意服务条款：A
# - 是否分享邮箱：Y 或 N
# - 选择重定向 HTTP 到 HTTPS：2（推荐）
```

**验证证书**：
```bash
# 测试自动续期
sudo certbot renew --dry-run

# 查看证书信息
sudo certbot certificates
```

**自动续期**（已自动配置，但可以手动测试）：
```bash
# Certbot 已自动配置定时任务，证书会在到期前自动续期
# 可以手动测试续期功能
sudo certbot renew --dry-run
```

**更新 Nginx 配置**：
申请证书后，Certbot 会自动更新 Nginx 配置。然后：
1. 取消 `/etc/nginx/sites-available/iofeed` 中 HTTPS 配置的注释
2. 更新 `PRODUCTION_FRONTEND_URL` 为 HTTPS 地址
3. 重启 Nginx：`sudo systemctl reload nginx`

#### 10. Systemd 服务配置

**创建 API 服务文件**：
```bash
sudo nano /etc/systemd/system/iofeed.service
```

**服务配置内容**：

```ini
[Unit]
Description=IOFeed API Service
After=network.target mysql.service redis.service
Requires=mysql.service redis.service

[Service]
Type=notify
User=www-data
Group=www-data
WorkingDirectory=/opt/iofeed
Environment="PATH=/opt/iofeed/venv/bin"
# 加载 .env 文件中的环境变量
EnvironmentFile=/opt/iofeed/.env
# 启动命令（根据服务器性能调整 worker 数量）
# -w 4 表示 4 个 worker 进程，可根据 CPU 核心数调整
ExecStart=/opt/iofeed/venv/bin/gunicorn -w 4 -k uvicorn.workers.UvicornWorker apis.app:app --bind 127.0.0.1:8002 --timeout 120
Restart=always
RestartSec=10
# 日志配置
StandardOutput=journal
StandardError=journal
SyslogIdentifier=iofeed

[Install]
WantedBy=multi-user.target
```

**启动服务**：
```bash
# 重新加载 systemd 配置
sudo systemctl daemon-reload

# 设置开机自启
sudo systemctl enable iofeed

# 启动服务
sudo systemctl start iofeed

# 查看服务状态
sudo systemctl status iofeed

# 查看服务日志
sudo journalctl -u iofeed -f
```

**如果服务启动失败，检查**：
```bash
# 检查日志
sudo journalctl -u iofeed -n 50

# 检查文件权限
ls -la /opt/iofeed
sudo chown -R www-data:www-data /opt/iofeed

# 检查虚拟环境
/opt/iofeed/venv/bin/python --version
```

#### 11. 定时任务配置（调度器）

**创建调度器服务文件**：
```bash
sudo nano /etc/systemd/system/iofeed-scheduler.service
```

**服务配置内容**：

```ini
[Unit]
Description=IOFeed Scheduler Service
After=network.target mysql.service redis.service
Requires=mysql.service redis.service

[Service]
Type=simple
User=www-data
Group=www-data
WorkingDirectory=/opt/iofeed
Environment="PATH=/opt/iofeed/venv/bin"
# 加载 .env 文件中的环境变量
EnvironmentFile=/opt/iofeed/.env
# 注意：这里需要运行 main.py，因为它会启动调度器
ExecStart=/opt/iofeed/venv/bin/python /opt/iofeed/main.py
Restart=always
RestartSec=10
# 日志配置
StandardOutput=journal
StandardError=journal
SyslogIdentifier=iofeed-scheduler

[Install]
WantedBy=multi-user.target
```

**启动调度器**：
```bash
# 重新加载 systemd 配置
sudo systemctl daemon-reload

# 设置开机自启
sudo systemctl enable iofeed-scheduler

# 启动服务
sudo systemctl start iofeed-scheduler

# 查看服务状态
sudo systemctl status iofeed-scheduler

# 查看服务日志
sudo journalctl -u iofeed-scheduler -f
```

**注意**：`main.py` 会同时启动 API 服务和调度器。如果使用 systemd 分别管理，需要修改 `main.py` 或创建单独的调度器脚本。

#### 12. 日志轮转配置

**创建日志轮转配置**：
```bash
sudo nano /etc/logrotate.d/iofeed
```

**配置内容**：

```
/opt/iofeed/logs/*.log {
    daily
    rotate 30
    compress
    delaycompress
    missingok
    notifempty
    create 0644 www-data www-data
    sharedscripts
    postrotate
        systemctl reload iofeed > /dev/null 2>&1 || true
    endscript
}
```

**测试日志轮转**：
```bash
# 测试配置是否正确
sudo logrotate -d /etc/logrotate.d/iofeed

# 强制执行一次轮转（测试）
sudo logrotate -f /etc/logrotate.d/iofeed
```

#### 13. 验证部署

**检查所有服务状态**：
```bash
# 检查 API 服务
sudo systemctl status iofeed

# 检查调度器服务
sudo systemctl status iofeed-scheduler

# 检查 Nginx
sudo systemctl status nginx

# 检查 MySQL
sudo systemctl status mysql

# 检查 Redis
sudo systemctl status redis-server  # Ubuntu/Debian
# 或
sudo systemctl status redis        # CentOS
```

**测试访问**：
```bash
# 测试后端 API（本地）
curl http://localhost:8002/docs

# 测试前端（通过 Nginx）
curl http://localhost/
# 或浏览器访问：http://<你的服务器IP> 或 https://iofeed.example.com
```

**常见问题排查**：
```bash
# 查看所有服务日志
sudo journalctl -u iofeed -u iofeed-scheduler -u nginx --since "1 hour ago"

# 检查端口占用
sudo netstat -tlnp | grep -E '8002|80|443'

# 检查文件权限
ls -la /opt/iofeed
ls -la /opt/iofeed/webui/dist
```

#### 14. 防火墙配置（如果使用 UFW）

```bash
# Ubuntu/Debian 使用 UFW
sudo ufw allow 22/tcp    # SSH
sudo ufw allow 80/tcp    # HTTP
sudo ufw allow 443/tcp   # HTTPS
sudo ufw enable

# 查看防火墙状态
sudo ufw status
```

#### 15. 性能优化建议

**Gunicorn Worker 数量**：
- 推荐：`(2 × CPU核心数) + 1`
- 例如：4 核 CPU 使用 `-w 9`

**修改 worker 数量**：
```bash
sudo nano /etc/systemd/system/iofeed.service
# 修改 ExecStart 中的 -w 4 为合适的数量
sudo systemctl daemon-reload
sudo systemctl restart iofeed
```

**数据库优化**：
```sql
-- 在 MySQL 中执行
-- 设置连接池大小
SET GLOBAL max_connections = 200;

-- 优化查询缓存（MySQL 8.0 已移除，但可以优化其他参数）
```

**Redis 优化**：
```bash
# 编辑 Redis 配置
sudo nano /etc/redis/redis.conf

# 设置最大内存（根据服务器内存调整）
maxmemory 2gb
maxmemory-policy allkeys-lru

# 重启 Redis
sudo systemctl restart redis-server
```

---

### 生产环境部署（传统方式）

如果不想使用 systemd 服务，也可以使用传统方式部署：

---

## 🔌 API 文档

启动后端服务后，访问以下地址查看 API 文档：

- **Swagger UI**: http://localhost:8002/docs
- **ReDoc**: http://localhost:8002/redoc

### 主要接口

#### `GET /home`

获取首页数据（今日+昨日），优先从 Redis 缓存获取。

**请求头**：
```
X-Timestamp: 1738123456
X-Signature: a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6
```

**响应示例**：
```json
{
  "twitter": [
    {
      "id": 1,
      "link": "https://twitter.com/...",
      "pubdate": "Tue, 18 Nov 2025 22:29:42 GMT",
      "author": "@username",
      "category": "模型更新",
      "score": 8.5,
      "concern": "翻译",
      "title_cn": "中文标题",
      "summary_cn": "中文摘要"
    }
  ],
  "youtube": [...],
  "arxiv": [...]
}
```

#### `GET /getdata?date=MMDD`

根据日期查询数据。

**参数**：
- `date` (必需): 日期字符串，格式为 MMDD（如 0126 表示 1月26日）

**请求头**：
```
X-Timestamp: 1738123456
X-Signature: a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6
```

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

**错误响应**：
```json
{
  "code": 400,
  "msg": "日期格式错误，应为MMDD格式（如0126）",
  "data": {
    "twitter": [],
    "youtube": [],
    "arxiv": []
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
- 密钥：从环境变量 `API_SIGNATURE_SECRET` 读取

**请求头要求**：
- `X-Timestamp`: Unix时间戳（秒）
- `X-Signature`: MD5签名（32位十六进制字符串）

**校验规则**：
1. 检查请求头是否包含 `X-Timestamp` 和 `X-Signature`
2. 验证时间戳是否在5分钟内（防止重放攻击）
3. 验证签名是否正确（使用相同算法重新计算并比较）
4. 使用安全的字符串比较（防止时序攻击）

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
- OPTIONS 预检请求不进行签名校验
- 签名过期时间为5分钟，过期后需要重新生成
- 生产环境请修改 `API_SIGNATURE_SECRET` 为更安全的密钥

---

## ⚙️ 配置说明

### 环境变量配置

所有配置通过 `.env` 文件管理，详见 [快速开始 - 环境配置](#1-环境配置)。

### 调度器配置

在 `config/settings.py` 中配置：

```python
# 调度器执行间隔（分钟）
scheduler_interval_minutes = 720  # 默认 12 小时

# 关心领域（用|分隔）
concern = '翻译|notebooklm|文本创作benchmark|角色扮演|角色扮演benchmark'
```

调度器（`jobs/scheduler.py`）包含两类定时任务：

1. **按间隔执行**：每 `scheduler_interval_minutes` 分钟执行一次 Twitter / YouTube / arXiv 数据采集，并更新 Redis 首页缓存。
2. **每日固定时间**：每天 **09:00** 执行一次「昨日」一键阅读摘要任务，为 Twitter、YouTube、arXiv 三个渠道生成前一日的日度总结，并写入各自库的 `summary` 表（`summary_date`、`summary`），前端按日期查询即可展示。

### 一键阅读摘要与手动补跑

- **自动生成**：每天 09:00 会自动为「昨天」生成三渠道日度摘要并写入数据库，无需人工操作。
- **手动按日期补跑**：若需为某一天补生成摘要（例如历史日期或定时任务未跑），可在项目根目录执行：

```bash
# 日期格式一：YYYY-MM-DD
python scripts/run_summary_for_date.py 2026-02-25

# 日期格式二：YYMMDD（自动按 20XX 年解析）
python scripts/run_summary_for_date.py 260225
```

脚本会为指定日期生成 Twitter / YouTube / arXiv 的日度总结并写入 `twitter.summary`、`youtube.summary`、`arxiv.summary`，写入后前端通过「按日期查询 summary」即可看到该日的一键阅读内容。

### 账号配置

- `config/twitter_account.json`: Twitter 账号列表
- `config/youtube_account.json`: YouTube 频道列表

### 限流配置

在 `apis/app.py` 中配置：

```python
# 限流配置：每分钟10次
RATE_LIMIT_MAX_REQUESTS = 10
RATE_LIMIT_WINDOW_SECONDS = 60
```

### 签名配置

在 `utils/signature.py` 中配置：

```python
# 签名过期时间（秒），默认5分钟
SIGNATURE_EXPIRY_SECONDS = 300
```

---

## 🛠️ 开发指南

### 后端开发

```bash
# 激活虚拟环境
source venv/bin/activate

# 安装开发依赖
pip install -r requirements.txt

# 安装开发工具（可选）
pip install black flake8 mypy pytest pytest-cov

# 代码格式化
black .

# 代码检查
flake8 .

# 类型检查
mypy .

# 运行测试
pytest
pytest --cov=. --cov-report=html

# 启动开发服务器（自动重载）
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

# 类型检查
npx tsc --noEmit

# 构建生产版本
npm run build

# 预览构建结果
npm run preview
```

### 代码规范

**Python**：
- 遵循 PEP 8 风格指南
- 使用类型注解
- 使用文档字符串（docstrings）
- 使用 `black` 格式化代码

**TypeScript**：
- 使用 TypeScript 严格模式
- 遵循 ESLint 规则
- 使用函数组件和 Hooks（避免类组件）

### 提交规范

使用 [Conventional Commits](https://www.conventionalcommits.org/) 规范：

```
feat: 添加新功能
fix: 修复bug
docs: 更新文档
style: 代码格式调整
refactor: 代码重构
perf: 性能优化
test: 添加测试
chore: 构建/工具变动
```

---

## 🧪 测试（Tests）

项目测试目前以 **集成测试** 为主（会触发与 `jobs/scheduler.py` 一致的全链路，或直接请求 FastAPI 接口）。为避免在未配置外部服务时一运行就失败，集成测试默认会被跳过，需要显式开启。

测试文件位于 `tests/`：

- `tests/test_arxiv_crawler.py`
- `tests/test_twitter_crawler.py`
- `tests/test_youtube_crawler.py`
- `tests/test_data_api.py`

### 安装 pytest

```bash
pip install pytest
```

### 运行集成测试（全量）

方式 A：环境变量开启

```bash
set RUN_INTEGRATION=1
python -m pytest -q
```

方式 B：命令行参数开启

```bash
python -m pytest -q --integration
```

### 运行单个测试文件

```bash
set RUN_INTEGRATION=1
python -m pytest -q tests/test_twitter_crawler.py
```

### 运行单个用例

```bash
set RUN_INTEGRATION=1
python -m pytest -q tests/test_data_api.py::test_data_api_home_returns_payload
```

### 依赖与环境变量（集成测试需要）

- **MySQL**：需要能连接 `twitter` / `youtube` / `arxiv`（首次运行 core 会自动建表）
  - Windows：`.env` 配置 `DB_PASSWORD_WINDOWS`
  - Linux：`.env` 配置 `DB_PASSWORD_LINUX`
- **RSSHub**
  - Twitter：`RSSHUB_IP_TWITTER`
  - YouTube：`RSSHUB_IP_YOUTUBE`
- **通义千问（DashScope）**：`QWEN_API_KEY`（增强阶段必须）
- **Redis**：用于限流与缓存（不可用时会降级放行限流，但缓存相关能力会受影响）
- （可选）YouTube 字幕服务：`YOUTUBE_SUBTITLE_SERVICE_URL`

更详细的测试说明见 `tests/README.md`。

---

## 🔁 数据迁移（MySQL 导出 / 导入）

项目内置了简单的 MySQL 迁移脚本，便于在不同服务器之间迁移 `twitter` / `youtube` / `arxiv` 三个库的数据。

### 导出当前服务器数据为 SQL

- 脚本位置：`migrate/export_mysql_sql.py`
- 功能：将当前 MySQL 中的 `twitter`、`youtube`、`arxiv` 库所有表结构与数据导出为 SQL 文件
- 输出目录：`migrate/output/`
  - `twitter_dump.sql`
  - `youtube_dump.sql`
  - `arxiv_dump.sql`

在项目根目录执行：

```bash
python -m migrate.export_mysql_sql
```

### 从 SQL 文件导入数据

- 脚本位置：`migrate/import_mysql_sql.py`
- 功能：将 `migrate/output/` 下上述 SQL 文件导入到当前 MySQL（使用 `.env` 中配置的帐号和密码）

在项目根目录执行：

```bash
python -m migrate.import_mysql_sql
```

**注意事项**：

- 确保 `.env` 中的数据库配置（`DB_PASSWORD_WINDOWS` / `DB_PASSWORD_LINUX`）正确，能连到目标 MySQL
- 导出/导入只处理表结构和数据，不包含 `CREATE DATABASE` / `USE` 语句，数据库名以项目配置为准
- `migrate/output/` 与 `migrate/*.sql` 已在 `.gitignore` 中忽略，不会提交到 Git

---

## 🔧 故障排查

### 常见问题

#### 1. 签名验证失败

**错误信息**：
```json
{"code": 403, "msg": "请求签名校验失败: 缺少 X-Timestamp 请求头"}
```

**可能原因**：
- 前端未正确生成签名头
- CORS 配置问题导致请求头被阻止
- 后端签名密钥未配置

**解决方法**：
1. 检查浏览器控制台，确认签名头是否生成
2. 检查 Network 标签，确认请求头是否发送
3. 检查 `.env` 文件中的 `API_SIGNATURE_SECRET` 是否配置
4. 检查 CORS 配置是否正确

#### 2. CORS 错误

**错误信息**：
```
Access to fetch at 'http://...' from origin 'http://...' has been blocked by CORS policy
```

**可能原因**：
- `PRODUCTION_FRONTEND_URL` 未配置或配置错误
- CORS 中间件顺序错误

**解决方法**：
1. 检查 `.env` 文件中的 `PRODUCTION_FRONTEND_URL` 是否正确
2. 确认 CORS 中间件在其他中间件之前
3. 重启后端服务

#### 3. 数据库连接失败

**错误信息**：
```
数据库连接失败: Access denied for user 'root'@'localhost'
```

**可能原因**：
- 数据库密码错误
- 数据库服务未启动
- 数据库用户权限不足

**解决方法**：
1. 检查 `.env` 文件中的数据库密码是否正确
2. 检查 MySQL 服务是否运行：`sudo systemctl status mysql`
3. 测试数据库连接：`mysql -u root -p`

#### 4. Redis 连接失败

**错误信息**：
```
Redis连接失败，跳过限流检查
```

**可能原因**：
- Redis 服务未启动
- Redis 配置错误

**解决方法**：
1. 检查 Redis 服务：`redis-cli ping`
2. 启动 Redis：`sudo systemctl start redis`
3. 检查 Redis 配置：`redis-cli CONFIG GET *`

#### 5. 前端构建失败

**错误信息**：
```
npm ERR! code ELIFECYCLE
npm ERR! errno 1
```

**可能原因**：
- Node.js 版本过低
- 依赖包安装失败
- 磁盘空间不足

**解决方法**：
1. 检查 Node.js 版本：`node --version`（需要 18+）
2. 清除缓存重新安装：`rm -rf node_modules package-lock.json && npm install`
3. 检查磁盘空间：`df -h`

#### 6. API 返回空数据

**可能原因**：
- 数据库中没有数据
- Redis 缓存过期
- 数据采集任务未运行

**解决方法**：
1. 检查数据库是否有数据：`SELECT COUNT(*) FROM twitter.base;`
2. 检查调度器是否运行：查看日志文件
3. 手动触发数据采集：运行 `python main.py`

### 日志查看

**后端日志**：
```bash
# 查看最新日志
tail -f logs/$(date +%Y-%m-%d).log

# 搜索错误日志
grep ERROR logs/*.log

# 查看特定模块日志
grep "\[api_app\]" logs/*.log
```

**系统服务日志**：
```bash
# 查看 API 服务日志
sudo journalctl -u iofeed -f

# 查看调度器日志
sudo journalctl -u iofeed-scheduler -f

# 查看 Nginx 日志
sudo tail -f /var/log/nginx/access.log
sudo tail -f /var/log/nginx/error.log
```

### 性能问题排查

**数据库慢查询**：
```sql
-- 查看慢查询日志
SHOW VARIABLES LIKE 'slow_query_log%';
SET GLOBAL slow_query_log = 'ON';
SET GLOBAL long_query_time = 1;

-- 查看当前连接数
SHOW STATUS LIKE 'Threads_connected';

-- 查看表大小
SELECT 
    table_schema AS '数据库',
    table_name AS '表名',
    ROUND(((data_length + index_length) / 1024 / 1024), 2) AS '大小(MB)'
FROM information_schema.tables
WHERE table_schema IN ('twitter', 'youtube', 'arxiv')
ORDER BY (data_length + index_length) DESC;
```

**Redis 监控**：
```bash
# 查看 Redis 信息
redis-cli INFO

# 查看 Redis 内存使用
redis-cli INFO memory

# 查看键数量
redis-cli DBSIZE
```

---

## ⚡ 性能优化

### 数据库优化

1. **索引优化**：
   - 在 `pub_date` 字段上创建索引
   - 在 `author` 字段上创建索引（如果经常查询）

2. **查询优化**：
   - 使用 `LIMIT` 限制返回数据量
   - 避免 `SELECT *`，只查询需要的字段
   - 使用连接池管理数据库连接

3. **数据归档**：
   - 定期归档旧数据到历史表
   - 使用分区表（如果数据量很大）

### Redis 优化

1. **缓存策略**：
   - 首页数据缓存 1 小时
   - 使用合理的过期时间

2. **内存优化**：
   - 设置最大内存限制
   - 使用内存淘汰策略（LRU）

### API 优化

1. **响应压缩**：
   - 启用 Gzip 压缩（Nginx 配置）

2. **CDN 加速**：
   - 静态资源使用 CDN
   - API 响应使用 CDN 缓存（如果合适）

3. **数据库连接池**：
   - 使用连接池管理数据库连接
   - 合理设置连接池大小

### 前端优化

1. **代码分割**：
   - 使用 React.lazy 和 Suspense
   - 路由级别的代码分割

2. **资源优化**：
   - 图片懒加载
   - 使用 WebP 格式图片
   - 压缩静态资源

3. **缓存策略**：
   - 使用 Service Worker 缓存静态资源
   - 合理设置 HTTP 缓存头

---

## 📊 监控与日志

### 日志格式

项目使用统一的日志格式：

```
[2026-01-23 15:30:45.123] [INFO] [模块名] 日志内容
```

**日志级别**：
- `DEBUG`: 调试信息
- `INFO`: 一般信息
- `WARNING`: 警告信息
- `ERROR`: 错误信息
- `CRITICAL`: 严重错误

**日志文件**：
- 保存在 `logs/` 目录
- 按日期分割：`YYYY-MM-DD.log`
- 自动轮转（30天）

### 监控指标

**建议监控的指标**：

1. **API 性能**：
   - 请求响应时间
   - 请求成功率
   - 错误率

2. **系统资源**：
   - CPU 使用率
   - 内存使用率
   - 磁盘使用率

3. **数据库**：
   - 连接数
   - 慢查询数量
   - 表大小

4. **Redis**：
   - 内存使用率
   - 连接数
   - 命中率

5. **业务指标**：
   - 数据采集成功率
   - 数据增强成功率
   - 缓存命中率

### 告警配置

**建议配置的告警**：

1. API 错误率 > 5%
2. 响应时间 > 1秒
3. 数据库连接数 > 80%
4. Redis 内存使用率 > 80%
5. 磁盘使用率 > 85%
6. 服务不可用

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
│   ├── settings.py       # 项目配置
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
│   ├── logger.py         # 日志工具
│   ├── signature.py      # 签名工具
│   └── rate_limit.py     # 限流工具
├── webui/                 # 前端项目
│   ├── src/
│   │   ├── components/   # React 组件
│   │   ├── services/     # API 服务
│   │   ├── utils/        # 工具函数
│   │   └── types/        # TypeScript 类型
│   ├── dist/             # 构建产物
│   └── package.json
├── logs/                  # 日志文件
├── scripts/               # 脚本
│   ├── run_summary_for_date.py  # 按指定日期手动生成一键阅读摘要并写入数据库
│   ├── start_linux.sh / start_windows.bat
│   └── stop_linux.sh / stop_windows.bat
├── main.py               # 主程序入口
├── requirements.txt      # Python 依赖
└── README.md            # 项目文档
```

---

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

### 贡献流程

1. Fork 本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'feat: Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

### 代码规范

- 遵循项目的代码规范（见 [开发指南](#-开发指南)）
- 编写清晰的提交信息（使用 Conventional Commits）
- 添加必要的测试和文档
- 确保所有测试通过

### 报告问题

提交 Issue 时，请包含：
- 问题描述
- 复现步骤
- 预期行为
- 实际行为
- 环境信息（操作系统、Python 版本、Node.js 版本等）
- 相关日志或错误信息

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
- [Vite](https://vitejs.dev/) - 下一代前端构建工具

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
