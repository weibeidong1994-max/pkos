# PKOS - Personal Knowledge Operating System

> 本文档用于上下文恢复。下次对话发送此文档，即可恢复对项目的完整理解。

---

## 一、项目概述

PKOS 是一个**个人知识操作系统**（Personal Knowledge Operating System），基于 FastAPI 构建，提供统一的知识收集、分类、存储、编译和输出能力。

**当前路径**: `/Users/weibeidong/Documents/pkos`
**服务端口**: `8001`
**技术栈**: Python 3.14, FastAPI, Uvicorn, OpenAI SDK

---

## 二、架构与核心模块

```
pkos/
├── src/
│   ├── api/main.py          # FastAPI 主应用 + 生命周期管理
│   ├── core/
│   │   └── message_handler.py   # 消息处理器 + OpenClaw 回调客户端 + 意图路由
│   ├── llm/
│   │   └── client.py        # LLM 抽象层（统一调用接口）
│   ├── storage/
│   │   └── markdown_storage.py  # Markdown 文件存储（inbox/wiki/output）
│   ├── compile/
│   │   └── compiler.py      # 编译引擎（inbox → wiki，当前为占位）
│   ├── output/
│   │   └── output_engine.py # 输出引擎（文章生成，支持渠道/体裁模板）
│   ├── spark/
│   │   └── spark_engine.py  # Spark 引擎（发散思维，当前为占位）
│   ├── onepager/
│   │   └── onepager_engine.py   # OnePage 信息图生成
│   └── minimax_mcp/
│       └── minimax_client.py    # MiniMax Coding Plan MCP 客户端（搜索+识图）
├── config/config.yaml       # 统一配置文件
├── docs/output-config.md    # 文章输出配置规格书（单一事实来源）
├── scripts/start.sh         # 启动脚本
├── scripts/stop.sh          # 停止脚本
├── data/                    # 数据目录
│   ├── inbox/               # 原始收集内容
│   ├── wiki/                # 编译后的知识库
│   ├── output/              # 生成的文章输出
│   └── metrics/             # 统计指标
└── logs/pkos.log            # 运行日志
```

### 2.1 核心数据流

```
Hermes/OpenClaw → POST /agent/receive
                    ↓
            [MessageHandler.handle_envelope_sync]
                    ↓（<500ms 立即返回）
              保存到 data/inbox/{id}-{标题}.md
                    ↓
            [BackgroundTasks] 异步处理
                    ↓
            [MessageHandler.process_envelope_async]
                    ↓
              LLM 分类 + 标签提取
                    ↓
              更新 inbox 文件
                    ↓
              检测意图 → 识别 channel/genre → 触发 OutputEngine
                    ↓
              保存到 data/output/YYYYMMDD-HHMMSS-{标题}.md
                    ↓
              回调 Hermes/OpenClaw (localhost:8002)
```

### 2.2 各模块状态

| 模块 | 状态 | 说明 |
|------|------|------|
| `api/main.py` | ✅ 完整 | 10 个 API 端点 |
| `llm/client.py` | ✅ 完整 | 支持 openai/zai/minimax，带 `<think>` 过滤 |
| `storage/markdown_storage.py` | ✅ 完整 | inbox 读写 + frontmatter + 智能标题提取 |
| `core/message_handler.py` | ✅ 完整 | 意图路由表 → channel/genre 精确映射 |
| `output/output_engine.py` | ✅ 完整 | 渠道/体裁模板 + Prompt 组装 + system_prompt |
| `compile/compiler.py` | ⚠️ 占位 | 仅返回空结果，待实现 |
| `spark/spark_engine.py` | ⚠️ 占位 | 仅返回示例内容，待实现 |
| `onepager/onepager_engine.py` | ✅ 完整 | 依赖项目根目录 `onepager/SKILL.md` |
| `minimax_mcp/minimax_client.py` | ✅ 完整 | MCP 客户端，封装 web_search + understand_image |
| `docs/output-config.md` | ✅ 完整 | 文章输出配置规格书（单一事实来源） |

---

## 三、API 端点

| 方法 | 路径 | 功能 |
|------|------|------|
| GET | `/` | 根路径，返回服务信息 |
| GET | `/health` | 健康检查 |
| POST | `/agent/receive` | 接收 Hermes/OpenClaw 消息信封 |
| POST | `/api/output` | 手动创建输出任务 |
| POST | `/api/retry/{inbox_id}` | 重新处理 inbox 条目 |
| POST | `/api/compile` | 手动触发编译任务 |
| POST | `/api/onepager` | 生成 OnePage 信息图 |
| GET | `/api/onepager/styles` | 获取设计风格列表 |
| GET | `/api/onepager/sizes` | 获取尺寸列表 |
| GET | `/api/onepager/densities` | 获取密度列表 |
| POST | `/api/search` | MiniMax MCP 网络搜索 |
| POST | `/api/understand_image` | MiniMax MCP 图片理解 |
| GET | `/api/mcp/health` | MCP 健康检查（返回可用工具列表） |

---

## 四、配置文件详解

**文件**: `config/config.yaml`

```yaml
llm:
  primary:
    provider: minimax          # 当前: minimax
    model: minimax-m2.7        # 当前: MiniMax M2.7
    api_key: "sk-..."
    base_url: "https://api.minimaxi.com/v1"
    max_tokens: 196608         # MiniMax M2.7 API 上限

input:
  trigger_keywords: ["保存", "记录", "知识库", "存档", "记下来"]
  openclaw:
    notify_url: "http://localhost:8002/openclaw/notify"

paths:
  inbox: "./data/inbox"
  wiki: "./data/wiki"
  output: "./data/output"
  metrics: "./data/metrics"
  archive: "./data/archive"

compile:
  schedule: "0 */6 * * *"
  min_inbox_items: 1
  auto_compile: true

mcp:
  enabled: true
  minimax:
    command: "uvx"
    api_key: ""
    api_host: "https://api.minimaxi.com"
    timeout: 60.0

server:
  host: "0.0.0.0"
  port: 8001
```

---

## 五、开发与调整记录

### 5.11 文章输出配置文档化 + 渠道/体裁模板系统

**背景**: 用户希望文章输出的 prompt 模板、体裁、渠道等配置集中管理，修改配置文档即可更新代码行为。

**新增文件**:
- `docs/output-config.md`: 文章输出配置规格书，包含：
  - 全局参数（temperature=0.75, max_tokens=80000, system_prompt）
  - 6 个渠道配置（blog/wechat/zhihu/xiaohongshu/jike/twitter）
  - 5 种体裁配置（long_article/tutorial/review/opinion/story）
  - 意图路由表（前缀 → channel/genre 映射）
  - Prompt 组装规则说明

**修改文件**:
- `src/core/message_handler.py`:
  - 新增 `_INTENT_ROUTES` 意图路由表，前缀精确映射到 (channel, genre)
  - `_detect_intent()` 返回 `{"intent", "channel", "genre"}` 字典
  - `_extract_query()` 同时去除保存前缀和输出前缀
  - `process_envelope_async()` 将检测到的 channel/genre 传给 OutputEngine
- `src/output/output_engine.py`:
  - 新增 `CHANNELS` 和 `GENRES` 配置字典（内联，与文档同步）
  - 新增 `SYSTEM_PROMPT` 全局角色设定
  - 新增 `_build_prompt()` 方法：按"平台要求 → 文章结构 → 主题 → 关联知识 → 补充说明"组装 prompt
  - `create_output()` 使用 system_prompt，temperature=0.75，默认 channel=blog

**默认渠道**: 无明确渠道前缀时，默认 `channel=blog, genre=long_article`

**意图路由表**:

| 前缀 | 渠道 | 体裁 |
|------|------|------|
| `保存：` | — | —（仅保存） |
| `整理成文章：` | **blog** | long_article |
| `生成文章：` | **blog** | long_article |
| `发到公众号：` | wechat | long_article |
| `发小红书：` | xiaohongshu | opinion |
| `发知乎：` | zhihu | opinion |
| `发即刻：` | jike | opinion |
| `发twitter：` | twitter | opinion |

### 5.10 标题提取优化：去除意图前缀 + 智能截断

**背景**: 文件名包含"保存："等前缀字样；20 字符硬截断导致词被切分。

**修改文件**:
- `src/storage/markdown_storage.py`:
  - `_safe_filename_title()`: max_length 20 → 50
  - 新增 `_INTENT_PREFIXES` 列表，提取标题时自动去除前缀
  - 新增三级智能截断：中文标点 → 空格/英文标点 → 中英文边界
- `src/output/output_engine.py`:
  - 同样的 `_safe_filename_title()` 优化
  - 移除 `max_length=20` 硬编码，统一使用默认值 50

### 5.9 意图识别优化：区分"仅保存"与"保存并输出"

**背景**: 用户要求根据 Hermes/OpenClaw 输入不同，决定只是保存，还是保存并输出文章。

**修改文件**:
- `src/core/message_handler.py`:
  - 拆分 `OUTPUT_INTENT_KEYWORDS`，移除含"保存"的混合关键词
  - 新增 `SAVE_ONLY_KEYWORDS`（保存、记录、知识库等）
  - 新增 `OUTPUT_INTENT_PREFIXES`（`整理成文章：`、`发到公众号：`等客户端前缀）
  - 重写 `_detect_intent()` 方法：先匹配前缀 → 再匹配关键词 → 默认 save_only
  - `process_envelope_async` 改为根据 `intent` 字段分流处理
- `~/.openclaw/workspace/skills/pkos/SKILL.md`:
  - 更新意图前缀规则表，明确"保存："前缀表示仅保存
  - 新增"发知乎"前缀
- `docs/hermes-integration-guide.md`（新增）:
  - 供 Hermes Agent 读取的调用指南

### 5.1 项目迁移

- **从**: `/Users/weibeidong/Documents/code_projects/claudecode/pkos`
- **到**: `/Users/weibeidong/Documents/pkos`
- 排除项: `venv/`, `logs/`, `.DS_Store`, `.claude/`
- 在新目录重建了虚拟环境并安装依赖

### 5.2 Bug 修复：chat_id 硬编码

**问题**: `message_handler.py` 中 `process_envelope_async` 丢失了原始 `chat_id`，所有异步回调的 `chat_id` 被硬编码为 `"retry"`，导致通知发送到错误的对话。

**修改文件**:
- `src/storage/markdown_storage.py`: `InboxEntry` 增加 `chat_id` 字段，保存/加载时持久化到 frontmatter metadata
- `src/core/message_handler.py`:
  - `handle_envelope_sync` 中设置 `entry.chat_id = chat_id`
  - `process_envelope_async` 增加 `chat_id` 参数
  - 所有 6 处 notify 调用使用 `target_chat_id = entry.chat_id or chat_id`
- `src/api/main.py`: `/agent/receive` 异步任务调用时传递 `envelope.chat_id`

### 5.3 LLM 模型更换

**原始**: 智谱 AI `GLM-4.7`（OpenAI 兼容协议）
**当前**: MiniMax `minimax-m2.7`（OpenAI 兼容协议）

**关键变更**:
- `src/llm/client.py`:
  - `minimax` provider 直接走 OpenAI SDK（base_url: `https://api.minimaxi.com/v1`）
  - 新增 `<think>...</think>` 标签自动过滤（MiniMax M2.7 的推理过程会输出在 content 中）
- `config/config.yaml`: 更新 provider/model/base_url/api_key/max_tokens

### 5.4 Onepager 迁移 + 端口服务 Review + OpenClawClient 配置修复

- `onepager/SKILL.md` 已在当前项目根目录
- PKOS 仅监听 **8001** 端口
- `message_handler.py` 中 `OpenClawClient` 回调地址从硬编码改为从配置读取

### 5.5 新增：MiniMax Coding Plan MCP 接入

- `src/minimax_mcp/`: MCP 客户端封装（web_search + understand_image）
- `src/api/main.py`: 新增 `/api/search`、`/api/understand_image`、`/api/mcp/health`

### 5.6 OpenClaw 角色重新定义：只作为输入渠道

- OpenClaw 绝不自己生成文章内容、绝不创建 .md 文件
- OpenClaw 唯一职责：识别意图 → 将原文（含意图前缀）发送给 PKOS `/agent/receive`

### 5.7 data 目录清理与结构调整

- inbox 和 output 均为平铺结构，无子文件夹
- 文件名格式：`YYYYMMDD-HHMMSS-{标题}.md`

### 5.8 文件名加入中文标题

- inbox: `{id}-{标题}.md`
- output: `YYYYMMDD-HHMMSS-{标题}.md`
- 标题来源：用户原文第一行，去除意图前缀

---

## 六、已知问题与注意事项

### 6.1 OpenClaw/Hermes 回调

- 回调地址: `http://localhost:8002/openclaw/notify`
- 如果外部服务未启动，PKOS 日志会报 `[OpenClawClient] 回调失败`
- PKOS 核心功能不受影响，只是无法收到回调通知

### 6.2 start.sh 启动提示

`scripts/start.sh` 最后可能显示 `❌ PKOS 服务启动失败`，这是**误报**（nohup 与 curl 健康检查的竞争条件）。实际服务通常已正常启动，以 `curl http://localhost:8001/health` 为准。

### 6.3 占位模块

- `CompileEngine.compile_all()` 目前只返回空结果，未实现真正的 inbox → wiki 编译逻辑
- `SparkEngine.generate_spark()` 目前只返回示例内容

### 6.4 Onepager 依赖

`OnepagerEngine` 依赖项目根目录 `onepager/SKILL.md`，迁移时已随项目一起复制，功能正常。

### 6.5 MCP 计费说明

MiniMax Coding Plan MCP 按次计费：
- `web_search` 每次调用消耗 1 Prompt 额度
- `understand_image` 每次调用消耗 1 Prompt 额度
- 各套餐 5 小时窗口限制：Starter 40次 / Plus 100次 / Max 300次 / Ultra 2000次

### 6.6 API Key 安全

`config/config.yaml` 中 API Key 为明文存储。如需更安全的管理，建议改为环境变量读取。

### 6.7 输出配置修改流程

如需调整文章输出的 prompt、风格、体裁等：
1. 编辑 `docs/output-config.md`
2. 通知 Kimi "按 output-config.md 更新代码"
3. Kimi 将文档中的配置同步到 `output_engine.py` 和 `message_handler.py`

---

## 七、运维命令

```bash
# 进入项目目录
cd /Users/weibeidong/Documents/pkos

# 启动服务
bash scripts/start.sh

# 停止服务
bash scripts/stop.sh

# 查看服务状态
curl http://localhost:8001/health

# 查看日志
tail -f logs/pkos.log

# 查看进程
ps -p $(cat logs/pkos.pid) -o pid,command

# 手动测试 LLM
cd /Users/weibeidong/Documents/pkos
source venv/bin/activate
python -c "
import asyncio
from src.llm.client import LLMClient
async def test():
    client = LLMClient(provider='minimax', model='minimax-m2.7', api_key='...', base_url='https://api.minimaxi.com/v1', max_tokens=196608)
    r = await client.chat('你好')
    print(r)
asyncio.run(test())
"

# 测试 MCP 搜索
curl -X POST http://localhost:8001/api/search \
  -H "Content-Type: application/json" \
  -d '{"query":"关键词"}'

# 测试 MCP 图片理解
curl -X POST http://localhost:8001/api/understand_image \
  -H "Content-Type: application/json" \
  -d '{"image_url":"/path/to/image.jpg","prompt":"描述图片内容"}'

# 测试 MCP 健康检查
curl http://localhost:8001/api/mcp/health

# 测试文章输出（blog 渠道）
curl -X POST http://localhost:8001/api/output \
  -H "Content-Type: application/json" \
  -d '{"query":"vibe coding 的价值","channel":"blog","genre":"long_article"}'
```

---

## 八、快速上下文恢复检查清单

发送此文档后，我应该确认以下状态：

- [ ] 服务是否正在运行 (`curl http://localhost:8001/health`)
- [ ] 当前 LLM provider/model 配置
- [ ] 最近一次代码变更是否已生效
- [ ] `logs/pkos.log` 中是否有异常

---

*文档生成时间: 2026-04-26*
*项目版本: 2.2.0*
