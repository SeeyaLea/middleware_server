"""
author: the Dawn
date: 2025/12/09
API密钥调用记录与统计模块
    提供API密钥调用记录功能，包括：
    1. 记录用户API密钥调用详情到分表
    2. 统计API响应时间并分类存储
    3. 将Redis中的响应时间统计同步到SQL数据库
    4. 记录用户每日API调用次数和失败次数
"""

import json
import traceback
from datetime import datetime
import time

from project_services.models.apikey import ApiKeysTable
from project_services.database.pg_connection import DBSession, AK_DBSession
from project_services.utils.public_tools import (
    acquire_lock,
    generate_ulid,
    make_now_datetime,
)
from project_services.database.redis_connection import redis_connection_method
from project_services.models.system_config import (
    UserApiCallLogsTable,
    ResponseTimeLogsTable,
)
from project_services.services.os_logs import LogSprint
from project_services.services.user_service import (
    create_table_if_not_exists,
    get_ak_table,
)


# 记录用户apikey调用记录（分表）
def _apikey_call_log(params):
    """
    记录用户API密钥调用记录到分表

    将用户的API密钥调用信息插入到对应的用户分表中，用于统计和审计API调用情况

    Args:
        params: 包含API调用信息的字典
            - user_id: 用户ID
            - api_key_id: API密钥ID
            - request_method: 请求方法
            - request_params: 请求参数
            - service_id: 服务ID
            - tool_id: 工具ID
            - response_code: 响应代码
            - request_time: 请求时间
            - error_type: 错误类型
            - response_msec: 响应时间（毫秒）

    Returns:
        bool: 记录成功返回True，失败返回False
    """
    ak_session = AK_DBSession()
    user_id = params["user_id"]
    try:
        api_key_id = params["api_key_id"]
        request_method = params["request_method"]
        request_params = params["request_params"]
        service_id = params["service_id"]
        service_tool_id = params["tool_id"]
        response_code = params["response_code"]
        request_time = params["request_time"]
        error_type = params["error_type"]
        response_msec = params["response_msec"]
        res = create_table_if_not_exists(user_id)
        if res:
            api_call = get_ak_table(user_id)
            info = {
                "api_key_id": api_key_id,
                "request_method": request_method,
                "request_params": json.dumps(request_params),
                "service_id": service_id,
                "service_tool_id": service_tool_id,
                "response_code": str(response_code),
                "request_time": request_time,
                "error_type": error_type,
                "response_msec": response_msec,
            }
            stmt = api_call.insert().values(**info)
            ak_session.execute(stmt)
            ak_session.commit()
            return True
        else:
            return False
    except Exception as e:
        LogSprint.error(
            "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
            __file__,
            traceback.extract_stack()[-1].lineno,
            str(e),
            exc_info=True,
        )
        return False


# 响应时间统计记录
def _response_log(params):
    """
    记录API响应时间统计信息

    将API响应时间按不同区间分类统计，并存储到Redis中

    Args:
        params: 包含响应时间信息的字典
            - response_msec: 响应时间（毫秒）

    Returns:
        None
    """
    redis_con = redis_connection_method()
    reponse_time = params["response_msec"]
    lock_key = "lock_response_log"
    try:
        if reponse_time < 100:
            res = redis_con.hincrby(lock_key, "under_100", 1)
        elif 100 <= reponse_time < 200:
            res = redis_con.hincrby(lock_key, "from_100_to_200", 1)
        elif 200 <= reponse_time < 500:
            res = redis_con.hincrby(lock_key, "from_200_to_500", 1)
        elif 500 <= reponse_time < 1000:
            res = redis_con.hincrby(lock_key, "from_500_to_1000", 1)
        elif reponse_time >= 1000:
            res = redis_con.hincrby(lock_key, "over_1000", 1)
        redis_con.hincrby(lock_key, "total_num", 1)
        _redis_to_sql()
    except Exception as e:
        LogSprint.error(
            "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
            __file__,
            traceback.extract_stack()[-1].lineno,
            str(e),
            exc_info=True,
        )


# redis数据同步到sql
def _redis_to_sql():
    """
    将Redis中的响应时间统计数据同步到SQL数据库

    获取Redis中的响应时间统计数据，与数据库中的数据合并，并清空Redis中的临时数据

    Args:
        无直接参数，通过Redis连接获取数据

    Returns:
        bool: 同步成功返回True，失败返回False
    """
    session01 = DBSession()
    redis_con = redis_connection_method()
    lock_key = "lock_redis_to_sql"
    data_key = "lock_response_log"
    try:
        lock = acquire_lock(lock_key, "1", 10)
        if lock:
            log_data = session01.query(ResponseTimeLogsTable).first()
            temp_redis_data = redis_con.hgetall(data_key)
            redis_data = {
                k.decode("utf-8"): int(v.decode("utf-8"))
                for k, v in temp_redis_data.items()
            }
            if log_data:
                log_data.under_100 = log_data.under_100 + redis_data.get("under_100", 0)
                log_data.from_100_to_200 = log_data.from_100_to_200 + redis_data.get(
                    "from_100_to_200", 0
                )
                log_data.from_200_to_500 = log_data.from_200_to_500 + redis_data.get(
                    "from_200_to_500", 0
                )
                log_data.from_500_to_1000 = log_data.from_500_to_1000 + redis_data.get(
                    "from_500_to_1000", 0
                )
                log_data.over_1000 = log_data.over_1000 + redis_data.get("over_1000", 0)
                log_data.total_num = log_data.total_num + redis_data.get("total_num", 0)
                session01.commit()
            else:
                log_data = ResponseTimeLogsTable()
                log_data.under_100 = redis_data.get("under_100", 0)
                log_data.from_100_to_200 = redis_data.get("from_100_to_200", 0)
                log_data.from_200_to_500 = redis_data.get("from_200_to_500", 0)
                log_data.from_500_to_1000 = redis_data.get("from_500_to_1000", 0)
                log_data.over_1000 = redis_data.get("over_1000", 0)
                log_data.total_num = redis_data.get("total_num", 0)
                session01.add(log_data)
                session01.commit()
            redis_con.delete(data_key)
            redis_con.delete(lock_key)
            return True
        else:
            return False
    except Exception as e:
        LogSprint.error(
            "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
            __file__,
            traceback.extract_stack()[-1].lineno,
            str(e),
            exc_info=True,
        )
    finally:
        session01.close()


# 用户apikey调用记录
def _user_api_call_log(params):
    """
    记录用户API密钥调用日志

    统计用户每日API调用次数和失败次数，并更新到数据库

    Args:
        params: 包含API调用信息的字典
            - user_id: 用户ID
            - api_key_id: API密钥ID
            - service_id: 服务ID
            - response_code: 响应代码

    Returns:
        bool: 记录成功返回True，失败返回False
    """
    session01 = DBSession()
    redis_con = redis_connection_method()
    user_id = params["user_id"]
    lock_key = "lock_" + user_id
    try:
        api_key_id = params["api_key_id"]
        mcp_id = params["service_id"]
        response_code = params["response_code"]
        lock_key = lock_key + str(mcp_id) + str(api_key_id) + "_user_call"
        lock = acquire_lock(lock_key, "1", 10)
        index = 0
        while lock is False:
            lock = acquire_lock(lock_key, "1", 10)
            index = index + 1
            if index > 5:
                break
            time.sleep(1)
        # 获取当前日期 年月日
        now_time = datetime.now()
        time_str = datetime.strftime(now_time, "%Y-%m-%d")
        temp01 = (
            session01.query(UserApiCallLogsTable)
            .filter(UserApiCallLogsTable.user_id == user_id)
            .filter(UserApiCallLogsTable.mcp_id == mcp_id)
            .filter(UserApiCallLogsTable.create_date == time_str)
            .first()
        )
        if temp01:
            temp01.num = temp01.num + 1
            if str(response_code) != "200":
                temp01.failed_num = temp01.failed_num + 1
            session01.commit()
        else:
            new_log = UserApiCallLogsTable()
            new_log.user_id = user_id
            new_log.api_key_id = api_key_id
            new_log.mcp_id = mcp_id
            new_log.num = 1
            if str(response_code) != "200":
                new_log.failed_num = 1
            else:
                new_log.failed_num = 0
            new_log.create_date = time_str
            session01.add(new_log)
            session01.commit()
        redis_con.delete(lock_key)
        return True
    except Exception as e:
        LogSprint.error(
            "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
            __file__,
            traceback.extract_stack()[-1].lineno,
            str(e),
            exc_info=True,
        )
        return False
    finally:
        session01.close()
        redis_con.delete(lock_key)


NOT_EDIT_API_KEY = ["PuzzleVision"]


def _generate_pv_api_key(user_id, api_key):
    """
    生成API密钥

    生成API密钥的哈希值和掩码值，并保存到数据库

    Args:
        user_id: 用户ID
        api_key: API密钥

    Returns:
        tuple: 生成的API密钥和掩码值
    """
    session01 = DBSession()
    try:
        if api_key:
            return api_key
        api_key = "ak_" + generate_ulid()
        new_ak = ApiKeysTable()
        new_ak.user_id = user_id
        new_ak.name = "PuzzleVision"
        new_ak.key_hash = ""
        new_ak.masked_key = api_key
        new_ak.status = "enable"
        new_ak.rate_limit = 1000
        new_ak.create_time = make_now_datetime()
        new_ak.update_time = make_now_datetime()
        session01.add(new_ak)
        session01.commit()
        return api_key
    except Exception as e:
        LogSprint.error(
            "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
            __file__,
            traceback.extract_stack()[-1].lineno,
            str(e),
            exc_info=True,
        )
        return api_key
    finally:
        session01.close()
