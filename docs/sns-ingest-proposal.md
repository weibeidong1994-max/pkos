# SNS 内容采集方案文档

> 本文档描述 PKOS 支持从社交平台（SNS）采集内容的整体设计方案。
> 供 Hermes Agent 和 PKOS 开发参考。

---

## 一、背景与目标

### 1.1 现状

PKOS 目前支持两种输入方式：
- **手动输入**：用户通过 Hermes 对话，输入文字内容，Hermes 转发给 PKOS
- **API 直调**：通过 `/agent/receive` 或 `/api/output` 直接发送

### 1.2 目标

支持从社交平台分享链接中自动提取内容，保存到 PKOS 知识库，并可选生成文章。

**Phase 1 范围**：
- 平台：小红书
- 内容类型：笔记正文 + 图片（含 OCR）
- 视频：Phase 2

**未来扩展**：
- 微博、知乎、即刻、Twitter 等平台
- 视频内容（ASR 语音转文字）

---

## 二、架构设计

### 2.1 核心原则

```
Hermes = 用户代理（持有登录态、执行浏览器操作）
PKOS   = 知识引擎（内容解析、OCR、存储、输出）
```

### 2.2 分工边界

| 职责 | 归属 | 理由 |
|------|------|------|
| 意图识别（用户想保存链接） | Hermes | 和现有意图路由一致 |
| 浏览器启动、维护登录态 | Hermes | 登录态是用户上下文，Hermes 天然持有 |
| 页面抓取、原始内容提取 | Hermes | 需要浏览器环境和 cookies |
| 内容解析（标题/正文/图片URL） | PKOS | 知识处理，需要按平台适配 |
| 图片 OCR | PKOS | 已有 MiniMax understand_image 能力 |
| 内容存储到 inbox | PKOS | 和现有存储链路一致 |
| 文章生成（可选） | PKOS | 和现有 OutputEngine 一致 |
| 完成通知 | PKOS → Hermes 回调 | 和现有回调机制一致 |

### 2.3 数据流

```
用户: "保存这个小红书 https://www.xiaohongshu.com/explore/xxx"
                    ↓
            [Hermes 意图识别]
              检测到 URL + "保存" 关键词
                    ↓
            [Hermes 浏览器抓取]
              打开链接（带 cookies）
              等待页面渲染
              提取: 标题、正文、图片URLs、标签
              下载图片到本地临时目录
                    ↓
            [Hermes 调用 PKOS API]
              POST /api/ingest
              {
                "source": "xiaohongshu",
                "url": "https://...",
                "title": "...",
                "text": "笔记正文...",
                "images": ["/tmp/img1.jpg", ...],
                "tags": ["标签1", "标签2"]
              }
                    ↓
            [PKOS 接收]
              图片 OCR（MiniMax understand_image）
              合并：正文 + OCR 文字
              保存到 data/inbox/
                    ↓
            [PKOS 异步处理]
              LLM 分类 + 标签提取
              可选：触发文章生成
                    ↓
            [PKOS 回调 Hermes]
              通知处理完成
```

---

## 三、Hermes 侧设计

### 3.1 新增意图识别

在 Hermes 现有意图识别逻辑中，增加 URL 检测：

```
用户输入包含 URL + 保存类关键词 → 触发 SNS 采集流程
用户输入仅包含 URL（无其他文字）→ 同样触发 SNS 采集流程
```

### 3.2 新增 URL 采集器

Hermes 需要一个通用的 URL 内容采集模块：

```
url_ingest/
├── base.py              # 采集器基类
├── xiaohongshu.py       # 小红书采集器
├── weibo.py             # 微博采集器（Phase 2）
└── ...
```

每个采集器负责：
1. 启动浏览器（复用 Hermes 已有的浏览器能力）
2. 导航到目标 URL
3. 等待页面渲染
4. 提取结构化内容
5. 下载媒体文件
6. 返回标准化的 `IngestPayload`

### 3.3 调用 PKOS

采集完成后，调用 `POST /api/ingest`，传递结构化内容。

---

## 四、PKOS 侧设计

### 4.1 新增 API 端点

```
POST /api/ingest     # 接收 Hermes 采集的 SNS 内容
```

### 4.2 新增 ingest 引擎

```
src/ingest/
└── ingest_engine.py   # 内容接收 + OCR + 合并 + 存储
```

### 4.3 处理流程

1. 接收 `IngestPayload`
2. 下载图片（如果传的是 URL）或使用本地路径
3. 对每张图片调用 MiniMax `understand_image` 做 OCR
4. 合并正文 + OCR 文字，生成结构化 Markdown
5. 保存到 `data/inbox/`
6. （可选）根据意图前缀决定是否触发文章生成
7. 回调通知 Hermes

---

## 五、存储格式

### 5.1 Inbox 文件

```markdown
---
id: 20260426-153000
source: xiaohongshu
source_url: https://www.xiaohongshu.com/explore/xxx
type: sns_post
status: processed
tags: [产品设计, 用户体验]
created: '2026-04-26T15:30:00'
chat_id: hermes-session
media_count: 3
---

# 标题

笔记正文内容...

## 图片 OCR

### 图片 1
> OCR 提取的文字内容...

### 图片 2
> OCR 提取的文字内容...

## 元信息
- 来源: 小红书
- 原始链接: https://...
- 图片数量: 3
- 标签: #产品设计 #用户体验
```

### 5.2 Frontmatter 扩展

| 字段 | 类型 | 说明 |
|------|------|------|
| `source` | string | 来源平台（xiaohongshu / weibo / zhihu / ...） |
| `source_url` | string | 原始链接 |
| `media_count` | int | 媒体文件数量 |
| `type` | string | `sns_post`（区别于普通 `note` / `idea`） |

---

## 六、分期规划

### Phase 1（当前）

- [ ] Hermes: 小红书页面抓取器（浏览器方案）
- [ ] Hermes: URL 检测 + 意图路由
- [ ] PKOS: `/api/ingest` 端点
- [ ] PKOS: `IngestEngine`（接收 + 图片OCR + 存储）
- [ ] 联调测试

### Phase 2

- [ ] 视频内容处理（关键帧 OCR 或 ASR）
- [ ] 微博采集器
- [ ] 知乎采集器

### Phase 3

- [ ] 即刻、Twitter 等更多平台
- [ ] 批量采集（一次保存多个链接）
- [ ] 去重检测（同一链接不重复保存）

---

## 七、风险与约束

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| 小红书反爬策略更新 | 抓取失败 | 浏览器方案最稳健；保持采集器可快速迭代 |
| 图片 OCR 准确率 | 内容质量下降 | MiniMax understand_image 已有较好效果；可加 LLM 后处理 |
| 视频 ASR 成本 | Phase 2 成本高 | 先用关键帧 OCR 替代；按需引入 ASR |
| 浏览器资源消耗 | Hermes 内存占用 | 复用浏览器实例；用完即关 |
| 内容版权 | 法律风险 | 仅用于个人知识沉淀，不公开发布 |

---

*文档版本: 1.0*
*日期: 2026-04-26*
