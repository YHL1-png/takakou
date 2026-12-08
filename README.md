# 🌸 Takakou AI智能体专业技术自主学习平台

> 基于AI多智能体协同的个性化技术学习系统 · B站ACG二次元风格 · 面向赛事实战

## 📋 项目介绍

Takakou 是一套面向学习者的AI驱动专业技术自主学习平台。系统通过多个独立AI智能体协同工作，提供差异化学习路径、智能导学、技能测评、学习图谱、智能答疑、学习笔记AI总结等功能，解决传统学习内容固化、缺少个性化督导、学用脱节的痛点。

### ✨ 核心特性

- 🤖 **5个AI多智能体协同**：测评Agent、导学Agent、答疑Agent、评估Agent、笔记Agent
- 📊 **三维用户画像**：能力-性格-职业三维分析
- 🌳 **ECharts交互式技能图谱**：分层技能树，三色标记掌握状态
- 📝 **学习笔记AI总结**：自动提炼摘要与核心知识点清单
- 🌸 **ACG二次元首页**：AI助手人物立绘 + 打卡模块 + 进度看板 + 笔记预览
- 🎨 **B站ACG二次元风格**：主色#FB7299粉 + #00A1D6蓝，卡片圆角柔和阴影
- 💾 **SQLite本地数据库**：单文件存储，无需额外数据库服务

## 🚀 启动方式

### ✅ 开发调试启动（推荐开发者 / 演示稳定使用，不会闪退）

1. 进入 `project/backend` 目录
2. 双击运行 `dev.bat`
3. 等待控制台日志输出：`启动开发服务器: http://127.0.0.1:8000/`
4. 打开浏览器访问 `http://127.0.0.1:8000` 即可进入平台

> **说明**：`dev.bat` 会自动安装Python依赖并启动FastAPI开发服务器，稳定可靠，适合日常演示、参赛录屏和功能测试。

### ⚠️ 打包产物说明

项目可通过 `build.bat` 打包生成 `Takakou.exe`，但现阶段直接双击exe会因静态资源路径硬编码问题闪退，**不优先推荐使用exe启动**，仅作为打包成果展示。正常演示、参赛录屏、功能测试统一使用 `dev.bat` 方案。

## 📦 环境依赖

### 自动启动（推荐）

直接双击 `project/backend/dev.bat`，脚本自动安装依赖并启动服务。

### 手动启动

```bash
cd project/backend
pip install -r requirements.txt
python main.py
```

启动后浏览器访问 `http://127.0.0.1:8000/`。

### 核心依赖

| 依赖 | 版本 | 用途 |
|------|------|------|
| FastAPI | 0.136+ | RESTful API 框架 |
| Uvicorn | 0.49+ | ASGI 服务器 |
| Pydantic | 2.13+ | 数据校验 |
| python-jose | 3.x | JWT Token 生成与校验 |
| bcrypt | 5.x | 密码加密 |
| ECharts | 5.5 | 前端可视化（CDN引入） |

## 🛠 技术栈

| 层级 | 技术 | 说明 |
|------|------|------|
| 后端 | Python FastAPI | RESTful API 框架 |
| 数据库 | SQLite | 本地单文件数据库 |
| 鉴权 | JWT + bcrypt | Token鉴权 + 密码加密 |
| 前端 | HTML + JS + CSS | 原生三件套，无框架依赖 |
| 可视化 | ECharts + 纯SVG | 技能图谱/雷达图/人物立绘 |
| 打包 | PyInstaller | 打包为独立exe |
| UI风格 | B站ACG | 粉色+蓝色，卡片式布局 |

## 📁 目录结构

```
Takakou/
├─ project/
│  ├─ backend/                # FastAPI 后端
│  │  ├─ main.py              # 程序入口
│  │  ├─ database.py          # SQLite 数据库初始化（10张表）
│  │  ├─ models.py            # 数据模型与CRUD
│  │  ├─ schemas.py           # 接口入参出参模型
│  │  ├─ config.py            # 全局配置
│  │  ├─ requirements.txt     # Python 依赖
│  │  ├─ dev.bat              # 开发启动脚本（推荐）
│  │  ├─ build.bat            # PyInstaller 打包脚本
│  │  ├─ Takakou.spec         # PyInstaller 配置
│  │  ├─ routers/             # 接口路由（7个模块26个接口）
│  │  │  ├─ auth.py           # JWT鉴权
│  │  │  ├─ user.py           # 用户管理
│  │  │  ├─ assessment.py     # 职业测评
│  │  │  ├─ skill_graph.py    # 技能图谱
│  │  │  ├─ learning.py       # 个性化导学
│  │  │  ├─ qa.py             # 智能答疑
│  │  │  ├─ evaluate.py       # 学习评估
│  │  │  └─ note.py           # 学习笔记AI总结
│  │  ├─ agents/              # 多智能体（5个独立Agent）
│  │  │  ├─ base_agent.py     # Agent基类（双层架构）
│  │  │  ├─ assessment_agent.py
│  │  │  ├─ guide_agent.py
│  │  │  ├─ qa_agent.py
│  │  │  ├─ evaluate_agent.py
│  │  │  └─ note_agent.py     # 笔记总结Agent
│  │  └─ data/                # 数据库文件目录（运行时生成）
│  └─ frontend/               # 前端页面（9个）
│     ├─ index.html           # 首页（ACG升级版）
│     ├─ login.html           # 登录注册
│     ├─ assessment.html      # 职业测评
│     ├─ skill_graph.html     # 技能图谱
│     ├─ learning.html        # 个性化导学
│     ├─ qa.html              # 智能答疑
│     ├─ note.html            # 学习笔记AI总结
│     ├─ note_history.html    # 笔记历史
│     ├─ report.html          # 学习报告
│     ├─ css/style.css        # 全局样式（含ACG+响应式）
│     └─ js/ (api.js, chart.js, page.js)
├─ readme/README.md           # 本文档
├─ PPT/                       # 项目介绍PPT
├─ codedao_proof/             # 参赛证明材料
└─ video/                     # 演示视频（预留）
```

## 📡 接口文档概览

### 用户管理 `/api/user`
| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /register | 用户注册 |
| POST | /login | 用户登录 |
| GET | /profile | 获取个人档案 |
| PUT | /nickname | 更新昵称 |
| GET | /history | 查询历史学习记录 |

### 职业测评 `/api/assessment`
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /questionnaire | 获取测评问卷 |
| POST | /draft | 分步暂存答案 |
| POST | /submit | 提交测评生成画像 |
| GET | /profile | 查询用户画像 |

### 技能图谱 `/api/skill`
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /tree | 获取技能树ECharts JSON |
| PUT | /status | 更新技能掌握状态 |
| GET | /detail/{skill_id} | 查询技能详情 |

### 个性化导学 `/api/learning`
| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /path | 生成学习路径 |
| GET | /tasks | 获取学习任务 |
| PUT | /progress | 更新学习进度 |
| GET | /resume | 断点续学 |

### 智能答疑 `/api/qa`
| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /ask | 提交问题 |
| GET | /history | 查询对话历史 |

### 学习评估 `/api/evaluate`
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /exam/{skill_id} | 获取阶段测评试卷 |
| POST | /submit | 提交答卷生成报告 |
| GET | /report | 查询学习报告 |

### 学习笔记AI总结 `/api/note`
| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /summarize | AI总结笔记（不保存） |
| POST | /save | 保存笔记及AI总结 |
| GET | /list | 查询笔记列表（分页） |
| GET | /detail/{note_id} | 查询笔记详情 |
| DELETE | /{note_id} | 删除笔记 |

> 统一响应格式：`{"code": 200, "message": "ok", "data": {...}}`
> 鉴权方式：请求头 `Authorization: Bearer <token>`

## 🔄 业务闭环

```
注册账号 → 填写职业测评 → 生成三维画像 → 查看技能图谱
    → 获取个性化学习路径 → 按路径学习（断点续学）
    → 智能答疑辅助学习 → 学习笔记AI总结
    → 参加阶段测评 → 生成学习报告 → 根据报告调整学习路径
```

## 📌 项目更新说明

**本次更新**：首页新增ACG二次元风格吉祥物助手、打卡模块、学习进度看板、最近笔记预览模块，保留原有6大核心业务路由（职业测评、技能图谱、个性化导学、智能答疑、学习报告、多智能体协同），后端逻辑、`dev.bat`脚本完全不变。

新增功能采用**零侵入集成**策略：
- `index.html` 仅追加DOM容器与替换初始化调用
- `style.css` 末尾追加ACG样式与响应式断点
- `page.js` 末尾追加渲染函数，不改动现有函数
- 接口失败时静默降级展示模拟数据，保证首页始终可访问

## ❓ 常见问题

### Q：双击 Takakou.exe 闪退？
A：打包后的exe存在静态资源路径硬编码问题，优先使用 `dev.bat` 启动进行功能演示。

### Q：启动后无法访问页面？
A：请确认后端服务已启动，检查控制台是否显示 `启动开发服务器: http://127.0.0.1:8000/`。

### Q：数据库文件在哪里？
A：数据库文件位于 `project/backend/data/takakou.db`，运行时自动创建。

### Q：如何重置数据？
A：删除 `project/backend/data/takakou.db` 文件，重启服务即可自动重新初始化。

### Q：前端页面数据是写死的吗？
A：不是。全部前端数据从后端接口实时拉取，接口失败时降级展示模拟示例数据。

### Q：首页ACG装饰会影响功能吗？
A：不会。ACG人物立绘位于背景层（z-index:0），不拦截点击事件，内容层（z-index:1）正常交互。

## 📂 参赛材料说明

配套证明材料存放在 `codedao_proof` 文件夹，分类如下：

| 分类 | 内容 |
|------|------|
| IDE插件使用记录 | 码道CodeArts Agent使用过程截图 |
| Prompt对话截图 | 与AI智能体的交互对话记录 |
| 代码生成重构记录 | 代码生成、重构、优化过程 |
| 排错调试记录 | 问题定位与修复过程 |
| 码道控制台数据截图 | 研发流程控制台输出 |

## ⚙️ 配置说明

配置文件位于 `project/backend/config.py`，可通过环境变量覆盖：

| 环境变量 | 说明 | 默认值 |
|----------|------|--------|
| TAKAKOU_SECRET_KEY | JWT签名密钥 | takakou_dev_secret_key_2024_change_me |
| TAKAKOU_LLM_API_URL | 大模型API地址 | 空（未启用） |
| TAKAKOU_LLM_API_KEY | 大模型API密钥 | 空（未启用） |

系统采用"规则框架+大模型预留"双层架构，默认使用规则框架运行，无需大模型密钥。配置密钥后自动切换到大模型模式。

## 📄 许可证

本项目仅供学习与展示使用。