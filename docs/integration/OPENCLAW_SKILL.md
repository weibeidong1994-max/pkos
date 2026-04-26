# OpenClaw PKOS Skill

OpenClaw 与 PKOS（个人知识操作系统）的交互技能。

## 功能

- 接收用户消息并保存到知识库
- 自动检测输出意图并生成文章
- 支持多次回调通知用户处理进度
- 支持失败重试

## 触发关键词

- 保存
- 记录
- 知识库
- 存档
- 记下来

## 使用方法

### 1. 保存消息到知识库

用户发送消息后，skill 会自动：
1. 立即回复"已收到消息"
2. 保存到知识库后回复"已保存"
3. 如果检测到输出意图，开始生成文章
4. 文章生成完成后回复结果

### 2. 生成文章

在消息中包含输出关键词，例如：
- "记录并整理成文章"
- "生成公众号文章"
- "帮我输出"

### 3. 重试失败的任务

如果文章生成失败，可以回复：
```
重试 {inbox_id}
```

## API 端点

### POST /agent/receive

接收 OpenClaw 转发的消息信封。

**请求格式：**
```json
{
  "msg_id": "message-id",
  "user_id": "user-id",
  "chat_id": "chat-id",
  "timestamp": 1234567890,
  "content": [
    {
      "type": "text",
      "data": "消息内容"
    }
  ]
}
```

**响应格式：**
```json
{
  "status": "received",
  "inbox_id": "20260408-123456",
  "msg_type": "idea"
}
```

### POST /api/retry/{inbox_id}

重新处理指定的 inbox 消息。

**响应格式：**
```json
{
  "status": "retry_started",
  "inbox_id": "20260408-123456",
  "message": "✅ 已开始重新处理"
}
```

## 配置

在 `config/config.yaml` 中配置：

```yaml
input:
  trigger_keywords: ["保存", "记录", "知识库", "存档", "记下来"]
  openclaw:
    notify_url: "http://localhost:8002/openclaw/notify"

output:
  enabled: true
  auto_expand_search: true
  reverse_sync: true
```

## 回调通知

PKOS 会通过 OpenClaw 的 `/openclaw/notify` 端点发送以下通知：

### 1. 已收到消息
```json
{
  "reply_to": "message-id",
  "chat_id": "chat-id",
  "notify_type": "receipt",
  "content": [
    {
      "type": "text",
      "data": "✅ 已收到消息，正在处理..."
    }
  ]
}
```

### 2. 已保存到知识库
```json
{
  "reply_to": "message-id",
  "chat_id": "chat-id",
  "notify_type": "receipt",
  "content": [
    {
      "type": "text",
      "data": "✅ **已保存到知识库**\n\n• 类型: idea\n• ID: `20260408-123456`\n\n🤖 正在分析内容..."
    }
  ]
}
```

### 3. 文章输出中
```json
{
  "reply_to": "message-id",
  "chat_id": "chat-id",
  "notify_type": "progress",
  "content": [
    {
      "type": "text",
      "data": "📄 **文章输出中**\n\n正在为主题生成文章..."
    }
  ]
}
```

### 4. 文章输出成功
```json
{
  "reply_to": "message-id",
  "chat_id": "chat-id",
  "notify_type": "result",
  "content": [
    {
      "type": "text",
      "data": "✅ **文章输出成功！**\n\n📋 **文章标题**\n\n📊 任务信息\n• 体裁: long_article\n• 渠道: wechat\n• 字数: 1500\n• 任务ID: `task-id`"
    }
  ]
}
```

## 错误处理

如果任何步骤失败，系统会：
1. 记录错误日志
2. 继续处理后续步骤
3. 通知用户失败原因
4. 提供 inbox_id 供重试

## 部署

### 启动服务

```bash
cd workspace/pkos
./scripts/start.sh
```

### 停止服务

```bash
cd workspace/pkos
./scripts/stop.sh
```

### 查看日志

```bash
tail -f workspace/pkos/logs/pkos.log
```

## 开发

### 目录结构

```
workspace/pkos/
├── config/
│   └── config.yaml          # 配置文件
├── data/
│   ├── inbox/               # 原始消息
│   ├── wiki/                # 结构化知识库
│   ├── output/              # 输出文章
│   └── metrics/             # LLM 调用日志
├── src/
│   ├── api/                 # API 接口
│   ├── core/                # 核心消息处理
│   ├── llm/                 # LLM 抽象层
│   ├── storage/             # 存储管理
│   ├── output/              # 输出引擎
│   ├── compile/             # 编译引擎
│   └── spark/               # Spark 引擎
├── scripts/
│   ├── start.sh             # 启动脚本
│   └── stop.sh              # 停止脚本
└── tests/                   # 测试文件
```

### 添加新功能

1. 在 `src/` 下创建新模块
2. 在 `src/api/main.py` 中添加新的 API 端点
3. 更新配置文件 `config/config.yaml`
4. 添加测试用例

## 注意事项

- 所有 LLM 调用都通过 LLM 抽象层
- 输出文章会自动保存到 `data/output/YYYY-MM/` 目录
- 支持多次回调，用户不会感觉"卡住"
- 失败的任务可以通过 inbox_id 重试
