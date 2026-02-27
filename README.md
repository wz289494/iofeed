<div align="center">

**Information is all you need**

一个专注 AI 领域的智能资讯聚合平台，自动采集、处理并展示来自 **Twitter、YouTube 和 arXiv** 的最新动态，并提供「每日跨源总结」能力。

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![React](https://img.shields.io/badge/React-19.2-blue.svg)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.9-blue.svg)](https://www.typescriptlang.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com/)

[特性](#-特性) • [系统架构](#-系统架构) • [快速开始](#-快速开始) • [环境配置](#-环境配置) • [运行与部署](#-运行与部署) • [API 概览](#-api-概览) • [目录结构](#-目录结构) • [开发说明](#-开发说明)

</div>

---

## ✨ 特性

### 🎯 核心能力

- **多源 AI 资讯聚合**
  - **Twitter**：通过官方 API（Tweepy）抓取指定大 V 的最新推文，并过滤出与 AI 相关的内容
  - **YouTube**：通过 YouTube Data API v3 抓取频道最新视频，并获取字幕进行中文理解
  - **arXiv**：通过官方 arXiv API 按分类抓取最新论文

- **LLM 驱动的数据增强**
  - **Twitter**：中文标题与摘要生成、内容质量评分、来源可靠性/信息完整度/信息质量多维度打分、领域分类与「关注程度」标注
  - **YouTube**：自动中文标题和内容摘要、一键提炼「访谈黄金观点」日度总结
  - **arXiv**：自动中文标题与摘要、按研究方向聚合生成「按分类论文总结」

- **跨源「每日总结」**
  - 每天固定时间（默认 20:00）对 **Twitter / YouTube / arXiv** 的当天数据做聚合总结
  - 结果写入各自 MySQL 库的 `summary` 表，可在前端一键查看

- **现代化前端体验**
  - 首页仪表盘：按来源分栏卡片式展示
  - 日期路由：URL 直接携带日期（如 `/260204` 表示 2026-02-04）
  - 关键词搜索：在标题 / 描述 / 摘要内即时过滤
  - 分类筛选：Twitter、arXiv 分别按自定义分类筛选
  - 详情弹窗：查看完整内容与评分
  - 总结弹窗：查看单日跨源/单源总结
  - Discussion 热点分析：输入一个讨论点，流式返回热点观点分析

### 🏗️ 技术栈

- **后端**
  - Python 3.8+
  - FastAPI
  - MySQL（`twitter` / `youtube` / `arxiv` 三个库）
  - Redis（缓存首页数据、承载限流）
  - `schedule`（定时调度）
  - `tweepy`（Twitter 官方 API）
  - `google-api-python-client`（YouTube Data API v3）
  - Pydantic v2（数据模型校验）

- **前端**
  - React 19 + TypeScript + Vite
  - Tailwind CSS + Radix UI + 自定义 UI 组件
  - `react-markdown` + `rehype-raw` 渲染 Markdown 总结

- **AI / LLM 能力**
  - `dashscope` / 自封装 `call_gemini` 方法（根据实际配置调用通义千问等模型）
  - 全流程通过 Prompt 模板驱动，集中在 `config/prompt/` 中

---

## 🏛️ 系统架构

### 总体架构

数据流从外部数据源到前端展示的整体流程如下：

1. **定时任务调度（`jobs/scheduler.py`）**
   - 按配置的分钟间隔（`scheduler_interval_minutes`，默认为 720 分钟）执行：
     - `core.twitter_core.run_twitter_core`
     - `core.youtube_core.run_youtube_core`
     - `core.arxiv_core.run_arxiv_core`
   - 三个核心流程执行完毕后，调用 `apis.api_ops.update_redis_home` 计算并更新首页 Redis 缓存
   - 每天固定时间（默认 20:00）执行 `summary.summary.run_daily_summaries`，生成并写入三源 `summary` 表

2. **数据采集（`crawler/`）**
   - `crawler_twitter.py`：通过 Tweepy 调用 Twitter 官方 API，按账号维度拉取最新推文
   - `crawler_youtube.py`：通过 YouTube Data API v3 拉取频道最新视频及元信息
   - `crawler_arxiv.py`：通过 arXiv API 按分类抓取最新论文列表

3. **数据增强与存储（`core/`, `augmenter/`, `storager/`）**
   - `core.*_core` 串联：
     - 爬虫结果 → 解析与结构化 → 调用 LLM 增强（`augmenter_*`）→ Pydantic 校验（`models/`）→ 按库写入 MySQL（`storager/`）
   - 首页数据聚合后写入 Redis，用于 `/home` 接口快速返回

4. **API 层（`apis/app.py`, `apis/api_ops.py`）**
   - 通过 FastAPI 暴露对前端的查询接口
   - 中间件：
     - CORS：限制允许域名
     - 签名校验：基于时间戳 + 密钥的 MD5
     - 限流：基于 Redis 的 IP 限流（默认 10 次/分钟）

5. **前端展示（`webui/`）**
   - `src/services/api.ts`：
     - 统一拼接后端地址（同 host + `:8002`，如 `http://localhost:8002`）
     - 自动生成签名请求头
   - `src/App.tsx`：
     - 负责首页布局、路由中的日期解析、数据加载逻辑
   - `src/components/*Card.tsx`：
     - Twitter / YouTube / arXiv 卡片展示
   - `SummaryDialog` / `DetailDialog` 等组件：
     - 展示总结结果与详细内容

---

## 🚀 快速开始

### 环境要求

- **Python**：3.8+（推荐 3.10+）
- **Node.js**：18+（推荐 20+）
- **MySQL**：5.7+ 或 8.0+
- **Redis**：5.0+（用于缓存与限流）

### 克隆项目

```bash
git clone <your-repo-url>
cd IOFeed
```

---

## ⚙️ 环境配置

后端依赖通过 `config/settings.py` 读取 `.env` 文件，请在项目根目录创建 `.env`（**不要提交到版本库**）：

```env
# ============================================
# 数据源 & API Key
# ============================================

# Twitter v2 API Bearer Token（必填）
TWITTER_BEARER_TOKEN=your_twitter_bearer_token

# YouTube Data API v3 Key（必填）
YOUTUBE_API_KEY=your_youtube_api_key

# Supadata API Key（可选：用于获取 YouTube 字幕）
SUPADATA_API_KEY=your_supadata_api_key

# ============================================
# 数据库密码（根据你的 MySQL 安装环境配置）
# 可在 config/database.py 中按需读取
# 这里仅给出示例变量名，可按需扩展
# ============================================
DB_PASSWORD_WINDOWS=your_mysql_password
DB_PASSWORD_LINUX=your_mysql_password

# ============================================
# LLM / AI 服务
# ============================================
# 例如通义千问 DashScope Key（示例）
QWEN_API_KEY=your_qwen_api_key

# ============================================
# 前端 & 安全
# ============================================

# 生产环境前端地址（用于 CORS 配置）
# 例如：http://your-domain.com:5173 或 https://your-domain.com
PRODUCTION_FRONTEND_URL=http://your-production-domain:5173

# API 请求签名密钥（前后端必须一致）
# 生产环境务必使用足够复杂的随机字符串
API_SIGNATURE_SECRET=change_me_in_production
```

**注意**：

- `.env` 只负责提供敏感配置；数据库连接详情可在 `config/database.py` 中按需修改
- 默认调度器间隔在 `config/settings.py` 中通过 `scheduler_interval_minutes` 配置（默认 720 分钟）

---

## ▶️ 运行与部署

### 1. 初始化 MySQL

创建数据库（表会在运行时自动初始化）：

```sql
CREATE DATABASE IF NOT EXISTS `twitter` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE IF NOT EXISTS `youtube` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE IF NOT EXISTS `arxiv` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- 建议创建单独账号
CREATE USER 'iofeed_user'@'localhost' IDENTIFIED BY 'strong_password_here';
GRANT ALL PRIVILEGES ON twitter.* TO 'iofeed_user'@'localhost';
GRANT ALL PRIVILEGES ON youtube.* TO 'iofeed_user'@'localhost';
GRANT ALL PRIVILEGES ON arxiv.* TO 'iofeed_user'@'localhost';
FLUSH PRIVILEGES;
```

### 2. 启动 Redis

确保 Redis 正常运行（根据你的系统启动）：

```bash
redis-cli ping   # 返回 PONG 说明正常
```

### 3. 启动后端

```bash
# 1）创建并激活虚拟环境
python -m venv venv

# Windows
venv\Scripts\activate

# Linux / macOS
# source venv/bin/activate

# 2）安装依赖
pip install -r requirements.txt

# 3）启动主程序（API + 调度器）
python main.py
```

- FastAPI 服务默认监听：`http://0.0.0.0:8002`
- 启动时会：
  - 初始化日志系统
  - 计算并写入首页 Redis 缓存
  - 在后台线程启动 API 服务
  - 在主线程启动调度器（定时采集 + 每日总结）

> 如需要使用 Gunicorn + Uvicorn 部署，可参考：

```bash
pip install gunicorn uvicorn
gunicorn -w 4 -k uvicorn.workers.UvicornWorker apis.app:app --bind 0.0.0.0:8002
```

此时可以单独运行调度器（可选）：

```bash
python -m jobs.scheduler
```

### 4. 启动前端

```bash
cd webui
npm install
npm run dev
```

前端开发服务器默认监听：`http://localhost:5173`  
访问时，前端会自动将请求发往 `http://当前host:8002`，与后端保持同源端口。

生产构建：

```bash
cd webui
npm run build
npm run preview  # 本地预览
```

将 `webui/dist` 目录部署到任意静态服务器（Nginx、CDN 等）即可。

---

## 🔌 API 概览

完整实现见 `apis/app.py` 和 `apis/api_ops.py`，这里只列出前端已使用的核心接口。

- **`GET /home`**
  - 描述：获取首页数据（「今日 + 昨日」聚合），优先走 Redis 缓存
  - 返回字段：
    - `twitter`: 推文列表
    - `youtube`: 视频列表
    - `arxiv`: 论文列表
    - （预留）`reddit`

- **`GET /getdata?date=MMDD`**
  - 描述：根据日期（`MMDD`，如 `0126`）查询三源在该日的数据
  - 返回结构同 `/home`，但只包含指定日期的数据

- **`GET /home/summaries`**
  - 描述：获取首页总结（基于「今日 + 昨日」数据），从 Redis 读取
  - 返回：
    - `twitter`: 当日 Twitter 总结
    - `youtube`: 当日 YouTube 总结
    - `arxiv`: 当日 arXiv 总结
    - `reddit`: 预留字段

- **`GET /summary?date=...`**
  - 描述：获取指定日期的日度总结（`YYYY-MM-DD` 或 `MMDD`）
  - 数据来源：`twitter.summary` / `youtube.summary` / `arxiv.summary` 表

- **`POST /discussion/analyze`**（流式）
  - 描述：基于当前数据，对指定讨论话题做热点分析，前端通过 `EventSource` / 流式接口消费

> 所有业务接口均需要签名头：`X-Timestamp` + `X-Signature`，由前端在 `src/utils/signature.ts` 自动生成。

---

## 📁 目录结构

只列出与当前版本强相关的核心目录：

- **后端**
  - `main.py`：主入口，同时启动 FastAPI + 调度器
  - `apis/`
    - `app.py`：FastAPI 应用与中间件、路由定义
    - `api_ops.py`：MySQL / Redis 访问与数据组装逻辑
    - `discussion_analyze.py`：Discussion 热点分析接口（流式输出）
  - `crawler/`
    - `crawler_twitter.py`：Twitter 官方 API 爬虫
    - `crawler_youtube.py`：YouTube Data API v3 爬虫
    - `crawler_arxiv.py`：arXiv API 爬虫
  - `core/`：三源完整处理流程（采集 → 增强 → 存储）
  - `augmenter/`：LLM 处理逻辑（Twitter / YouTube / arXiv 各自的增强策略）
  - `summary/summary.py`：每日跨源总结任务（写入三源 `summary` 表）
  - `jobs/scheduler.py`：定时调度（采集 + 每日总结 + home 缓存更新）
  - `models/`：Pydantic 数据模型
  - `storager/`：MySQL 初始化与读写封装
  - `utils/`：
    - `sql.py`：数据库连接与基础操作
    - `redis.py`：Redis 操作
    - `llm.py`：与 LLM 服务交互的封装
    - `logger.py`：统一日志
    - `signature.py`：请求签名验证
    - `rate_limit.py`：IP 限流
  - `config/`
    - `settings.py`：环境变量读取与调度器配置
    - `database.py`：数据库连接配置
    - `llms.py`：LLM 服务相关配置
    - `prompt/`：Twitter / YouTube / arXiv 日度总结等 Prompt 模板

- **前端（`webui/`）**
  - `src/main.tsx`：应用入口
  - `src/App.tsx`：主页面逻辑（数据加载、日期路由、过滤与布局）
  - `src/services/api.ts`：所有对后端 API 的调用与类型定义
  - `src/components/`
    - `TwitterCard.tsx` / `YouTubeCard.tsx` / `ArxivCard.tsx`：各源卡片展示
    - `DateSelect.tsx` / `DatePicker.tsx`：日期选择
    - `SearchBar.tsx`：搜索输入
    - `CategoryFilter.tsx`：分类筛选
    - `SummaryDialog.tsx`：日度总结弹窗
    - `DetailDialog.tsx`：内容详情弹窗
    - `ui/`：通用 UI 组件
  - `src/utils/`
    - `signature.ts`：前端请求签名生成
    - `constants.ts`：分类列表、颜色映射等
  - `src/types/`：公共类型定义

---

## 🛠️ 开发说明

- **调试采集流程**
  - 可单独运行 `core/twitter_core.py` / `core/youtube_core.py` / `core/arxiv_core.py`，逐步调试从「爬虫 → 增强 → 入库」的完整链路
  - 数据写入后，通过 `/home` 或 `/getdata` 即可在前端查看效果

- **调试每日总结**
  - 单独运行 `summary/summary.py` 中的 `generate_*_daily_summary` 函数，验证 LLM 输出与 DB 写入
  - 或等待调度器在配置时间点自动执行

- **前端开发**
  - 所有接口调用统一在 `src/services/api.ts` 中维护，新增后端接口时建议在此集中封装，组件只依赖类型与函数
  - 页面逻辑集中在 `App.tsx`，其余组件尽量保持「展示 + 轻逻辑」

---

## ✅ 小结

当前 README 已完全基于 **现有代码实现与前端行为** 重写：  
涵盖了最新的数据源（Twitter / YouTube / arXiv 官方 API）、调度与总结机制、API 约定以及前后端目录结构，可作为后续开发与部署的权威说明文档。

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
