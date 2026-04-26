#!/usr/bin/env python3
"""测试 OnePage 功能"""
import httpx
import json

BASE_URL = "http://localhost:8001"

def test_onepager():
    """测试 OnePage 生成"""
    
    print("=" * 60)
    print("测试 OnePage 功能")
    print("=" * 60)
    
    # 测试 1: 获取可用的设计风格
    print("\n1. 获取可用的设计风格...")
    response = httpx.get(f"{BASE_URL}/api/onepager/styles", timeout=10.0)
    print(f"   状态码: {response.status_code}")
    print(f"   响应内容: {response.text[:200]}")
    styles = response.json()
    print(f"✅ 可用的设计风格:")
    for key, desc in styles.items():
        print(f"   - {key}: {desc}")
    
    # 测试 2: 获取可用的尺寸
    print("\n2. 获取可用的尺寸...")
    response = httpx.get(f"{BASE_URL}/api/onepager/sizes")
    sizes = response.json()
    print(f"✅ 可用的尺寸:")
    for key, desc in sizes.items():
        print(f"   - {key}: {desc}")
    
    # 测试 3: 获取可用的信息密度
    print("\n3. 获取可用的信息密度...")
    response = httpx.get(f"{BASE_URL}/api/onepager/densities")
    densities = response.json()
    print(f"✅ 可用的信息密度:")
    for key, desc in densities.items():
        print(f"   - {key}: {desc}")
    
    # 测试 4: 生成 OnePage
    print("\n4. 生成 OnePage...")
    
    test_content = """
# AI 时代的产品策略

## 核心观点

AI 正在重塑产品开发的每一个环节。从用户研究到功能设计，从开发测试到运营优化，AI 都在提供前所未有的效率提升。

## 关键策略

### 1. 用户为中心
- 深度理解用户需求
- 个性化体验设计
- 实时反馈优化

### 2. 数据驱动
- 全链路数据采集
- 智能分析与预测
- 自动化决策支持

### 3. 快速迭代
- 敏捷开发流程
- A/B 测试常态化
- 持续集成与部署

## 实施路径

1. **评估现状** - 分析现有产品的 AI 改造空间
2. **小步快跑** - 选择一个场景快速验证
3. **规模化** - 成功经验推广到更多场景
4. **持续优化** - 建立数据驱动的优化闭环

## 预期收益

- 效率提升 50-80%
- 用户满意度提升 30-50%
- 运营成本降低 40-60%
"""
    
    payload = {
        "content": test_content,
        "title": "AI 时代的产品策略",
        "size": "portrait",
        "style": "modern_business",
        "density": "medium"
    }
    
    print(f"   标题: {payload['title']}")
    print(f"   尺寸: {payload['size']}")
    print(f"   风格: {payload['style']}")
    print(f"   密度: {payload['density']}")
    print(f"\n   ⏳ 正在生成...")
    
    response = httpx.post(
        f"{BASE_URL}/api/onepager",
        json=payload,
        timeout=60.0
    )
    
    result = response.json()
    
    if result.get("success"):
        print(f"\n✅ OnePage 生成成功!")
        print(f"   文件路径: {result['file_path']}")
        print(f"   文件名: {result['file_name']}")
        print(f"   标题: {result['title']}")
        print(f"   尺寸: {result['size']}")
        print(f"   风格: {result['style']}")
        print(f"   密度: {result['density']}")
    else:
        print(f"\n❌ OnePage 生成失败!")
        print(f"   错误: {result.get('error')}")
    
    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)

if __name__ == "__main__":
    test_onepager()
