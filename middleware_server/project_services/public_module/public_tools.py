# -*- coding:utf-8-*-
import hashlib
import time

import jwt
import ulid
import json
import random
import string
import requests
from datetime import datetime, timedelta
import base64

from project_services.config import API_SECRET
from project_services.public_module.redis_connection import redis_connection_method
from project_services.system_config_module.os_logs import LogSprint


RE_SUCCESS = 200  # 请求成功
RE_FAILED = 201  # 请求失败
RE_EXCEPT = 202  # 请求异常
RETURN_EXCEPT = {"status": RE_EXCEPT, "message": "请求异常,稍后再试!"}


# 生成唯一id
def generate_ulid():
    """
    生成唯一ID
    
    Args:
        无参数
        
    Returns:
        str: 生成的唯一ID字符串（小写）
    """
    return str(ulid.new()).lower()


# 统一处理返回值
def result_json(status, message="", data=[]):
    """
    统一处理返回值格式
    
    Args:
        status: 响应状态码
        message: 响应消息
        data: 响应数据，默认为空列表
        
    Returns:
        str: JSON格式的响应结果
    """
    result01 = {"status": status, "data": data, "message": message}
    info_json = json.dumps(result01)
    return info_json


# md5
def get_md5(data):
    """
    计算字符串的MD5哈希值
    
    Args:
        data: 要计算MD5的字符串
        
    Returns:
        str: 计算得到的MD5哈希值（十六进制）
    """
    obj = hashlib.md5()
    obj.update(data.encode('utf-8'))
    result = obj.hexdigest()
    return result


# 获取当前时间
def make_now_datetime():
    """
    获取当前时间并转换为字符串格式
    
    Args:
        无参数
        
    Returns:
        str: 当前时间的字符串表示，格式为"YYYY-MM-DD HH:MM:SS"
    """
    now_time = datetime.now()
    time_str = datetime.strftime(now_time, "%Y-%m-%d %H:%M:%S")
    return time_str


# 时间转换为字符串
def make_str_time(timestr):
    """
    将datetime对象转换为字符串格式
    
    Args:
        timestr: datetime对象
        
    Returns:
        str: 时间的字符串表示，格式为"YYYY-MM-DD HH:MM:SS"
    """
    create_time = datetime.strftime(timestr, "%Y-%m-%d %H:%M:%S")
    return create_time


# def aes_encrypt(de_str):  # 加密
#     key = b'0987654321654321'  # 秘钥
#     iv = b'1234567890654321'  # 偏移量
#     aes = AES.new(key, AES.MODE_CBC, iv)  # 创建对象
#     # aes = AES.new(self.key, AES.MODE_ECB, self.iv)  # 创建对象
#     count = len(de_str.encode('utf-8'))
#     if count % 16 != 0:  # 加密文本必须是16的倍数
#         add = 16 - (count % 16)
#         de_str = de_str + '\0' * add
#     message = aes.encrypt(de_str.encode('utf-8'))  # AES加密
#     message2 = base64.b64encode(message)  # base64加密戳转化字符串
#     return message2


# def aes_decrypt(enStr):
#     key = "1234567890123456".encode("utf-8")
#     iv = "1234567890123456".encode("utf-8")
#     cipher = AES.new(key, AES.MODE_CBC, iv)
#     decryptByts = base64.b64decode(enStr)
#     msg = cipher.decrypt(decryptByts).decode("utf-8")
#     return msg.rstrip('\0')


# 加锁
def acquire_lock(lock_key, lock_value, expiration):
    """
    获取Redis分布式锁
    
    Args:
        lock_key: 锁的键名
        lock_value: 锁的值
        expiration: 锁的过期时间（秒）
        
    Returns:
        bool: 获取锁成功返回True，失败返回False
    """
    try:
        redis_con = redis_connection_method()
        return redis_con.set(lock_key, lock_value, nx=True, ex=expiration)
    except Exception as e:
        LogSprint.error('\033[1;31m "{0}" \033[0m'.format(e))
        return False


# 释放锁
def release_lock(lock_key):
    """
    释放Redis分布式锁
    
    Args:
        lock_key: 锁的键名
        
    Returns:
        bool: 释放锁成功返回True，失败返回False
    """
    try:
        redis_con = redis_connection_method()
        redis_con.delete(lock_key)
    except Exception as e:
        LogSprint.error('\033[1;31m "{0}" \033[0m'.format(e))
        return False


# 获取token
def get_token(body):
    """
    生成JWT Token
    
    Args:
        body: 包含用户信息的字典，必须包含user_id、user_type_id、user_name、sms_id字段
        
    Returns:
        str: 生成的JWT Token
    """
    dic = {"user_id": body["user_id"], "user_type_id": body["user_type_id"], "user_name": body["user_name"],
           "jwt_id": body["sms_id"]}
    token = jwt.encode(dic, '9kC6x7icTxxG8nWE', algorithm="HS256")
    return token


# 短信生成6位数的验证码
def generate_code():
    """
    生成6位数字的验证码
    
    Args:
        无参数
        
    Returns:
        str: 生成的6位数字验证码
    """
    get_random = ''
    for i in range(6):
        one_number = str(random.randint(0, 9))
        get_random += one_number
    return get_random


# 生成一个指定长度随机密码
def create_password(length):
    """
    生成指定长度的随机密码
    
    Args:
        length: 密码长度
        
    Returns:
        str: 生成的随机密码（包含数字和大小写字母）
    """
    password_pool = string.digits + string.ascii_letters
    new_pwd = ""
    for i in range(0, length):
        new_pwd = new_pwd + random.choice(password_pool)
    return new_pwd


def url_request(url, params, max_retries=10, retry_delay=10):
    """
    发送HTTP POST请求，支持重试机制
    
    Args:
        url: 请求的URL地址
        params: 请求参数
        max_retries: 最大重试次数，默认10次
        retry_delay: 初始重试延迟（秒），默认10秒
        
    Returns:
        dict: 请求成功返回响应JSON数据，失败返回False
    """
    try:
        headers = {
            'Content-Type': 'application/json',
        }
        # new_params = create_sign(params)   # 创建签名
        retries = 0
        while retries < max_retries:
            try:
                response = requests.request("POST", url, headers=headers, data=json.dumps(params))
                # 如果请求成功，直接返回响应
                if response.status_code == 200:
                    request_status = True
                    LogSprint.info('\033[1;32m "{0}" \033[0m'.format(response.text))
                    return json.loads(response.text)
                else:
                    LogSprint.error('\033[1;31m "{0}" \033[0m'.format(response.text))
                    return False
            except requests.RequestException as e:
                retries += 1
                if retries < max_retries:
                    info = f"Request failed, retrying in {retry_delay} seconds... ({retries}/{max_retries})"
                    LogSprint.error('\033[1;31m "{0}" \033[0m'.format(e))
                    LogSprint.error('\033[1;31m "{0}" \033[0m'.format(info))
                    time.sleep(retry_delay)
                    retry_delay += retry_delay
                else:
                    LogSprint.error('\033[1;31m "{0}" \033[0m'.format("Max retries reached, request failed."))
                    return False
    except Exception as e:
        LogSprint.error('\033[1;31m "{0}" \033[0m'.format(e))
        return False


def create_sign(params):  # 获取请求签名
    if 'time_samp' not in params.keys():
        params['time_samp'] = str(int(time.time()))
    sorted_params = sorted(params.items())
    # 拼接参数
    sign_str = ''
    for key, value in sorted_params:
        # 只处理字符串和数字类型的值
        if isinstance(value, (str, int, float)):
            sign_str += f'{key}={value}&'
        else:
            sign_str += f'{key}=&'
    # 添加密钥
    sign_str += f'secret={API_SECRET}'
    # 进行两次MD5加密
    final_sign = get_md5(get_md5(sign_str))
    params['sign'] = final_sign
    return params


# 验证请求是否合法
def verify_request_secret(params):
    sign = params.pop('sign', None)
    if not sign:
        return False
    new_params = create_sign(params)
    if new_params['sign'] == sign:
        params["status"] = ""
        new_params.pop("sign", None)
        return True
    return False