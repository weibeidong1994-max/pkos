# PKOS - Hermes Agent 集成指南

> 本文档交给 Hermes Agent，使其能够正确调用 PKOS 服务。

---

## 一、PKOS 是什么

PKOS（Personal Knowledge Operating System）是一个个人知识操作系统，基于 FastAPI 构建，运行在 `http://localhost:8001`。

**核心功能**：
- 📝 **保存/记录**：将内容存入知识库（inbox），自动分类、打标签、生成摘要
- 📄 **文章输出**：根据主题生成文章，保存到 output 目录

---

## 二、什么时候调用 PKOS

当用户提到以下任意关键词时，**必须立即调用 PKOS**：

| 意图 | 关键词 |
|------|--------|
| 保存/记录 | 保存、记录、知识库、存档、记下来、记一下、save |
| 整理成文章 | 整理成文章、生成文章、写成文章、输出文章 |
| 发布到平台 | 发到公众号、发公众号、发小红书、发知乎、发即刻 |

**注意**：所有内容处理（入库、分类、文章撰写）都由 PKOS 执行，Hermes **不要**自己生成文章内容或保存文件。

---

## 三、意图规则与消息前缀

PKOS 根据消息内容识别用户意图。为了让 PKOS 正确区分"仅保存"和"保存并输出"，**Hermes 必须在原文前加上对应前缀**：

| 用户意图 | Hermes 操作 | 消息前缀 | 示例 |
|----------|-------------|----------|------|
| 仅保存/记录 | 加前缀后发送给 PKOS | `保存：` | `保存：今天读到一个关于AI的观点...` |
| 整理成文章 | 加前缀后发送给 PKOS | `整理成文章：` | `整理成文章：今天读到一个关于AI的观点...` |
| 生成文章 | 加前缀后发送给 PKOS | `生成文章：` | `生成文章：AI时代的产品策略` |
| 发到公众号 | 加前缀后发送给 PKOS | `发到公众号：` | `发到公众号：关于AI恐惧的思考` |
| 发小红书 | 加前缀后发送给 PKOS | `发小红书：` | `发小红书：我的AI使用心得` |
| 发知乎 | 加前缀后发送给 PKOS | `发知乎：` | `发知乎：AI对教育的冲击` |

**前缀的作用**：PKOS 的 `MessageHandler` 通过检测前缀决定是"仅保存"还是"保存并生成文章"。

---

## 四、API 端点

### 4.1 接收消息（主要端点）

**Endpoint**: `POST http://localhost:8001/agent/receive`

**Request Format**:
```json
{
  "msg_id": "<唯一ID，建议用uuid>",
  "user_id": "<用户ID>",
  "chat_id": "<对话ID，用于回调通知>",
  "timestamp": <Unix时间戳>,
  "content": [
    {
      "type": "text",
      "data": "<带前缀的用户原文>"
    }
  ]
}
```

**重要字段说明**：
- `msg_id`: 唯一消息标识，用于追踪
- `chat_id`: 对话/频道标识，PKOS 处理完成后会通过此 ID 回调通知
- `content[0].data`: **必须包含意图前缀**（如 `整理成文章：`）

**Response Format**:
```json
{
  "status": "received",
  "inbox_id": "20260425-143052",
  "msg_type": "note"
}
```

**调用示例（curl）**:
```bash
curl -X POST http://localhost:8001/agent/receive \
  -H "Content-Type: application/json" \
  -d '{
    "msg_id": "msg-001",
    "user_id": "user-001",
    "chat_id": "chat-001",
    "timestamp": 1714043452,
    "content": [
      {
        "type": "text",
        "data": "整理成文章：今天学习到的三个产品设计原则..."
      }
    ]
  }'
```

### 4.2 健康检查

**Endpoint**: `GET http://localhost:8001/health`

**Response**:
```json
{
  "status": "ok",
  "version": "2.0.0",
  "timestamp": "2026-04-25T14:30:52"
}
```

### 4.3 手动创建输出任务（可选）

如果用户明确要求生成文章但没有保存上下文：

**Endpoint**: `POST http://localhost:8001/api/output`

**Request Format**:
```json
{
  "query": "AI时代的产品策略",
  "genre": "long_article",
  "channel": "wechat"
}
```

### 4.4 重试失败任务

**Endpoint**: `POST http://localhost:8001/api/retry/{inbox_id}`

---

## 五、处理流程

```
用户输入 → Hermes 识别意图 → 添加前缀 → POST /agent/receive
                                              ↓
                                    PKOS 同步保存到 inbox
                                              ↓
                                    PKOS 异步 LLM 分类
                                              ↓
                              检测意图前缀：保存 / 整理成文章 / 发到公众号...
                                              ↓
                                    ├─ 仅保存 → 通知已记录
                                    └─ 保存并输出 → 调用 OutputEngine 生成文章
                                                        ↓
                                              通知文章生成完成
```

**注意**：
- PKOS 会异步处理（2-3 分钟），不会立即返回文章
- PKOS 处理完成后会尝试回调通知（如果 OpenClaw/Hermes 有接收端点）
- 文章生成成功后保存在 `data/output/YYYYMMDD-HHMMSS-{标题}.md`

---

## 六、错误处理

| 场景 | Hermes 操作 |
|------|-------------|
| PKOS 未启动 | 提示用户 PKOS 服务未运行，建议启动 |
| 保存失败 | 记录错误日志，告知用户保存失败 |
| 文章生成失败 | PKOS 会返回 inbox_id，可建议用户重试 |
| 回调失败 | PKOS 核心功能不受影响，只是无法收到完成通知 |

---

## 七、Hermes 绝不能做的事

- ❌ **不要**自己调用 LLM 写文章
- ❌ **不要**自己创建 .md 文件保存内容
- ❌ **不要**修改或编辑 PKOS 生成的文章内容
- ❌ **不要**在 workspace 中创建 `data/output/` 或类似目录
- ❌ **不要**把内容保存到本地文件再告诉用户已保存

**Hermes 唯一职责**：识别意图 → 添加前缀 → 转发给 PKOS `/agent/receive`。

---

## 八、配置信息

| 配置项 | 值 |
|--------|-----|
| PKOS 服务地址 | `http://localhost:8001` |
| 项目路径 | `/Users/weibeidong/Documents/pkos` |
| 版本 | 2.1.0 |
| 启动命令 | `cd /Users/weibeidong/Documents/pkos && bash scripts/start.sh` |
| 停止命令 | `cd /Users/weibeidong/Documents/pkos && bash scripts/stop.sh` |

---

*文档版本: 1.0.0*
*对应 PKOS 版本: 2.1.0*
