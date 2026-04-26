# LLM 大语言模型配置文档

## 📋 配置概览

当前 PKOS 系统使用 **GLM-4.7** 模型，通过 OpenAI Compatible API 接口调用智谱 AI 服务。

---

## 🔧 详细配置

### 1. 主模型配置（Primary Model）

**用途**：用于编译、输出等重任务

```json
{
  "provider": "openai",
  "model": "GLM-4.7",
  "api_key": "0c33187f75ab459788d7c879580c2060.97BFfmx467oalHSS",
  "base_url": "https://open.bigmodel.cn/api/coding/paas/v4",
  "max_tokens": 4096
}
```

**配置说明**：
- **provider**: `openai` - 使用 OpenAI 兼容接口
- **model**: `GLM-4.7` - 智谱 AI 的 GLM-4.7 模型
- **api_key**: 你的智谱 AI API Key
- **base_url**: `https://open.bigmodel.cn/api/coding/paas/v4` - 智谱 AI 的 API 端点
- **max_tokens**: `4096` - 最大输出 token 数

**使用场景**：
- ✅ 知识编译（Inbox → Wiki）
- ✅ 文章生成（长文章输出）
- ✅ 深度分析和总结
- ✅ 复杂的推理任务

---

### 2. 轻量模型配置（Light Model）

**用途**：用于分类、标签等轻任务

```json
{
  "provider": "openai",
  "model": "GLM-4.7",
  "api_key": "0c33187f75ab459788d7c879580c2060.97BFfmx467oalHSS",
  "base_url": "https://open.bigmodel.cn/api/coding/paas/v4",
  "max_tokens": 2048
}
```

**配置说明**：
- **provider**: `openai` - 使用 OpenAI 兼容接口
- **model**: `GLM-4.7` - 智谱 AI 的 GLM-4.7 模型
- **api_key**: 你的智谱 AI API Key
- **base_url**: `https://open.bigmodel.cn/api/coding/paas/v4` - 智谱 AI 的 API 端点
- **max_tokens**: `2048` - 最大输出 token 数（比主模型少）

**使用场景**：
- ✅ 消息分类（判断消息类型）
- ✅ 标签生成（提取关键词）
- ✅ 简单摘要
- ✅ 快速响应任务

---

## 📊 配置对比

| 配置项 | 主模型 (Primary) | 轻量模型 (Light) |
|--------|------------------|------------------|
| **用途** | 重任务 | 轻任务 |
| **max_tokens** | 4096 | 2048 |
| **模型** | GLM-4.7 | GLM-4.7 |
| **API 端点** | 相同 | 相同 |
| **API Key** | 相同 | 相同 |

---

## 🎯 使用场景映射

### 主模型 (Primary)

```
用户消息 → [分类] → [保存到 Inbox]
                      ↓
                   [编译引擎] → 主模型 → [生成 Wiki]
                      ↓
                   [输出引擎] → 主模型 → [生成文章]
```

### 轻量模型 (Light)

```
用户消息 → [快速分类] → 轻量模型 → [判断类型]
                      ↓
                   [标签提取] → 轻量模型 → [生成标签]
```

---

## 🔍 配置检查清单

### ✅ 基本配置

- [x] **provider**: `openai` - 正确
- [x] **model**: `GLM-4.7` - 正确
- [x] **api_key**: 已配置
- [x] **base_url**: `https://open.bigmodel.cn/api/coding/paas/v4` - 正确
- [x] **max_tokens**: 主模型 4096，轻量模型 2048 - 合理

### ⚠️  需要确认的配置

1. **模型选择**
   - 当前：主模型和轻量模型都使用 `GLM-4.7`
   - 建议：轻量模型可以考虑使用更快的模型（如 GLM-4-Flash）以降低成本

2. **max_tokens 设置**
   - 当前：主模型 4096，轻量模型 2048
   - 建议：根据实际需求调整，避免浪费 token

3. **API Key 安全**
   - 当前：API Key 明文存储在配置文件中
   - 建议：考虑使用环境变量或密钥管理服务

---

## 💡 优化建议

### 1. 模型选择优化

```yaml
llm:
  primary:
    provider: openai
    model: GLM-4.7              # 重任务使用 GLM-4.7
    max_tokens: 4096
    # ... 其他配置
  
  light:
    provider: openai
    model: GLM-4-Flash          # 轻任务使用 GLM-4-Flash（更快更便宜）
    max_tokens: 2048
    # ... 其他配置
```

**优势**：
- ✅ 降低成本（GLM-4-Flash 更便宜）
- ✅ 提高速度（GLM-4-Flash 响应更快）
- ✅ 保留质量（轻任务不需要最强模型）

### 2. 动态 Token 限制

```yaml
llm:
  primary:
    max_tokens: 4096
    temperature: 0.7            # 添加温度参数
    top_p: 0.9                  # 添加 top_p 参数
  
  light:
    max_tokens: 2048
    temperature: 0.3            # 轻任务使用更低温度（更确定）
    top_p: 0.8
```

### 3. 错误处理和重试

```yaml
llm:
  primary:
    # ... 其他配置
    retry:
      max_attempts: 3
      backoff_factor: 2
      timeout: 30
  
  light:
    # ... 其他配置
    retry:
      max_attempts: 2
      backoff_factor: 1.5
      timeout: 15
```

---

## 📝 当前配置总结

### ✅ 正确的配置

1. **API 端点正确**：使用智谱 AI 的官方端点
2. **模型选择合理**：GLM-4.7 是智谱 AI 的最新模型
3. **Token 限制合理**：主模型 4096，轻量模型 2048
4. **Provider 正确**：使用 OpenAI Compatible 接口

### ⚠️  可优化的配置

1. **轻量模型**：可以考虑使用 GLM-4-Flash 降低成本
2. **温度参数**：可以添加 temperature 控制输出随机性
3. **重试机制**：可以添加错误处理和重试逻辑
4. **API Key 安全**：建议使用环境变量

---

## 🚀 下一步建议

### 1. 测试当前配置

```bash
# 测试主模型
curl -X POST http://localhost:8001/test/llm \
  -H "Content-Type: application/json" \
  -d '{"model": "primary", "prompt": "测试主模型"}'

# 测试轻量模型
curl -X POST http://localhost:8001/test/llm \
  -H "Content-Type: application/json" \
  -d '{"model": "light", "prompt": "测试轻量模型"}'
```

### 2. 监控使用情况

```bash
# 查看日志
tail -f /Users/weibeidong/Documents/code_projects/claudecode/pkos/logs/pkos.log | grep LLM
```

### 3. 调整配置

如果需要调整配置，修改文件：
```
/Users/weibeidong/Documents/code_projects/claudecode/pkos/config/config.yaml
```

然后重启服务：
```bash
/Users/weibeidong/Documents/code_projects/claudecode/pkos/scripts/stop.sh
/Users/weibeidong/Documents/code_projects/claudecode/pkos/scripts/start.sh
```

---

## 📚 相关文档

- [智谱 AI API 文档](https://open.bigmodel.cn/dev/api)
- [GLM-4.7 模型介绍](https://open.bigmodel.cn/)
- [PKOS 配置文件](file:///Users/weibeidong/Documents/code_projects/claudecode/pkos/config/config.yaml)

---

**生成时间**: 2026-04-08  
**配置状态**: ✅ 已配置  
**模型状态**: ✅ 正常运行  
**建议状态**: ⚠️  可优化
