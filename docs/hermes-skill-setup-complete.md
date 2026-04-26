# Hermes PKOS Skill - 建设完成报告

**创建时间**: 2026-04-26
**创建者**: 魏北冬
**目标用户**: Hermes Agent
**PKOS 版本**: 2.1.0
**Skill 版本**: 1.0.0

---

## ✅ 已完成的工作

### 1. Skill 目录结构

```
~/.hermes/skills/pkos/
├── SKILL.md                    (19,754 bytes) - 核心技能文档
├── QUICK_REFERENCE.md          (9,847 bytes)  - 快速参考指南
└── hermes_pkos_client.py       (16,899 bytes) - Python 工具模块
```

### 2. 文件说明

#### 📄 SKILL.md (主技能文档)
- **YAML Frontmatter**: 包含 skill 元数据（name, description, version, author, tags）
- **完整规则说明**: CRITICAL RULES、触发条件、工作流程
- **意图前缀规则表**: 6 种意图前缀映射
- **API 集成文档**: 端点说明、请求/响应格式
- **Python 客户端示例**: 展示如何在 Hermes 中调用
- **实现步骤**: 7 步执行流程
- **禁令清单**: 10+ 条 Hermes 禁止行为
- **错误处理**: 4 种场景的应对策略
- **服务管理**: 启动/停止/检查命令
- **完整对话示例**: 5 个真实场景演示
- **快速参考**: 意图映射表、API 速查、配置信息
- **调试技巧**: 日志查看、API 测试、数据检查

#### 📄 QUICK_REFERENCE.md (快速参考)
- **一页式速查**: 所有关键信息的浓缩版
- **触发词列表**: 按意图分类的关键词
- **前缀映射表**: 意图 → 前缀对应关系
- **API 调用模板**: curl 命令示例
- **对话示例**: 3 个典型场景的完整流程
- **错误处理速查**: 4 种错误场景的回复模板
- **快速决策流程图**: 文字版决策树
- **调试命令**: 日志、数据、API 测试

#### 📄 hermes_pkos_client.py (Python 工具模块)
- **核心类**: `PKOSClient`
- **主要方法**:
  - `process(user_input)` → 完整流程（识别+前缀+调用）
  - `save(content)` → 仅保存
  - `generate_article(content, channel)` → 生成文章
  - `retry(inbox_id)` → 重试任务
  - `health_check()` → 健康检查
  - `detect_intent(text)` → 意图识别
  - `add_prefix(text, intent)` → 添加前缀
  - `format_response(response)` → 格式化回复
- **便捷函数**:
  - `handle_user_message(user_input)` → 一键处理
  - `quick_save(content)` → 快速保存
  - `quick_article(content, channel)` → 快速生成文章
- **特性**:
  - 使用 subprocess 调用 curl（依赖系统 curl）
  - 自动 JSON 序列化/解析
  - 超时处理（30秒）
  - 错误捕获和格式化
  - 支持自定义 pkos_url/user_id/chat_id

---

## 📋 Hermes 使用指南

### 方式 1: 直接导入使用（推荐）

在 Hermes 对话中，当用户触发 PKOS 相关操作时：

```python
# 导入工具模块
from hermes_pkos_client import PKOSClient, handle_user_message

# 方法 A: 使用便捷函数（最简单）
reply = handle_user_message("保存：今天的学习笔记")
# 直接得到给用户的回复字符串

# 方法 B: 使用客户端
client = PKOSClient(
    pkos_url="http://localhost:8001",
    user_id="hermes-agent",
    chat_id="current-chat-id"
)

# 保存笔记
response = client.save("产品经理需要结构化思维")
reply = client.format_response(response, intent="save_only")

# 生成文章
response = client.generate_article("AI时代的产品策略", channel="wechat")
reply = client.format_response(response, intent="save_and_output")
```

### 方式 2: 使用终端工具（备用）

如果无法导入 Python 模块，可以使用 terminal 工具直接调用 curl：

```bash
curl -X POST http://localhost:8001/agent/receive \
  -H "Content-Type: application/json" \
  -d '{
    "msg_id": "uuid-here",
    "user_id": "hermes-agent",
    "chat_id": "session-123",
    "timestamp": 1714043452,
    "content": [{"type": "text", "data": "保存：内容"}]
  }'
```

---

## 🎯 意图识别规则

| 用户输入 | Hermes 操作 | 前缀 | 结果 |
|---------|------------|------|------|
| "保存XXX" / "记录XXX" | 识别为 save_only | `保存：` | 仅保存 |
| "整理成文章：XXX" | 识别为 save_and_output | 已含前缀 | 保存+生成 |
| "生成文章：XXX" | 识别为 save_and_output | 已含前缀 | 保存+生成 |
| "发公众号：XXX" | 识别为 save_and_output | 已含前缀 | 保存+生成公众号文 |
| "发小红书：XXX" | 识别为 save_and_output | 已含前缀 | 保存+生成小红书文 |
| "发知乎：XXX" | 识别为 save_and_output | 已含前缀 | 保存+生成知乎文 |
| 其他 | 默认为 save_only | `保存：` | 仅保存 |

**注意**: Hermes **必须**确保发送给 PKOS 的消息包含正确前缀。如果用户已包含前缀（如"整理成文章："），直接转发即可；如果用户只说"帮我保存"，需要添加"保存："前缀。

---

## 🔄 完整工作流程

```
用户输入
   ↓
Hermes 读取 Skill (SKILL.md)
   ↓
意图识别 (detect_intent)
   ↓
添加前缀 (add_prefix)
   ↓
构造 API 请求 (msg_id, user_id, chat_id, timestamp, content)
   ↓
调用 PKOS (curl POST /agent/receive)
   ↓
接收响应 (status, inbox_id, msg_type)
   ↓
格式化回复 (format_response)
   ↓
输出给用户
   ↓
[后台] PKOS 异步处理 → LLM 分类 → 可能触发 OutputEngine → 回调通知
```

---

## 🚨 关键禁令 (Hermes MUST NOT)

- ❌ 绝不自己调用 LLM 生成文章
- ❌ 绝不使用 write_file 创建 .md 文件
- ❌ 绝不保存到本地任何目录
- ❌ 绝不修改 PKOS 生成的内容
- ❌ 绝不在 workspace 创建 data/output/ 目录
- ❌ 当 PKOS 故障时，绝不自己写作为后备方案

**核心理念**: Hermes 只是**API 调用者**和**消息转发者**，所有智能处理交给 PKOS。

---

## 🧪 测试验证

### 测试 1: 导入检查
```python
from hermes_pkos_client import PKOSClient
client = PKOSClient()
print("✅ 模块导入成功")
```

### 测试 2: 意图识别
```python
client = PKOSClient()
assert client.detect_intent("保存：笔记") == "save_only"
assert client.detect_intent("整理成文章：AI策略") == "save_and_output"
assert client.detect_intent("发公众号：...") == "save_and_output"
print("✅ 意图识别正确")
```

### 测试 3: 前缀添加
```python
client = PKOSClient()
assert client.add_prefix("笔记", "save_only") == "保存：笔记"
assert client.add_prefix("AI策略", "save_and_output").startswith("整理成文章：")
print("✅ 前缀添加正确")
```

### 测试 4: 健康检查
```bash
curl http://localhost:8001/health
```
应返回: `{"status":"ok","version":"2.0.0",...}`

### 测试 5: 完整调用
```python
from hermes_pkos_client import quick_save
reply = quick_save("测试消息")
print(reply)
# 应看到: ✅ 已保存到知识库\n\n• Inbox ID: `...`
```

---

## 📚 相关文档

| 文档 | 路径 |
|------|------|
| PKOS 主文档 | `/Users/weibeidong/Documents/pkos/README.md` |
| PKOS 上下文 | `/Users/weibeidong/Documents/pkos/CONTEXT.md` |
| Hermes 集成指南 | `/Users/weibeidong/Documents/pkos/docs/hermes-integration-guide.md` |
| OpenClaw PKOS Skill | `/Users/weibeidong/.openclaw/workspace/skills/pkos/SKILL.md` |
| PKOS 配置 | `/Users/weibeidong/Documents/pkos/config/config.yaml` |
| PKOS 启动脚本 | `/Users/weibeidong/Documents/pkos/scripts/start.sh` |

---

## 🔄 与 OpenClaw PKOS Skill 的对比

| 维度 | OpenClaw | Hermes |
|------|----------|--------|
| 角色定位 | 输入渠道（转发消息） | API 调用者（构造请求） |
| 调用方式 | 内置技能，自动触发 | 导入模块，程序化调用 |
| 执行环境 | OpenClaw workspace | Hermes Python 环境 |
| 工具依赖 | OpenClaw 内部机制 | terminal (curl) 或 httpx |
| 响应处理 | 通过回调接收 | 同步返回 JSON |
| 数据存储 | PKOS data/ 目录 | PKOS data/ 目录（相同） |

**共同点**:
- 都严格遵循"仅转发，不处理"原则
- 都使用相同的前缀规则
- 都调用相同的 API 端点
- 数据都存储在 PKOS 的 data/ 目录

---

## 🎓 快速上手

### 第一步: 确保 PKOS 服务运行
```bash
cd /Users/weibeidong/Documents/pkos
bash scripts/start.sh

# 验证
curl http://localhost:8001/health
```

### 第二步: 在 Hermes 中测试
```python
from hermes_pkos_client import quick_save, quick_article

# 测试保存
print(quick_save("Hello PKOS!"))

# 测试生成文章
print(quick_article("AI时代的产品策略", channel="wechat"))
```

### 第三步: 查看生成的数据
```bash
# 查看 inbox
ls -lt /Users/weibeidong/Documents/pkos/data/inbox/

# 查看 output
ls -lt /Users/weibeidong/Documents/pkos/data/output/
```

---

## 🐛 故障排查

### 问题 1: 导入失败
```
ModuleNotFoundError: No module named 'hermes_pkos_client'
```
**解决**: 确保文件在 `~/.hermes/skills/pkos/hermes_pkos_client.py`，并且 Python path 包含 `~/.hermes/skills`

### 问题 2: 连接被拒绝
```
curl: (7) Failed to connect to localhost port 8001
```
**解决**: PKOS 服务未启动，运行 `bash scripts/start.sh`

### 问题 3: 响应不是 JSON
```
JSONDecodeError: Expecting value: line 1 column 1 (char 0)
```
**解决**: 检查 PKOS 日志 `tail -f logs/pkos.log`，确认服务是否正常运行

### 问题 4: 文章未生成
用户收到 inbox_id，但 output/ 目录没有文件
**解决**:
1. 检查 LLM API 配置（config.yaml 中的 api_key）
2. 查看 PKOS 日志中的错误信息
3. 使用 `POST /api/retry/{inbox_id}` 重试

---

## 📈 未来改进方向

- [ ] 添加更详细的日志记录
- [ ] 支持异步回调监听（而非依赖 OpenClaw）
- [ ] 添加重试机制（指数退避）
- [ ] 支持批量保存（多条消息一次发送）
- [ ] 添加消息去重（避免重复保存）
- [ ] 实现本地缓存（减少 API 调用）
- [ ] 添加 metrics 统计（保存次数、生成文章数等）

---

## 🎉 总结

✅ **Skill 已就绪**: Hermes Agent 现在可以通过此 skill 调用 PKOS 服务
✅ **文档齐全**: SKILL.md + QUICK_REFERENCE.md 双文档保障
✅ **代码可用**: hermes_pkos_client.py 提供完整的 Python 接口
✅ **遵循规范**: 与 OpenClaw Skill 保持一致的前缀规则和 API 调用方式
✅ **安全可靠**: 严格遵守"只转发，不处理"原则

**下一步**: 在 Hermes 对话中测试这个 skill，验证实际调用是否正常。

---

*Skill 创建完成时间: 2026-04-26*
*PKOS 项目路径: /Users/weibeidong/Documents/pkos*
*Hermes Skill 路径: /Users/weibeidong/.hermes/skills/pkos/*
