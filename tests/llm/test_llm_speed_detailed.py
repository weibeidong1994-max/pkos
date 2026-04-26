#!/usr/bin/env python3
"""LLM 模型响应速度测试脚本"""

import time
import sys
import os
import asyncio
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from llm.client import LLMClient
import yaml

def load_config():
    """加载配置文件"""
    config_path = os.path.join(os.path.dirname(__file__), 'config', 'config.yaml')
    with open(config_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)

async def test_model_speed(client, model_name, prompt):
    """测试模型响应速度"""
    print(f"\n测试 {model_name} 模型...")
    print("-" * 50)
    
    start_time = time.time()
    try:
        response = await client.chat(prompt, temperature=0.7)
        end_time = time.time()
        
        elapsed = end_time - start_time
        
        print(f"✅ 响应成功")
        print(f"📝 响应内容: {response[:100]}..." if len(response) > 100 else f"📝 响应内容: {response}")
        print(f"⏱️  响应时间: {elapsed:.2f} 秒")
        print(f"📊 响应长度: {len(response)} 字符")
        
        return {
            'success': True,
            'elapsed': elapsed,
            'response_length': len(response),
            'response': response
        }
    except Exception as e:
        end_time = time.time()
        elapsed = end_time - start_time
        
        print(f"❌ 响应失败: {e}")
        print(f"⏱️  失败时间: {elapsed:.2f} 秒")
        
        return {
            'success': False,
            'elapsed': elapsed,
            'error': str(e)
        }

async def main():
    print("=" * 50)
    print("LLM 模型响应速度详细测试")
    print("=" * 50)
    
    config = load_config()
    
    print("\n📋 配置信息:")
    print(f"Provider: {config['llm']['primary']['provider']}")
    print(f"主模型: {config['llm']['primary']['model']}")
    print(f"轻量模型: {config['llm']['light']['model']}")
    print(f"主模型 max_tokens: {config['llm']['primary']['max_tokens']}")
    print(f"轻量模型 max_tokens: {config['llm']['light']['max_tokens']}")
    print(f"Base URL: {config['llm']['primary']['base_url']}")
    
    test_prompts = [
        "请用一句话回答：今天天气怎么样？",
        "请简要介绍一下人工智能",
        "请用三个词形容春天"
    ]
    
    print("\n" + "=" * 50)
    print("测试主模型 (GLM-4.7)")
    print("=" * 50)
    
    primary_client = LLMClient(
        provider=config['llm']['primary']['provider'],
        model=config['llm']['primary']['model'],
        api_key=config['llm']['primary']['api_key'],
        max_tokens=config['llm']['primary']['max_tokens'],
        base_url=config['llm']['primary']['base_url']
    )
    
    primary_results = []
    for i, prompt in enumerate(test_prompts, 1):
        print(f"\n测试 {i}/{len(test_prompts)}")
        result = await test_model_speed(primary_client, "GLM-4.7", prompt)
        primary_results.append(result)
        await asyncio.sleep(1)
    
    print("\n" + "=" * 50)
    print("测试轻量模型 (GLM-4.7-Flash)")
    print("=" * 50)
    
    light_client = LLMClient(
        provider=config['llm']['light']['provider'],
        model=config['llm']['light']['model'],
        api_key=config['llm']['light']['api_key'],
        max_tokens=config['llm']['light']['max_tokens'],
        base_url=config['llm']['light']['base_url']
    )
    
    light_results = []
    for i, prompt in enumerate(test_prompts, 1):
        print(f"\n测试 {i}/{len(test_prompts)}")
        result = await test_model_speed(light_client, "GLM-4.7-Flash", prompt)
        light_results.append(result)
        await asyncio.sleep(1)
    
    print("\n" + "=" * 50)
    print("测试总结")
    print("=" * 50)
    
    primary_times = [r['elapsed'] for r in primary_results if r['success']]
    light_times = [r['elapsed'] for r in light_results if r['success']]
    
    if primary_times:
        avg_primary = sum(primary_times) / len(primary_times)
        print(f"\n主模型 (GLM-4.7):")
        print(f"  ✅ 成功率: {len(primary_times)}/{len(primary_results)}")
        print(f"  ⏱️  平均响应时间: {avg_primary:.2f} 秒")
        print(f"  📊 最快: {min(primary_times):.2f} 秒")
        print(f"  📊 最慢: {max(primary_times):.2f} 秒")
    
    if light_times:
        avg_light = sum(light_times) / len(light_times)
        print(f"\n轻量模型 (GLM-4.7-Flash):")
        print(f"  ✅ 成功率: {len(light_times)}/{len(light_results)}")
        print(f"  ⏱️  平均响应时间: {avg_light:.2f} 秒")
        print(f"  📊 最快: {min(light_times):.2f} 秒")
        print(f"  📊 最慢: {max(light_times):.2f} 秒")
    
    if primary_times and light_times:
        speedup = avg_primary / avg_light
        print(f"\n🚀 性能对比:")
        if speedup > 1:
            print(f"  轻量模型比主模型快 {speedup:.2f} 倍")
        else:
            print(f"  主模型比轻量模型快 {1/speedup:.2f} 倍")
    
    print("\n" + "=" * 50)
    print("测试完成！")
    print("=" * 50)

if __name__ == "__main__":
    asyncio.run(main())
