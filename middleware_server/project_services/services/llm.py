"""
测试 VLM, LLM 服务的连通性
author: lidd
version: 2026-02-12
"""

import httpx
from typing import Tuple, List, Dict, Any


async def test_openai_connectivity(
    url: str, openai_api_key: str, model_name: str
) -> Tuple[bool, str, List[Dict[str, Any]]]:
    """
    （异步版本）测试 OpenAI 兼容接口的连通性，获取可用模型列表，并校验指定模型是否存在。

    Args:
        url: 服务基础地址，例如 "https://api.openai.com"
        openai_api_key: OpenAI API Key
        model_name: 需要校验的模型名称

    Returns:
        Tuple[bool, str, List[Dict[str, Any]]]:
            - success: 是否连通且模型存在
            - message: 结果描述信息
            - models: 模型列表（失败时为空列表）
    """
    endpoint = f"{url.rstrip('/')}/v1/models"
    headers = {
        "Authorization": f"Bearer {openai_api_key}",
        "Content-Type": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(endpoint, headers=headers)

        if response.status_code == 200:
            data = response.json()
            models = data.get("data", [])
            model_ids = [m.get("id", "unknown") for m in models]

            if model_name in model_ids:
                return (
                    True,
                    f"连接成功，模型 '{model_name}' 可用。共 {len(models)} 个模型",
                    models,
                )
            else:
                return (
                    False,
                    (
                        f"连接成功，但模型 '{model_name}' 不在可用列表中。"
                        f"可用模型: {model_ids}"
                    ),
                    models,
                )
        else:
            return (
                False,
                f"请求失败，状态码: {response.status_code}，响应: {response.text}",
                [],
            )

    except httpx.ConnectError:
        return False, f"无法连接到 {endpoint}，请检查地址是否正确", []
    except httpx.TimeoutException:
        return False, f"请求超时，目标地址: {endpoint}", []
    except Exception as e:
        return False, f"请求异常: {str(e)}", []


def test_openai_connectivity_sync(
    url: str, openai_api_key: str, model_name: str
) -> Tuple[bool, str, List[Dict[str, Any]]]:
    """
    （同步版本）测试 OpenAI 兼容接口的连通性，获取可用模型列表，并校验指定模型是否存在。

    Args:
        url: 服务基础地址，例如 "https://api.openai.com"
        openai_api_key: OpenAI API Key
        model_name: 需要校验的模型名称

    Returns:
        Tuple[bool, str, List[Dict[str, Any]]]:
            - success: 是否连通且模型存在
            - message: 结果描述信息
            - models: 模型列表（失败时为空列表）
    """
    endpoint = f"{url.rstrip('/')}/v1/models"
    headers = {
        "Authorization": f"Bearer {openai_api_key}",
        "Content-Type": "application/json",
    }

    try:
        with httpx.Client(timeout=15) as client:
            response = client.get(endpoint, headers=headers)

        if response.status_code == 200:
            data = response.json()
            models = data.get("data", [])
            model_ids = [m.get("id", "unknown") for m in models]

            if model_name in model_ids:
                return (
                    True,
                    f"连接成功，模型 '{model_name}' 可用。共 {len(models)} 个模型",
                    models,
                )
            else:
                return (
                    False,
                    (
                        f"连接成功，但模型 '{model_name}' 不在可用列表中。"
                        f"可用模型: {model_ids}"
                    ),
                    models,
                )
        else:
            return (
                False,
                f"请求失败，状态码: {response.status_code}，响应: {response.text}",
                [],
            )

    except httpx.ConnectError:
        return False, f"无法连接到 {endpoint}，请检查地址是否正确", []
    except httpx.TimeoutException:
        return False, f"请求超时，目标地址: {endpoint}", []
    except Exception as e:
        return False, f"请求异常: {str(e)}", []
