
# PKOS 系统逻辑图 (Coding Agent Reference)

## 🔁 核心数据流

```
┌──────┐    ┌──────┐    ┌─────────────┐    ┌─────────────────┐    ┌──────────┐    ┌─────────────┐
│  我   │───>│ 飞书  │───>│  OpenClaw   │───>│ OpenClaw Skill  │───>│ 消息处理  │───>│  知识库      │
│      │    │      │    │  (webhook)  │    │ (路由/触发)      │    │  服务     │    │ (wiki/inbox) │
└──────┘    └──────┘    └─────────────┘    └─────────────────┘    └─────┬────┘    └──────┬──────┘
                                                                        │                │
                                                                        │ 调用LLM        │
                                                                        │ 分类/标签/摘要   │
                                                                        ▼                │
                                                                  ┌──────────┐           │
                                                                  │ LLM 抽象层│           │
                                                                  └──────────┘           │
                                                                                         │
                                                                       ┌─────────────────┘
                                                                       │ 写入知识库的同时触发
                                                                       ▼
                                                                 ┌───────────┐
                                                                 │  输出服务   │
                                                                 │ 体裁×媒体  │
                                                                 └─────┬─────┘
                                                                       │
                                                                       ▼
                                                                ┌──────────────┐
                                                                │ Markdown 文章 │
                                                                └──────┬───────┘
                                                                       │
                                                                       │ 反向写入
                                                                       ▼
                                                                ┌──────────────┐
                                                                │   知识库      │
                                                                │ (补充原文)    │
                                                                └──────────────┘
```

## 📦 模块职责清单

```
模块                      │ 职责                              │ 端口/位置
─────────────────────────┼───────────────────────────────────┼──────────────
OpenClaw                 │ 接收飞书 webhook，路由到 Skill      │ 外部平台
OpenClaw Skill           │ 关键词匹配，触发消息处理服务         │ OpenClaw 配置
消息处理服务 (PKOS Core)  │ 接收消息 → 调LLM → 写入知识库       │ :8001
LLM 抽象层               │ 统一调用入口，模型路由，降级/重试     │ 内部模块
知识库                    │ inbox/ (原始引子) + wiki/ (结构化)  │ 本地文件系统
输出服务                  │ 素材检索 → 体裁×媒体模板 → 生成文章  │ :8001 内部模块
```

## 🔀 关键流程（4条数据路径）

```
路径①  消息进入
       飞书 → OpenClaw → Skill → 消息处理服务
       ｜
       ｜  消息处理服务内部：
       ｜  raw_message
       ｜    ├─→ LLM.classify()    → content_type (idea/link/note/log/media)
       ｜    ├─→ LLM.tag_summarize() → tags + summary
       ｜    └─→ LLM.find_related() → related wiki pages
       ▼

路径②  写入知识库
       处理后的消息 (引子)
         ├─→ inbox/{timestamp}.md     ← 原始记录 + 元数据
         └─→ wiki/{topic}.md          ← 编译整合到主题页 (可定时/实时)

路径③  触发输出
       写入知识库 ──同时──→ 输出服务
                            ├─ 检索相关素材 (从 wiki + inbox)
                            ├─ 加载模板 (体裁 YAML + 渠道 YAML)
                            ├─ LLM.generate() → 初稿
                            └─ 输出 → data/output/{task_id}/v1.md

路径④  反向同步
       output/v1.md ──反向写入──→ wiki/{topic}.md
                                  在原始引子页面追加：
                                  ## 已输出内容
                                  - [小红书图文] output/xxx/v1.md
                                  - [公众号长文] output/xxx/v1.md
```

## 🧠 核心概念：引子模型

```
引子 (Spark Seed)
  ＝ 一条灵感/想法/分享/记录

  生命周期：
  ┌─────────┐     ┌──────────┐     ┌──────────┐     ┌──────────┐
  │  raw     │────>│ enriched │────>│ connected│────>│ published│
  │  原始记录 │     │ LLM补充   │     │ 建立关联  │     │ 输出成文  │
  └─────────┘     └──────────┘     └──────────┘     └──────────┘

  一个引子可以：
  - 独立输出为一篇内容
  - 多个引子聚合输出为一篇深度内容
  - 输出后的文章反哺知识库，成为新的知识节点
```

## 📂 数据目录结构

```
data/
├── inbox/                    # 原始引子
│   └── 20260408-113000.md    # 每条消息一个文件
├── wiki/                     # 结构化知识库
│   ├── 认知偏差.md            # 主题页（多个引子编译而成）
│   └── 产品设计.md
├── output/                   # 输出产物 ← 新增
│   └── out-20260408-a1b2/
│       ├── meta.yaml         # 任务元数据 (体裁/渠道/素材来源)
│       ├── v1.md             # 第一版
│       └── v2.md             # 修改后版本
└── metrics/                  # LLM 调用日志
    └── llm-metrics-2026-04-08.jsonl
```

## ⚙️ 配置要点 (config.yaml)

```yaml
# 消息处理
input:
  trigger_keywords: ["保存", "记录", "知识库", "存档", "记下来"]

# LLM 抽象层
llm:
  models:
    heavy: { provider: anthropic, model: claude-sonnet-4 }   # 编译/输出
    light: { provider: anthropic, model: claude-haiku-3 }    # 分类/标签

# 编译
compile:
  schedule: "0 */6 * * *"     # 每6小时
  auto_compile: true

# 输出服务
output:
  templates_dir: "src/output/templates"
  output_dir: "data/output"
  auto_output: false          # 是否写入知识库时自动触发输出
  reverse_sync: true          # 输出文章反向同步到知识库
```

## ✅ Coding Agent 检查清单

```
□ 路径① 消息能从飞书 → OpenClaw → Skill → 消息处理服务 完整到达
□ 路径② 消息处理后能正确写入 inbox/ 和 wiki/
□ 路径③ 写入知识库后能触发输出服务（手动或自动）
□ 路径④ 输出的 markdown 能反向同步到对应的 wiki 页面
□ LLM 调用全部走 LLM 抽象层（不直接调用 API）
□ 输出模板（体裁 YAML + 渠道 YAML）能正确加载和合并
□ 每条引子的状态流转：raw → enriched → connected → published 可追踪
□ output/ 目录结构正确，版本管理正常
```

