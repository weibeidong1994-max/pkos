# SNS 内容采集技术规格书

> 本文档是 Hermes Agent 实现 SNS 内容采集功能的技术参考。
> 包含 API 协议、数据结构、实现要求和代码示例。

---

## 一、API 协议

### 1.1 POST /api/ingest

Hermes 采集完页面内容后，调用此端点将结构化内容发送给 PKOS。

**Request**:

```json
{
  "source": "xiaohongshu",
  "url": "https://www.xiaohongshu.com/explore/6810e77f000000001c017xxx",
  "title": "产品经理必须掌握的5个思维模型",
  "text": "今天分享5个产品经理必须掌握的思维模型...\n\n1. 第一性原理\n2. 用户故事地图\n...",
  "images": [
    "/tmp/hermes_ingest/img_001.jpg",
    "/tmp/hermes_ingest/img_002.jpg",
    "/tmp/hermes_ingest/img_003.jpg"
  ],
  "tags": ["产品经理", "思维模型", "产品设计"],
  "chat_id": "hermes-session",
  "intent_prefix": "保存："
}
```

**字段说明**:

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `source` | string | ✅ | 来源平台标识：`xiaohongshu` / `weibo` / `zhihu` / `jike` / `twitter` |
| `url` | string | ✅ | 原始分享链接 |
| `title` | string | ✅ | 笔记/文章标题 |
| `text` | string | ✅ | 正文内容（纯文本，保留换行） |
| `images` | string[] | ❌ | 图片本地路径列表（Hermes 下载后的本地路径） |
| `image_urls` | string[] | ❌ | 图片远程 URL 列表（和 images 二选一，PKOS 会自行下载） |
| `tags` | string[] | ❌ | 标签列表 |
| `video_url` | string | ❌ | 视频 URL（Phase 2） |
| `chat_id` | string | ❌ | 对话 ID，用于回调通知，默认 `hermes-session` |
| `intent_prefix` | string | ❌ | 意图前缀，决定是否触发文章生成，默认 `保存：` |

**Response（成功）**:

```json
{
  "status": "received",
  "ingest_id": "20260426-153000",
  "source": "xiaohongshu",
  "media_count": 3,
  "message": "内容已接收，正在处理 OCR..."
}
```

**Response（失败）**:

```json
{
  "status": "error",
  "error": "invalid_source",
  "message": "不支持的来源平台: douyin"
}
```

### 1.2 与现有端点的关系

| 端点 | 用途 | 是否保存到 inbox | 是否触发输出 |
|------|------|-----------------|-------------|
| `/agent/receive` | 文本消息（现有） | ✅ | 根据前缀 |
| `/api/output` | 直接生成文章（现有） | ❌ | ✅ |
| `/api/ingest` | SNS 内容采集（**新增**） | ✅ | 根据 intent_prefix |

### 1.3 intent_prefix 规则

`intent_prefix` 字段复用现有的意图前缀体系：

| intent_prefix | 效果 |
|--------------|------|
| `保存：` / `记录：` / `知识库：` / `存档：` / `记下来：` | 仅保存到 inbox，不生成文章 |
| `整理成文章：` / `生成文章：` | 保存 + 生成 blog 长文 |
| `发到公众号：` | 保存 + 生成公众号文章 |
| `发小红书：` | 保存 + 生成小红书风格文章 |
| `发知乎：` | 保存 + 生成知乎风格文章 |
| 不传（默认） | 仅保存 |

---

## 二、Hermes 侧实现要求

### 2.1 意图识别扩展

在 Hermes 现有的意图识别逻辑中，增加 URL 检测：

```python
import re

# URL 检测正则
URL_PATTERN = re.compile(
    r'https?://(?:www\.)?'
    r'(?:xiaohongshu\.com|xhslink\.com|'
    r'weibo\.com|m\.weibo\.com|'
    r'zhihu\.com|'
    r'okjike\.com|'
    r'twitter\.com|x\.com)'
    r'[^\s]*'
)

# 支持的 SNS 域名 → source 映射
SNS_DOMAIN_MAP = {
    "xiaohongshu.com": "xiaohongshu",
    "xhslink.com": "xiaohongshu",
    "weibo.com": "weibo",
    "m.weibo.com": "weibo",
    "zhihu.com": "zhihu",
    "okjike.com": "jike",
    "twitter.com": "twitter",
    "x.com": "twitter",
}


def detect_sns_url(text: str) -> tuple[str, str] | None:
    """
    检测文本中的 SNS 链接

    Returns:
        (source, url) 或 None
    """
    match = URL_PATTERN.search(text)
    if not match:
        return None

    url = match.group(0)
    for domain, source in SNS_DOMAIN_MAP.items():
        if domain in url:
            return source, url

    return None
```

### 2.2 意图路由更新

```python
def route_intent(user_input: str) -> dict:
    """
    扩展后的意图路由

    Returns:
        {
            "type": "text" | "sns_ingest",
            "intent": "save_only" | "save_and_output",
            "source": str | None,
            "url": str | None,
            "prefix": str,
            "query": str
        }
    """
    # 1. 检测是否包含 SNS 链接
    sns_match = detect_sns_url(user_input)

    if sns_match:
        source, url = sns_match
        # 从输入中提取意图前缀
        prefix = extract_intent_prefix(user_input)
        return {
            "type": "sns_ingest",
            "source": source,
            "url": url,
            "prefix": prefix or "保存：",
            "query": user_input
        }

    # 2. 普通文本消息（现有逻辑）
    # ... 保持不变 ...
```

### 2.3 小红书采集器

```python
# Hermes 侧实现示例
# 路径: ~/.hermes/skills/pkos/xiaohongshu_ingest.py

class XiaohongshuIngestor:
    """小红书内容采集器"""

    async def ingest(self, url: str) -> dict:
        """
        采集小红书笔记内容

        Returns:
            {
                "title": str,
                "text": str,
                "images": list[str],  # 本地图片路径
                "tags": list[str]
            }
        """
        # 1. 启动浏览器（带 cookies）
        page = await self.browser.new_page()

        try:
            # 2. 导航到目标页面
            await page.goto(url, wait_until="networkidle")

            # 3. 等待内容加载
            await page.wait_for_selector(".note-content", timeout=10000)

            # 4. 提取标题
            title = await page.text_content(".title") or ""

            # 5. 提取正文
            text = await page.text_content(".note-content") or ""

            # 6. 提取图片 URLs
            image_urls = await page.eval_on_selector_all(
                ".note-image img",
                "els => els.map(e => e.src)"
            )

            # 7. 提取标签
            tags = await page.eval_on_selector_all(
                ".tag",
                "els => els.map(e => e.textContent.replace('#', '').trim())"
            )

            # 8. 下载图片到本地
            local_images = await self._download_images(image_urls)

            return {
                "title": title.strip(),
                "text": text.strip(),
                "images": local_images,
                "tags": [t for t in tags if t],
            }

        finally:
            await page.close()

    async def _download_images(self, urls: list[str]) -> list[str]:
        """下载图片到临时目录，返回本地路径列表"""
        import tempfile, httpx

        tmp_dir = tempfile.mkdtemp(prefix="hermes_ingest_")
        local_paths = []

        async with httpx.AsyncClient() as client:
            for i, url in enumerate(urls):
                resp = await client.get(url)
                ext = self._guess_ext(resp.headers.get("content-type", ""))
                path = f"{tmp_dir}/img_{i:03d}{ext}"
                with open(path, "wb") as f:
                    f.write(resp.content)
                local_paths.append(path)

        return local_paths
```

### 2.4 调用 PKOS API

```python
async def call_pkos_ingest(
    source: str,
    url: str,
    title: str,
    text: str,
    images: list[str] = None,
    tags: list[str] = None,
    intent_prefix: str = "保存：",
    chat_id: str = "hermes-session",
) -> dict:
    """调用 PKOS /api/ingest"""
    import httpx

    payload = {
        "source": source,
        "url": url,
        "title": title,
        "text": text,
        "images": images or [],
        "tags": tags or [],
        "chat_id": chat_id,
        "intent_prefix": intent_prefix,
    }

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "http://localhost:8001/api/ingest",
            json=payload,
            timeout=60.0,
        )
        return resp.json()
```

### 2.5 完整流程（Hermes 侧）

```python
async def handle_sns_save(user_input: str) -> str:
    """处理用户发来的 SNS 链接保存请求"""

    # 1. 检测 URL 和意图
    sns_match = detect_sns_url(user_input)
    if not sns_match:
        return "未检测到支持的社交平台链接"

    source, url = sns_match
    prefix = extract_intent_prefix(user_input) or "保存："

    # 2. 采集内容
    if source == "xiaohongshu":
        ingestor = XiaohongshuIngestor()
        content = await ingestor.ingest(url)
    else:
        return f"暂不支持 {source} 平台"

    # 3. 调用 PKOS
    result = await call_pkos_ingest(
        source=source,
        url=url,
        title=content["title"],
        text=content["text"],
        images=content["images"],
        tags=content["tags"],
        intent_prefix=prefix,
    )

    # 4. 格式化返回
    if result.get("status") == "received":
        return (
            f"✅ 小红书笔记已保存\n\n"
            f"• 标题: {content['title']}\n"
            f"• 图片: {len(content['images'])} 张\n"
            f"• 标签: {', '.join(content['tags']) or '无'}\n"
            f"• Inbox ID: `{result['ingest_id']}`\n\n"
            f"🤖 PKOS 正在处理 OCR 和内容分析..."
        )
    else:
        return f"❌ 保存失败: {result.get('message', '未知错误')}"
```

---

## 三、PKOS 侧实现要求

### 3.1 新增文件

```
src/
├── api/main.py              # 修改：注册 /api/ingest 端点
├── ingest/
│   └── ingest_engine.py     # 新增：内容接收 + OCR + 存储
└── storage/
    └── markdown_storage.py  # 修改：支持 sns_post 类型
```

### 3.2 IngestEngine 核心逻辑

```python
# src/ingest/ingest_engine.py

class IngestEngine:
    """SNS 内容采集引擎"""

    def __init__(self, llm_client, mcp_client, storage):
        self.llm = llm_client
        self.mcp = mcp_client  # MiniMaxMCPClient，用于图片 OCR
        self.storage = storage

    async def process(self, payload: dict) -> dict:
        """
        处理 Hermes 传入的采集内容

        Steps:
            1. 验证 payload
            2. 处理图片 OCR
            3. 合并内容
            4. 保存到 inbox
            5. 触发后续处理（LLM 分类、可选输出）
        """
        source = payload["source"]
        url = payload["url"]
        title = payload["title"]
        text = payload["text"]
        images = payload.get("images", [])
        image_urls = payload.get("image_urls", [])
        tags = payload.get("tags", [])
        chat_id = payload.get("chat_id", "hermes-session")
        intent_prefix = payload.get("intent_prefix", "保存：")

        # 1. 处理图片 OCR
        ocr_results = []
        all_images = images + await self._download_images(image_urls)

        for img_path in all_images:
            ocr_text = await self._ocr_image(img_path)
            if ocr_text:
                ocr_results.append({
                    "path": img_path,
                    "text": ocr_text
                })

        # 2. 合并生成 Markdown
        markdown = self._build_markdown(
            title=title,
            text=text,
            ocr_results=ocr_results,
            source=source,
            url=url,
            tags=tags,
        )

        # 3. 保存到 inbox
        entry = self.storage.save(
            content=markdown,
            entry_type="sns_post",
            metadata={
                "source": source,
                "source_url": url,
                "media_count": len(all_images),
                "tags": tags,
                "chat_id": chat_id,
                "intent_prefix": intent_prefix,
            }
        )

        # 4. 根据 intent_prefix 决定是否触发输出
        # （复用现有的意图检测逻辑）

        return {
            "status": "received",
            "ingest_id": entry.id,
            "source": source,
            "media_count": len(all_images),
        }

    async def _ocr_image(self, image_path: str) -> str:
        """对单张图片做 OCR"""
        result = await self.mcp.understand_image(
            image_url=image_path,
            prompt="请提取这张图片中的所有文字内容，保持原始排版。如果图片是纯文字截图，直接输出文字。"
        )
        if result.get("success"):
            return result.get("result", "")
        return ""

    async def _download_images(self, urls: list[str]) -> list[str]:
        """下载远程图片到本地"""
        # 实现略，和 Hermes 侧类似
        pass

    def _build_markdown(
        self, title, text, ocr_results, source, url, tags
    ) -> str:
        """构建结构化 Markdown"""
        parts = [f"# {title}\n"]
        parts.append(text)
        parts.append("")

        if ocr_results:
            parts.append("## 图片 OCR\n")
            for i, ocr in enumerate(ocr_results, 1):
                parts.append(f"### 图片 {i}")
                parts.append(f"> {ocr['text']}\n")

        parts.append("## 元信息")
        parts.append(f"- 来源: {source}")
        parts.append(f"- 原始链接: {url}")
        parts.append(f"- 图片数量: {len(ocr_results)}")
        if tags:
            parts.append(f"- 标签: {' '.join('#' + t for t in tags)}")

        return "\n".join(parts)
```

### 3.3 API 端点注册

```python
# src/api/main.py 新增

@app.post("/api/ingest")
async def ingest_sns_content(payload: dict, background_tasks: BackgroundTasks):
    """
    接收 Hermes 采集的 SNS 内容

    Request body: 见 sns-ingest-spec.md 第一节
    """
    # 同步阶段：验证 + 快速保存
    result = await ingest_engine.process(payload)

    # 异步阶段：OCR + LLM 分类 + 可选输出
    if payload.get("intent_prefix") not in SAVE_ONLY_PREFIXES:
        background_tasks.add_task(
            ingest_engine.process_output_async,
            result["ingest_id"],
            payload.get("intent_prefix"),
            payload.get("chat_id"),
        )

    return result
```

---

## 四、存储规范

### 4.1 文件命名

```
data/inbox/{ingest_id}-{标题}.md
```

示例: `20260426-153000-产品经理必须掌握的5个思维模型.md`

### 4.2 Frontmatter

```yaml
---
id: 20260426-153000
source: xiaohongshu
source_url: https://www.xiaohongshu.com/explore/xxx
type: sns_post
status: processed
tags: [产品经理, 思维模型]
created: '2026-04-26T15:30:00'
chat_id: hermes-session
media_count: 3
intent_prefix: '保存：'
---
```

### 4.3 与现有 inbox 的兼容

| 字段 | 普通消息 | SNS 采集 |
|------|---------|---------|
| `source` | `openclaw` | `xiaohongshu` / `weibo` / ... |
| `type` | `note` / `idea` | `sns_post` |
| `source_url` | 无 | ✅ 有 |
| `media_count` | 0 | ≥ 0 |
| 其他字段 | 一致 | 一致 |

---

## 五、错误处理

### 5.1 Hermes 侧

| 场景 | 处理 |
|------|------|
| 浏览器启动失败 | 提示用户检查 Playwright 安装 |
| 页面加载超时 | 重试一次，仍失败则提示用户 |
| 内容提取为空 | 提示"该链接内容无法提取，可能需要登录" |
| 图片下载失败 | 跳过该图片，继续处理 |
| PKOS 服务不可用 | 提示启动 PKOS |

### 5.2 PKOS 侧

| 场景 | 处理 |
|------|------|
| source 不支持 | 返回 `{"status": "error", "error": "invalid_source"}` |
| 图片 OCR 失败 | 跳过该图片，在 Markdown 中标注 `[OCR 失败]` |
| 保存失败 | 返回错误信息 |

---

## 六、测试要点

### 6.1 Hermes 测试

- [ ] URL 检测：能正确识别各平台链接
- [ ] 小红书抓取：能提取标题、正文、图片、标签
- [ ] 图片下载：能正确下载并保存到本地
- [ ] API 调用：能正确调用 PKOS `/api/ingest`
- [ ] 错误处理：PKOS 不可用时给出正确提示

### 6.2 PKOS 测试

- [ ] 端点接收：能正确解析 payload
- [ ] 图片 OCR：能调用 MiniMax 并返回文字
- [ ] Markdown 生成：格式正确，frontmatter 完整
- [ ] 意图路由：根据 intent_prefix 正确决定是否输出
- [ ] 回调通知：处理完成后正确回调 Hermes

### 6.3 集成测试

```bash
# 模拟 Hermes 调用
curl -X POST http://localhost:8001/api/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "source": "xiaohongshu",
    "url": "https://www.xiaohongshu.com/explore/test",
    "title": "测试笔记",
    "text": "这是一条测试内容",
    "images": [],
    "tags": ["测试"],
    "intent_prefix": "保存："
  }'
```

---

*文档版本: 1.0*
*日期: 2026-04-26*
