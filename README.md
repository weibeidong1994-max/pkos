# PKOS - Personal Knowledge Operating System

个人知识操作系统：统一的知识收集、分类、存储、编译和输出。

**技术栈**: Python 3.14, FastAPI, Uvicorn, OpenAI SDK, MiniMax MCP
**端口**: `8001`
**路径**: `/Users/weibeidong/Documents/pkos`

## 功能

- **消息接收**: 通过 `/agent/receive` 接收 Hermes/OpenClaw 消息，自动分类和标签
- **SNS 内容采集**: 通过 `/api/ingest` 接收社交平台内容（小红书等），图片 OCR + 入库
- **文章生成**: 支持 6 个渠道（blog/wechat/zhihu/xiaohongshu/jike/twitter）× 5 种体裁
- **OnePage 信息图**: 基于 SKILL.md 生成信息图
- **MiniMax MCP**: 网络搜索 + 图片理解（OCR）
- **LLM 抽象层**: 统一调用接口，支持 openai/zai/minimax，带 `<think>` 过滤

## 快速开始

```bash
cd /Users/weibeidong/Documents/pkos
source venv/bin/activate
bash scripts/start.sh
curl http://localhost:8001/health
```

## API 端点

| 方法 | 路径 | 功能 |
|------|------|------|
| GET | `/` | 服务信息 |
| GET | `/health` | 健康检查 |
| POST | `/agent/receive` | 接收 Hermes/OpenClaw 消息信封 |
| POST | `/api/ingest` | SNS 内容采集（小红书等） |
| POST | `/api/output` | 手动创建输出任务 |
| POST | `/api/retry/{inbox_id}` | 重新处理 inbox 条目 |
| POST | `/api/compile` | 手动触发编译任务 |
| POST | `/api/onepager` | 生成 OnePage 信息图 |
| GET | `/api/onepager/styles` | 设计风格列表 |
| GET | `/api/onepager/sizes` | 尺寸列表 |
| GET | `/api/onepager/densities` | 密度列表 |
| POST | `/api/search` | MiniMax MCP 网络搜索 |
| POST | `/api/understand_image` | MiniMax MCP 图片理解 |
| GET | `/api/mcp/health` | MCP 健康检查 |

## SNS 内容采集

接收 Hermes 抓取的社交平台内容，执行图片 OCR，存储到 inbox。

**请求体** (`IngestRequest`):

```json
{
  "source": "xiaohongshu",
  "url": "https://www.xiaohongshu.com/explore/xxx",
  "title": "笔记标题",
  "text": "正文内容",
  "images": ["/local/path/img.jpg"],
  "image_urls": ["http://cdn.example.com/img.jpg"],
  "tags": ["标签1", "标签2"],
  "chat_id": "hermes-session",
  "intent_prefix": "保存："
}
```

**处理流程**:
1. 同步阶段（<500ms）：验证 + 保存标题/正文/图片 URL 到 inbox
2. 异步阶段（后台）：下载远程图片 → OCR → 更新 inbox → 可选触发文章生成

**intent_prefix 规则**:
- `保存：`、`记录：`、`知识库：` 等 → 仅保存，不生成文章
- `整理成文章：`、`发到公众号：` 等 → 触发文章生成

## 目录结构

```
pkos/
├── src/
│   ├── api/main.py              # FastAPI 主应用 + 端点
│   ├── core/message_handler.py  # 消息处理 + 意图路由
│   ├── llm/client.py            # LLM 抽象层
│   ├── storage/markdown_storage.py  # Markdown 存储
│   ├── compile/compiler.py      # 编译引擎（占位）
│   ├── output/output_engine.py  # 文章输出引擎
│   ├── spark/spark_engine.py    # Spark 引擎（占位）
│   ├── onepager/onepager_engine.py  # OnePage 信息图
│   ├── minimax_mcp/minimax_client.py  # MCP 客户端
│   └── ingest/ingest_engine.py  # SNS 采集引擎
├── config/config.yaml           # 配置文件
├── docs/output-config.md        # 文章输出配置规格书
├── scripts/start.sh, stop.sh    # 启停脚本
├── data/
│   ├── inbox/                   # 原始收集内容
│   ├── wiki/                    # 编译后的知识库
│   ├── output/                  # 生成的文章
│   └── metrics/                 # 统计指标
└── logs/pkos.log                # 运行日志
```

## 配置

`config/config.yaml`:

```yaml
llm:
  primary:
    provider: minimax
    model: minimax-m2.7
    api_key: "sk-..."
    base_url: "https://api.minimaxi.com/v1"
    max_tokens: 196608

mcp:
  enabled: true
  minimax:
    api_host: "https://api.minimaxi.com"
    timeout: 60.0

server:
  host: "0.0.0.0"
  port: 8001
```

## 运维

```bash
# 启动/停止
bash scripts/start.sh
bash scripts/stop.sh

# 健康检查
curl http://localhost:8001/health

# 查看日志
tail -f logs/pkos.log

# 测试 OCR
curl -X POST http://localhost:8001/api/understand_image \
  -H "Content-Type: application/json" \
  -d '{"image_url":"/path/to/image.jpg","prompt":"提取文字"}'

# 测试搜索
curl -X POST http://localhost:8001/api/search \
  -H "Content-Type: application/json" \
  -d '{"query":"关键词"}'
```

## 上下文恢复

发送 `CONTEXT.md` 即可恢复完整项目上下文。
