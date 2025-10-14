#!/usr/bin/env python
"""测试 API Key 是否有效"""
import os
from dotenv import load_dotenv
import httpx

load_dotenv()

def test_dashscope_api():
    """测试阿里云 DashScope API"""
    print("\n=== 测试阿里云 DashScope API ===")
    api_key = os.getenv("OPENAI_API_KEY")
    api_base = os.getenv("OPENAI_API_BASE")
    model = os.getenv("BASE_MODEL")

    print(f"API Base: {api_base}")
    print(f"API Key: {api_key[:20]}..." if api_key else "未设置")
    print(f"Model: {model}")

    try:
        response = httpx.post(
            f"{api_base}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": model,
                "messages": [{"role": "user", "content": "你好"}],
                "max_tokens": 10
            },
            timeout=10.0
        )

        if response.status_code == 200:
            print("✅ 阿里云 API Key 有效！")
            return True
        else:
            print(f"❌ 阿里云 API Key 无效")
            print(f"状态码: {response.status_code}")
            print(f"响应: {response.text}")
            return False
    except Exception as e:
        print(f"❌ 请求失败: {e}")
        return False


def test_siliconflow_api():
    """测试硅基流动 API"""
    print("\n=== 测试硅基流动 API ===")
    api_key = os.getenv("DEEPSEEK_API_KEY")
    api_base = os.getenv("DEEPSEEK_API_BASE")
    model = os.getenv("BACKUP_MODEL")

    print(f"API Base: {api_base}")
    print(f"API Key: {api_key[:20]}..." if api_key else "未设置")
    print(f"Model: {model}")

    try:
        response = httpx.post(
            f"{api_base}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": model,
                "messages": [{"role": "user", "content": "你好"}],
                "max_tokens": 10
            },
            timeout=10.0
        )

        if response.status_code == 200:
            print("✅ 硅基流动 API Key 有效！")
            return True
        else:
            print(f"❌ 硅基流动 API Key 无效")
            print(f"状态码: {response.status_code}")
            print(f"响应: {response.text}")
            return False
    except Exception as e:
        print(f"❌ 请求失败: {e}")
        return False


if __name__ == "__main__":
    print("开始测试 API Keys...")

    dashscope_ok = test_dashscope_api()
    siliconflow_ok = test_siliconflow_api()

    print("\n" + "="*50)
    print("测试总结:")
    print(f"阿里云 DashScope: {'✅ 可用' if dashscope_ok else '❌ 不可用'}")
    print(f"硅基流动: {'✅ 可用' if siliconflow_ok else '❌ 不可用'}")

    if not dashscope_ok and not siliconflow_ok:
        print("\n⚠️  所有 API Key 都无效，请按照以下步骤获取新的 API Key：")
        print("\n【方案1：阿里云 DashScope（推荐）】")
        print("1. 访问: https://bailian.console.aliyun.com/")
        print("2. 登录后，点击右上角「API-KEY 管理」")
        print("3. 创建新的 API Key")
        print("4. 复制 API Key 并更新 .env 文件中的 OPENAI_API_KEY")

        print("\n【方案2：硅基流动 SiliconFlow】")
        print("1. 访问: https://siliconflow.cn/")
        print("2. 注册/登录，进入「API管理」")
        print("3. 创建新的 API Key")
        print("4. 复制 API Key 并更新 .env 文件中的 DEEPSEEK_API_KEY")
