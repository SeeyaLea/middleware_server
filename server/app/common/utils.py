import json

RE_DICT = {
    "RE_SUCCESS": 200,
    "RE_FAILED": 201,
    "RE_EXCEPT": 202,
}

def result_json(status:str, message:str = "", data:str | list | dict | None = None):
    """
    统一处理返回值格式

    Args:
        status: 响应状态码
        message: 响应消息
        data: 响应数据，默认为空列表

    Returns:
        str: JSON格式的响应结果
    """

    return json.dumps({"status": RE_DICT.get(status, 202), "data": data, "message": message})
