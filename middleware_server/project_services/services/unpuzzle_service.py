import requests

from project_services.services.os_logs import LogSprint
from project_services.config import (
    UNPUZZLE_MCP_REGISTER_URL,
    UNPUZZLE_MCP_UNREGISTER_URL,
)


def send_unpuzzle_register_request(
    service_id,
    data_type,
    task_type,
    server_name,
    server_desc,
    server_type,
    model_weight_path,
    model_config_path,
):
    """
    向 MCP 部署服务端发送 UnPuzzle 模型注册请求

    Args:
        service_id: 服务ID
        data_type: 数据类型
        task_type: 任务类型
        server_name: 服务名称
        server_desc: 服务描述
        onnx_path: ONNX 模型路径
        model_config_path: 模型配置文件路径

    Returns:
        tuple: (success: bool, response_data: dict or str)
            - success: 是否成功
            - response_data: 成功时返回响应数据，失败时返回错误信息
    """
    register_data = {
        "server_id": str(service_id),
        "data_type": data_type,
        "task_type": task_type,
        "server_name": server_name,
        "server_desc": server_desc,
        "server_type": server_type,
        "model_weight_path": model_weight_path,
        "model_config_path": model_config_path,
    }
    LogSprint.info("UnPuzzle 注册请求数据: %s", register_data)

    try:
        # 发送注册请求
        response = requests.post(
            UNPUZZLE_MCP_REGISTER_URL,
            json=register_data,
            headers={"Content-Type": "application/json"},
            timeout=30,
        )

        if response.status_code == 200:
            response_data = response.json()
            LogSprint.info("UnPuzzle 注册请求提交成功: %s", response_data)
            return True, response_data
        else:
            error_msg = f"状态码: {response.status_code}, 响应: {response.text}"
            LogSprint.error("UnPuzzle 注册失败, %s", error_msg)
            return False, f"MCP 部署服务端注册失败: {response.text}"

    except requests.exceptions.Timeout:
        LogSprint.error("UnPuzzle 注册请求超时")
        return False, "MCP 部署服务端请求超时，请稍后重试"
    except requests.exceptions.ConnectionError:
        LogSprint.error("MCP 部署服务端连接失败")
        return False, "无法连接到 MCP 部署服务端，请稍后重试"
    except Exception as req_e:
        LogSprint.error("UnPuzzle 注册请求异常: %s", str(req_e))
        return False, f"UnPuzzle 注册请求异常: {str(req_e)}"


def send_unpuzzle_unregister_request(service_id):
    """
    向 MCP 部署服务端发送 UnPuzzle 注销服务请求

    Args:
        service_id: 服务ID

    Returns:
        tuple: (success: bool, response_data: dict or str)
            - success: 是否成功
            - response_data: 成功时返回响应数据，失败时返回错误信息
    """
    unregister_data = {
        "server_id": str(service_id),
    }
    LogSprint.info("UnPuzzle 停止服务请求数据: %s", unregister_data)

    try:
        # 发送注销请求
        response = requests.post(
            UNPUZZLE_MCP_UNREGISTER_URL,
            json=unregister_data,
            headers={"Content-Type": "application/json"},
            timeout=30,
        )

        if response.status_code == 200:
            response_data = response.json()
            LogSprint.info("UnPuzzle 停止服务请求成功: %s", response_data)
            return True, response_data
        else:
            error_msg = f"状态码: {response.status_code}, 响应: {response.text}"
            LogSprint.error("UnPuzzle 停止服务失败, %s", error_msg)
            return False, f"MCP 部署服务端停止服务失败: {response.text}"

    except requests.exceptions.Timeout:
        LogSprint.error("UnPuzzle 停止服务请求超时")
        return False, "MCP 部署服务端请求超时，请稍后重试"
    except requests.exceptions.ConnectionError:
        LogSprint.error("MCP 部署服务端连接失败")
        return False, "无法连接到 MCP 部署服务端，请稍后重试"
    except Exception as req_e:
        LogSprint.error("UnPuzzle 停止服务请求异常: %s", str(req_e))
        return False, f"UnPuzzle 停止服务请求异常: {str(req_e)}"
