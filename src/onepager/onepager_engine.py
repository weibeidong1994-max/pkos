"""Onepager 集成模块
将内容转换为 OnePage 信息图
"""
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class OnepagerEngine:
    """Onepager 引擎 - 生成 OnePage 信息图"""
    
    def __init__(self, llm_client, config):
        self.llm_client = llm_client
        self.config = config
        self.skill_path = Path(__file__).parent.parent.parent / "onepager"
        
        if not self.skill_path.exists():
            logger.warning(f"[OnepagerEngine] Skill 路径不存在: {self.skill_path}")
    
    async def generate_onepage(
        self,
        content: str,
        title: str,
        size: str = "portrait",
        style: str = "modern_business",
        density: str = "medium",
        output_dir: Optional[Path] = None
    ) -> Dict[str, Any]:
        """
        生成 OnePage 信息图
        
        Args:
            content: 要转换的内容（Markdown 或纯文本）
            title: 标题
            size: 尺寸 (portrait/landscape/square)
            style: 设计风格 (cyber/modern_business/fresh/neumorphism/memphis/soft_ui)
            density: 信息密度 (low/medium/high)
            output_dir: 输出目录
        
        Returns:
            生成结果
        """
        logger.info(f"[OnepagerEngine] 生成 OnePage: {title}")
        
        try:
            skill_md = self.skill_path / "SKILL.md"
            if not skill_md.exists():
                return {
                    "success": False,
                    "error": "Onepager skill 文件不存在"
                }
            
            with open(skill_md, 'r', encoding='utf-8') as f:
                skill_content = f.read()
            
            size_map = {
                "portrait": "A1",
                "landscape": "A2",
                "square": "A3"
            }
            
            style_map = {
                "cyber": "B1",
                "modern_business": "B2",
                "fresh": "B3",
                "neumorphism": "B4",
                "memphis": "B5",
                "soft_ui": "B6"
            }
            
            density_map = {
                "low": "C1",
                "medium": "C2",
                "high": "C3"
            }
            
            config_str = f"{size_map.get(size, 'A1')} {style_map.get(style, 'B2')} {density_map.get(density, 'C2')}"
            
            prompt = f"""你是一位顶尖的信息可视化设计师与前端开发专家。请根据以下内容生成一个精美的 OnePage 信息图。

## 用户内容

{content}

## 配置要求

用户选择的配置：{config_str}

请严格按照以下要求生成：

1. **尺寸**: {size} ({"纵向长图，宽 800px" if size == "portrait" else "横向宽图，16:9 比例" if size == "landscape" else "正方形，1:1 比例"})

2. **设计风格**: {style} ({"暗色底 + 荧光渐变 + 网格/光效" if style == "cyber" else "高级灰白 + 低饱和度渐变 + 微投影" if style == "modern_business" else "明亮色彩 + 弥散光影 + 毛玻璃" if style == "fresh" else "柔和光影 + 立体凸凹 + 卡片感" if style == "neumorphism" else "撞色几何 + 复古波普元素 + 做旧质感" if style == "memphis" else "柔和立体 + 玻璃悬浮 + 极简科技"})

3. **信息密度**: {density} ({"大幅精简，只保留核心金句和骨干关键词" if density == "low" else "结构化优化，提炼小标题，适度精简说明文字" if density == "medium" else "完整保留或适度扩写，利用多栏和卡片消化密集信息"})

## 输出要求

请生成一个**完整的、自包含的 HTML 文件**，要求：

1. 所有 CSS 内联在 `<style>` 标签中
2. 图表使用纯 CSS/SVG 绘制，不依赖外部 JS 库
3. 通过 Google Fonts `@import` 加载中文字体
4. 响应式设计，适配不同屏幕尺寸
5. 视觉效果精美，符合设计风格要求

请直接输出完整的 HTML 代码，不要有任何解释或说明。"""

            html_content = await self.llm_client.chat(prompt, temperature=0.7)
            
            if not html_content or not html_content.strip():
                return {
                    "success": False,
                    "error": "LLM 返回空内容"
                }
            
            if output_dir is None:
                output_dir = Path(self.config.get('paths.output_dir', 'data/output'))
            
            output_dir.mkdir(parents=True, exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_')).strip()
            safe_title = safe_title[:50] if safe_title else "onepage"
            
            file_name = f"{safe_title}-{timestamp}.html"
            file_path = output_dir / file_name
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            logger.info(f"[OnepagerEngine] OnePage 已保存: {file_path}")
            
            return {
                "success": True,
                "file_path": str(file_path),
                "file_name": file_name,
                "title": title,
                "size": size,
                "style": style,
                "density": density
            }
        
        except Exception as e:
            logger.error(f"[OnepagerEngine] 生成 OnePage 失败: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_available_styles(self) -> Dict[str, str]:
        """获取可用的设计风格"""
        return {
            "cyber": "科技极客 - 暗色底 + 荧光渐变 + 网格/光效",
            "modern_business": "现代商务 - 高级灰白 + 低饱和度渐变 + 微投影",
            "fresh": "清新自然 - 明亮色彩 + 弥散光影 + 毛玻璃",
            "neumorphism": "新拟态质感 - 柔和光影 + 立体凸凹 + 卡片感",
            "memphis": "现代孟菲斯 - 撞色几何 + 复古波普元素 + 做旧质感",
            "soft_ui": "现代软 UI - 柔和立体 + 玻璃悬浮 + 极简科技"
        }
    
    def get_available_sizes(self) -> Dict[str, str]:
        """获取可用的尺寸"""
        return {
            "portrait": "纵向长图 - 适合手机阅读，宽 800px",
            "landscape": "横向宽图 - 16:9 比例，适合演示/网页嵌入",
            "square": "正方形 - 1:1 比例，适合社交媒体"
        }
    
    def get_available_densities(self) -> Dict[str, str]:
        """获取可用的信息密度"""
        return {
            "low": "低密度 - 大留白，金句提炼，视觉优先",
            "medium": "中密度 - 图文均衡，结构化呈现，重点突出",
            "high": "高密度 - 干货满满，多栏/卡片布局，信息完整保留"
        }
