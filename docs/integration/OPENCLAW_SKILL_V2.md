# OpenClaw PKOS Skill

OpenClaw 与 PKOS（个人知识操作系统）的交互技能。

## Skill 元数据

```yaml
skill_name: pkos
version: 2.0.0
description: OpenClaw 与 PKOS 个人知识操作系统的集成接口
author: PKOS Team

endpoints:
  - name: notify
    path: /openclaw/notify
    method: POST
    description: 接收 PKOS 处理结果回调
    
external_services:
  - name: pkos
    base_url: http://localhost:8001
    endpoints:
      - /agent/receive
      - /api/output
      - /api/retry/{inbox_id}
      - /api/compile
```

---

## 入站接口（OpenClaw 需要实现）

### `POST /openclaw/notify`

PKOS 处理完成后回调此接口，OpenClaw 需要将消息转发给飞书用户。

**Request**:
```typescript
interface NotifyRequest {
  reply_to: string;        // 原消息的 msg_id
  chat_id: string;         // 飞书会话 ID
  notify_type: "receipt" | "result" | "progress";  // 通知类型
  content: ContentItem[];  // 消息内容数组
}
```

**Response**:
```typescript
interface NotifyResponse {
  status: "ok" | "error";
  message?: string;        // 错误信息
}
```

**处理逻辑**:
1. 解析 `chat_id` 找到对应的飞书会话
2. 根据 `notify_type` 决定消息类型:
   - `receipt`: 确认收到消息
   - `progress`: 处理进度更新
   - `result`: 最终处理结果
3. 将 `content` 转发给用户

---

## 出站接口（OpenClaw 需要调用）

### `POST http://localhost:8001/agent/receive`

将飞书消息转发给 PKOS 进行处理。

**Request**:
```typescript
interface AgentReceiveRequest {
  msg_id: string;          // UUID，用于回调关联
  user_id: string;         // 飞书用户 ID
  chat_id: string;         // 飞书会话 ID
  timestamp: number;       // Unix 时间戳
  content: ContentItem[];  // 消息内容数组
}

interface ContentItem {
  type: "text" | "image" | "video" | "link" | "file";
  data: string;            // 内容或 OSS URL
  meta?: {                 // file 类型必需
    filename: string;
  };
}
```

**Response**:
```typescript
interface AgentReceiveResponse {
  status: "received";
  inbox_id: string;        // inbox 条目 ID
  msg_type: "idea" | "link" | "log" | "note" | "media";
}
```

**调用时机**:
- 收到飞书消息时立即调用
- 同步返回（<500ms），不等待处理结果

---

### `POST http://localhost:8001/api/output`

创建输出任务，生成文章。

**Request**:
```typescript
interface OutputRequest {
  query: string;           // 输出主题
  genre?: string;          // 体裁（long_article, graphic_post, etc.）
  channel?: string;        // 渠道（wechat, xiaohongshu, etc.）
  source_topics?: string[]; // 相关主题
  extra_instructions?: string; // 额外指令
}
```

**Response**:
```typescript
interface OutputResponse {
  success: boolean;
  task_id?: string;
  title?: string;
  genre?: string;
  channel?: string;
  word_count?: number;
  file_path?: string;
  error?: string;
}
```

---

### `POST http://localhost:8001/api/retry/{inbox_id}`

重新处理失败的任务。

**Response**:
```typescript
interface RetryResponse {
  status: "retry_started";
  inbox_id: string;
  message: string;
}
```

---

## 消息流转流程

```
┌─────────┐     ┌──────────┐     ┌─────────┐     ┌──────────┐
│ 飞书用户 │────>│ OpenClaw │────>│  PKOS   │────>│   LLM    │
└─────────┘     └──────────┘     └─────────┘     └──────────┘
     ^                ^                              │
     │                │                              │
     └────────────────┴──────────────────────────────┘
              (多次回调: POST /openclaw/notify)
```

### 多次回调机制

PKOS 会在处理流程的每个关键步骤回调通知：

1. **阶段0**: 已收到消息（立即）
   ```json
   {
     "notify_type": "receipt",
     "content": [{"type": "text", "data": "✅ 已收到消息，正在处理..."}]
   }
   ```

2. **阶段1**: 已保存到知识库（1-2秒后）
   ```json
   {
     "notify_type": "receipt",
     "content": [{"type": "text", "data": "✅ 已保存到知识库\n\n• 类型: idea\n• ID: `20260408-123456`\n\n🤖 正在分析内容..."}]
   }
   ```

3. **阶段2**: 文章输出中（如果有输出意图）
   ```json
   {
     "notify_type": "progress",
     "content": [{"type": "text", "data": "📄 **文章输出中**\n\n正在为主题生成文章..."}]
   }
   ```

4. **阶段3**: 文章输出成功/失败
   ```json
   {
     "notify_type": "result",
     "content": [{"type": "text", "data": "✅ **文章输出成功！**\n\n📋 **文章标题**\n\n📊 任务信息\n• 体裁: long_article\n• 渠道: wechat\n• 字数: 1500"}]
   }
   ```

---

## 触发关键词

- 保存
- 记录
- 知识库
- 存档
- 记下来

---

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

---

## 错误处理

如果任何步骤失败，系统会：
1. 记录错误日志
2. 继续处理后续步骤
3. 通知用户失败原因
4. 提供 inbox_id 供重试

---

## 配置

在 OpenClaw 的配置中，将 `base_url` 指向新的 PKOS 服务：

```yaml
external_services:
  - name: pkos
    base_url: http://localhost:8001  # 新的 PKOS 服务
    endpoints:
      - /agent/receive
```

---

## 注意事项

- 所有 LLM 调用都通过 PKOS 的 LLM 抽象层
- 输出文章会自动保存到 `data/output/YYYY-MM/` 目录
- 支持多次回调，用户不会感觉"卡住"
- 失败的任务可以通过 inbox_id 重试
