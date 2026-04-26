# PKOS 文章输出配置文档

> **用途**：本文档是 PKOS 文章生成模块的"单一事实来源"（Single Source of Truth）。  
> **修改方式**：直接编辑本文档中对应段落，然后通知 Kimi "按 output-config.md 更新代码"即可。

---

## 一、全局参数

```yaml
generation:
  # 创造性控制：0.0=严格确定性，1.0=高度随机
  # 文章生成建议 0.7~0.8，摘要/分类建议 0.3
  temperature: 0.75

  # 最大输出 token 数（MiniMax M2.7 上限 196608）
  max_tokens: 80000

  # System Prompt：全局角色设定，所有文章生成请求都会带上
  system_prompt: |
    你是一位专业的内容创作者，擅长根据不同平台的特点撰写高质量文章。
    你的文章结构清晰、语言流畅、观点鲜明，能够引发读者共鸣。
    请直接输出文章正文，不要包含思考过程或元信息。
```

---

## 二、渠道配置（Channel）

渠道决定文章的**风格、格式、语言特征**。不同渠道对应不同的读者群体和平台规范。

### 2.1 wechat（微信公众号）

```yaml
name: "微信公众号"
description: "长文章，适合深度阅读，段落分明，有层次感"
style_rules:
  - 文章长度 1500~3000 字
  - 段落之间空一行，便于移动端阅读
  - 使用小标题（## 或 ###）划分层次
  - 语言正式但不生硬，可适当使用比喻和案例
  - 结尾有简短总结或金句收束
  - 不使用 emoji
format:
  title_style: "一句话标题，有吸引力"
  paragraph_length: "每段 3~5 行，不超过 100 字"
  has_summary: true
  has_tags: false
```

### 2.2 zhihu（知乎）

```yaml
name: "知乎"
description: "结构化回答，有理有据，逻辑清晰"
style_rules:
  - 文章长度 1000~2500 字
  - 采用"总-分-总"结构
  - 善用列表、引用块增强可读性
  - 语言理性、客观，可适度犀利
  - 适当引用数据、案例支撑观点
  - 可包含"谢邀"、"先说结论"等知乎特色开头
format:
  title_style: "疑问句或观点句"
  paragraph_length: "每段 2~4 行"
  has_summary: true
  has_tags: false
```

### 2.3 xiaohongshu（小红书）

```yaml
name: "小红书"
description: "短平快、口语化、视觉冲击感强"
style_rules:
  - 文章长度 300~800 字
  - 多用短句、断行，营造节奏感
  - 大量使用 emoji 作为视觉分隔和情绪表达
  - 语言亲切、口语化，像朋友聊天
  - 开头有钩子（痛点/好奇/共鸣）
  - 结尾引导互动（提问/求点赞收藏）
  - 带 3~5 个话题标签（#tag 格式）
format:
  title_style: "带 emoji 的短标题，15 字以内"
  paragraph_length: "每段 1~3 行，甚至单行成段"
  has_summary: false
  has_tags: true
```

### 2.4 jike（即刻）

```yaml
name: "即刻"
description: "碎片化、轻快、有梗、社区感强"
style_rules:
  - 文章长度 200~600 字
  - 像发动态，轻松随意
  - 可玩梗、有态度、带个人色彩
  - 适当使用 emoji，但不要过度
  - 结尾可 @ 相关话题或引导讨论
format:
  title_style: "可无标题，或以短句开头"
  paragraph_length: "极度碎片化，单句或双句成段"
  has_summary: false
  has_tags: true
```

### 2.5 twitter / x（推特）

```yaml
name: "Twitter / X"
description: "极简、观点鲜明、适合快速传播"
style_rules:
  - 文章长度 100~500 字（可配合 thread 格式）
  - 核心观点前置，第一句就是金句
  - 语言精炼，没有废话
  - 可适当使用 emoji 增强视觉
  - 如果是 thread，用 "1/"、"2/" 编号
format:
  title_style: "无标题，直接正文"
  paragraph_length: "极短，每段 1~3 行"
  has_summary: false
  has_tags: true
```

---

## 三、体裁配置（Genre）

体裁决定文章的**内容结构和叙事方式**。

### 3.1 long_article（长文章）

```yaml
name: "长文章"
structure:
  - 引人入胜的开头（故事/问题/场景）
  - 正文展开（3~5 个小节，层层递进）
  - 案例或数据支撑
  - 总结升华
  - 结尾金句或行动号召
```

### 3.2 tutorial（教程/指南）

```yaml
name: "教程/指南"
structure:
  - 目标说明：解决什么问题
  - 前置条件：需要什么准备
  - 步骤详解：分步骤说明，每步有要点
  - 常见问题：可能遇到的坑
  - 进阶建议：下一步可以做什么
```

### 3.3 review（评测/复盘）

```yaml
name: "评测/复盘"
structure:
  - 评测对象简介
  - 评价维度（列出评估标准）
  - 各维度分析（优缺点）
  - 综合评分/结论
  - 适合人群/使用建议
```

### 3.4 opinion（观点/评论）

```yaml
name: "观点/评论"
structure:
  - 核心观点（开门见山）
  - 背景/上下文
  - 论证过程（正反两面）
  - 反驳可能的质疑
  - 结论与展望
```

### 3.5 story（故事/叙事）

```yaml
name: "故事/叙事"
structure:
  - 场景设定（时间、地点、人物）
  - 冲突/转折
  - 过程展开
  - 高潮
  - 结局与感悟
```

---

## 四、意图路由表

根据用户消息前缀，自动映射到对应的 **渠道 + 体裁** 组合。

| 用户前缀 | 渠道 (channel) | 体裁 (genre) | 说明 |
|----------|---------------|-------------|------|
| `保存：` / `记录：` / `知识库：` / `存档：` / `记下来：` | — | — | 不触发输出，仅保存 |
| `整理成文章：` | blog | long_article | 整理成博客长文 |
| `生成文章：` | blog | long_article | 同"整理成文章" |
| `写成文章：` | blog | long_article | 同"整理成文章" |
| `输出文章：` | blog | long_article | 同"整理成文章" |
| `发到公众号：` | wechat | long_article | 公众号文章 |
| `发小红书：` | xiaohongshu | opinion | 小红书风格短评/种草 |
| `发知乎：` | zhihu | opinion | 知乎风格回答/观点 |
| `发即刻：` | jike | opinion | 即刻风格短动态 |
| `发twitter：` | twitter | opinion | 推特风格短观点 |

> **扩展方式**：在路由表中增加一行即可支持新渠道。  
> 如果前缀匹配不到，默认使用 `channel=blog, genre=long_article`。

---

## 五、Prompt 组装规则

最终发送给 LLM 的 prompt 按以下结构组装：

```
[System Prompt]
  ↓
[User Prompt]
  ├── 渠道风格指令（根据 channel 选择）
  ├── 体裁结构指令（根据 genre 选择）
  ├── 主题：{query}
  ├── 关联知识（source_topics，如有）
  └── 补充说明（extra_instructions，如有）
```

### 5.1 渠道风格指令模板

```
【平台要求】
你正在为一篇「{channel_name}」平台的内容写作。
风格要求：
{channel.style_rules 逐条列出}
格式要求：
- 标题风格：{channel.format.title_style}
- 段落长度：{channel.format.paragraph_length}
{channel.format.has_summary ? "- 结尾需包含总结" : ""}
{channel.format.has_tags ? "- 结尾需包含 3~5 个话题标签" : ""}
```

### 5.2 体裁结构指令模板

```
【文章结构】
这是一篇「{genre_name}」，请按以下结构组织内容：
{genre.structure 逐条列出}
```

### 5.3 完整 Prompt 示例（wechat + long_article）

``````
【平台要求】
你正在为一篇「微信公众号」平台的内容写作。
风格要求：
- 文章长度 1500~3000 字
- 段落之间空一行，便于移动端阅读
- 使用小标题划分层次
- 语言正式但不生硬，可适当使用比喻和案例
- 结尾有简短总结或金句收束
- 不使用 emoji
格式要求：
- 标题风格：一句话标题，有吸引力
- 段落长度：每段 3~5 行，不超过 100 字
- 结尾需包含总结

【文章结构】
这是一篇「长文章」，请按以下结构组织内容：
- 引人入胜的开头（故事/问题/场景）
- 正文展开（3~5 个小节，层层递进）
- 案例或数据支撑
- 总结升华
- 结尾金句或行动号召

【主题】
vibe coding 最明显的价值在于降低编程门槛

【关联知识】（如有）
- AI 编程助手
- 低代码平台

【补充说明】（如有）
原始消息: vibe coding 最明显的价值在于降低编程门槛...

请根据以上要求生成一篇完整的文章。
``````

---

## 六、修改记录

| 日期 | 修改内容 | 修改人 |
|------|---------|--------|
| 2026-04-26 | 创建初始版本 | Kimi |

---

*文档版本: v1.0*  
*对应代码: `src/output/output_engine.py`, `src/core/message_handler.py`*
