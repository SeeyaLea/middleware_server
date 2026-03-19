#!/usr/bin python
# -*- coding:utf-8-*-
"""
author: WuZhengJin
date: 2025/12/09
用户管理公共功能模块
包含用户认证、验证和管理相关的公共功能，主要包括：
1. 验证码生成与发送（短信、邮件）
2. Token管理与认证
3. 权限检查与验证
4. 用户组织与角色管理
5. API调用记录相关功能
"""

import ast
import json
import random
import smtplib
import traceback
from email.header import Header
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr

import jwt
import requests

from project_services.config import (
    TOKEN_EXPIRE,
    sms_sign,
    IS_SMS,
    account,
    sms_password,
    sms_send_url,
    EMAIL_HOST_USER,
    EMAIL_HOST_PASSWORD,
    EMAIL_TYPE,
    EMAIL_HOST,
    EMAIL_PORT,
    ALLOW_MULTIPLE_LOGIN,
    AUTH_URL,
    USER_JWT_SECRET,
    USER_JWT_ALGORITHM,
    SERVICE_JWT_SECRET,
    SERVICE_JWT_ALGORITHM,
)
import datetime
from project_services.database.pg_connection import (
    DBSession,
    AK_DBSession,
    ak_engine,
)
from project_services.utils.public_tools import (
    generate_ulid,
    make_now_datetime,
    create_sign,
)
from project_services.database.redis_connection import redis_connection_method
from project_services.services.os_logs import LogSprint
import urllib
import urllib.parse
import urllib.request
from xml.dom.minidom import parseString

from project_services.models.user import (
    UsersTable,
    OrganizationsTable,
    UserRoleTable,
)
from project_services.utils.token_white import NOT_REFRESH_TOKEN, SERVICE_ACCESS_MAP
from sqlalchemy import (
    MetaData,
    Table,
    Column,
    Integer,
    String,
    delete,
    desc,
    func,
    and_,
    DOUBLE_PRECISION,
    inspect,
    Text,
)

REGEX_PHONE = "^[1]([3-9])[0-9]{9}$"
metadata = MetaData()


def generate_code():
    """
    生成6位数的验证码

    Returns:
        str: 6位数字验证码字符串
    """
    get_random = ""
    for i in range(6):
        one_number = str(random.randint(0, 9))
        get_random += one_number
    return get_random


def get_verify_sms_model(code):
    """
    生成验证码短信发送模板

    Args:
        code: 验证码字符串

    Returns:
        str: 格式化后的短信模板内容
    """
    return sms_sign + "尊敬的客户您好，您的验证码为：{0}，请在5分钟内使用。".format(
        code
    )


def get_verify_email_model(code):
    """
    生成验证码邮件模板

    Args:
        code: 验证码字符串

    Returns:
        str: 格式化后的HTML邮件模板内容
    """
    return "<html><body><h2>【MCP】账号验证</h2><br>尊敬的用户，您好！<br><br>您的验证码为：<b>{0}</b>（5分钟内有效）<br><br>如非本人操作，请忽略此邮件。</body></html>".format(
        code
    )


def send_sms(content, mobile):
    """
    发送短信函数

    Args:
        content: 短信内容
        mobile: 手机号码

    Returns:
        int: 1表示发送成功，0表示发送失败
    """
    try:
        if not IS_SMS:
            return 1
        paras = {
            "action": "send",
            "account": account,
            "password": sms_password,
            "mobile": mobile,
            "content": content,
        }

        postdata = urllib.parse.urlencode(paras)
        rep = urllib.request.Request(
            url=sms_send_url, data=postdata.encode(encoding="utf_8", errors="ignore")
        )
        response = urllib.request.urlopen(rep)
        doc = parseString(response.read())
        root = doc.documentElement
        response.close()
        result = root.getElementsByTagName("returnstatus")[0].childNodes[0].data
        print(
            "返回余额：", root.getElementsByTagName("remainpoint")[0].childNodes[0].data
        )
        if result == "Success":
            return 1
        else:
            return 0
    except urllib.request.HTTPError as e:
        LogSprint.error(
            "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
            __file__,
            traceback.extract_stack()[-1].lineno,
            str(e),
            exc_info=True,
        )
    except urllib.request.URLError as e:
        LogSprint.error(
            "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
            __file__,
            traceback.extract_stack()[-1].lineno,
            str(e),
            exc_info=True,
        )
    return 0


def send_mail(address, title, message_info, msg_type="text"):
    """
    发送邮件

    Args:
        address: 收件人地址
        title: 邮件标题
        message_info: 邮件内容
        msg_type: 消息类型，默认为"text"，可选值："text"(纯文本)、"html"(HTML格式)

    Returns:
        list: 发送结果列表，[1, "发送邮件成功"]表示成功，其他值表示失败
    """
    try:
        sender = EMAIL_HOST_USER  # 发出邮件的邮箱地址
        pwd = EMAIL_HOST_PASSWORD  # 授权码POP3/SMTP，SMTP服务的密码
        # 判断发送方式，1为翔明邮箱，2为163邮箱
        if EMAIL_TYPE == 1:
            message = MIMEMultipart()
            message["From"] = formataddr(
                ["翔明云", sender]
            )  # 发件人 -> 【邮箱昵称<发件人邮箱>】
            message["To"] = formataddr(
                [address, address]
            )  # 收件人 ->【 收件人<邮箱> 】
            message["Subject"] = title
            # 添加邮件正文
            if msg_type == "text":
                message.attach(MIMEText(message_info, "plain", "utf-8"))
            else:
                message.attach(MIMEText(message_info, _subtype="html"))
            # 连接到SMTP服务器
            smtp_client = smtplib.SMTP(EMAIL_HOST, EMAIL_PORT)
            # 开启TLS
            smtp_client.starttls()
            # 登录到邮箱账号
            smtp_client.login(sender, pwd)
            # 发送邮件
            smtp_client.sendmail(sender, address, message.as_string())
            message = "邮箱验证码已发送！"
            LogSprint.info('\033[1;32m "{0}" \033[0m'.format(message))
            return [1, "发送邮件成功"]
        elif EMAIL_TYPE == 2:
            # 使用非本地服务器，需要建立ssl连接
            smtp_client = smtplib.SMTP_SSL(EMAIL_HOST, EMAIL_PORT)
            smtp_client.login(sender, pwd)
            if msg_type == "text":
                message = MIMEText(message_info, "plain", "utf-8")  # 发送邮件
            else:
                message = MIMEText(message_info, _subtype="html")  # 发送邮件
            message["Subject"] = Header(title, "utf-8")  # 标题
            message["From"] = formataddr(
                ["翔明云", sender]
            )  # 发件人 -> 【邮箱昵称<发件人邮箱>】
            message["To"] = formataddr(
                [address, address]
            )  # 收件人 ->【 收件人<邮箱> 】
            smtp_client.sendmail(sender, address, message.as_string())  # 发送邮件
            message = "邮箱验证码已发送！"
            LogSprint.info('\033[1;32m "{0}" \033[0m'.format(message))
            return [1, "发送邮件成功"]
        else:
            return [0, "不存在的邮件方式"]
    except Exception as e:
        LogSprint.error('\033[1;31m "{0}" \033[0m'.format(e))
        return [0, "发送邮件异常"]


def get_token(body):
    """
    获取token

    Args:
        body: 包含用户信息的字典，需要包含jwt_id、user_id和user_name字段

    Returns:
        str: 生成的JWT token字符串
    """
    now_time = datetime.datetime.now()
    time_str = datetime.datetime.strftime(now_time, "%Y-%m-%d %H:%M:%S")
    # timestamp = str(int(time.time()))
    user_uuid = body["jwt_id"]
    dic = {
        "user_id": body["user_id"],
        "user_name": body["user_name"],
        "timestamp": time_str,
        "jwt_id": user_uuid,
    }
    str = jwt.encode(dic, USER_JWT_SECRET, algorithm=USER_JWT_ALGORITHM)
    return str


def check_permission(res_body):
    """
    权限检测统一入口，根据 X-Auth-Type header 分发到不同认证流程。

    - 有 X-Auth-Type header：走服务间认证（JWT + 服务/API白名单 + DB用户验证）
    - 无 X-Auth-Type header：走前端用户认证（JWT + Redis + DB用户验证）

    Args:
        res_body: Tornado HTTPServerRequest 请求对象

    Returns:
        list: [True, data] 表示成功，[False, message] 表示失败
    """
    auth_type = res_body.headers.get("X-Auth-Type", "")
    if auth_type:
        return _check_service_permission(res_body, auth_type)
    else:
        return _check_user_permission(res_body)


def _enrich_user_info(session, user_id):
    """
    根据 user_id 查 DB 获取用户/组织/角色信息（前端认证和服务间认证共享）

    Args:
        session: 数据库会话
        user_id: 用户ID

    Returns:
        list: [True, user_info] 表示成功，[False, message] 表示失败
    """
    temp_info = (
        session.query(UsersTable)
        .filter(UsersTable.user_id == str(user_id), UsersTable.status != "deleted")
        .first()
    )
    if temp_info is None:
        return [False, "当前用户不存在"]
    elif temp_info.status == "disable":
        return [False, "当前用户不可用，请联系管理员"]

    user_info = {}
    user_info["user_name"] = temp_info.user_name
    user_info["user_id"] = temp_info.user_id
    user_info["user_email"] = temp_info.user_email

    org = (
        session.query(OrganizationsTable)
        .filter(OrganizationsTable.org_id == temp_info.org_id)
        .first()
    )
    if org:
        user_info["org_id"] = org.org_id
        user_info["org_name"] = org.org_name
        user_info["org_info"] = {"org_id": org.org_id, "org_name": org.org_name}
    else:
        user_info["org_id"] = ""
        user_info["org_name"] = ""
        user_info["org_info"] = {"org_id": "", "org_name": ""}

    roles = (
        session.query(UserRoleTable)
        .filter(UserRoleTable.user_id == temp_info.user_id)
        .all()
    )
    user_info["role_info"] = [
        {
            "id": role.id,
            "role_name": role.role_name,
            "role_identity": role.role_identity,
        }
        for role in roles
    ]

    return [True, user_info]


def _parse_request_body(res_body):
    """解析请求体，返回 data 字典"""
    if res_body.body:
        content_type = res_body.headers.get("Content-Type", "").lower()
        if "multipart/form-data" in content_type:
            return {}
        else:
            return json.loads(res_body.body)
    return {}


def _check_service_permission(res_body, auth_type):
    """
    服务间认证：服务身份校验 + API权限校验 + JWT解析(不走Redis) + DB用户验证

    Args:
        res_body: Tornado HTTPServerRequest 请求对象
        auth_type: X-Auth-Type header 的值（服务标识）

    Returns:
        list: [True, data] 表示成功，[False, message] 表示失败
    """
    session01 = DBSession()
    try:
        req_url = res_body.uri
        url_parts = req_url.split("?")[0].rstrip("/").split("/")
        # 若最后一段是路径参数（纯数字或 UUID），取倒数第二段作为 api_name
        last = url_parts[-1]
        api_name = url_parts[-2] if last.replace("-", "").isalnum() and not last.isalpha() else last

        # 1. 校验服务身份
        if auth_type not in SERVICE_ACCESS_MAP:
            return [False, "未授权的服务: {}".format(auth_type)]

        # 2. 校验 API 访问权限
        allowed_apis = SERVICE_ACCESS_MAP[auth_type]
        if api_name not in allowed_apis:
            return [False, "服务 {} 无权访问 {}".format(auth_type, api_name)]

        # 3. 获取 token 并用服务间密钥解码（依赖 exp 过期校验，不走 Redis）
        token = res_body.headers.get("token", "")
        if not token:
            return [False, "缺少token"]
        token_de = token_decrypt(
            token,
            secret=SERVICE_JWT_SECRET,
            algorithms=[SERVICE_JWT_ALGORITHM],
        )
        if token_de[0] != 1:
            return [False, token_de[1]]

        token_dict = token_de[1]
        user_id = token_dict.get("user_id", None)
        hide_user_id = token_dict.get("hide_user_id", None)


        if not user_id and not hide_user_id:
            return [False, "token中缺少user_id和hide_user_id"]

        # 4. 查 DB 验证 user 有效性
        if user_id:
            enrich_res = _enrich_user_info(session01, user_id)
            if not enrich_res[0]:
                return enrich_res
            user_info = enrich_res[1]
        else:
            user_info = {
                "user_id": "",
                "user_name": "",
                "user_email": "",
                "org_id": "",
                "org_name": "",
                "org_info": {"org_id": "", "org_name": ""},
                "role_info": [],
            }

        # 5. 查 DB 验证 hide_user 有效性（如 PuzzleVision 代理请求）
        if hide_user_id:
            hide_user = (
                session01.query(UsersTable)
                .filter(
                    UsersTable.user_id == str(hide_user_id),
                    UsersTable.status == "hide",
                )
                .first()
            )
            if hide_user:
                hide_org = (
                    session01.query(OrganizationsTable)
                    .filter(OrganizationsTable.org_id == hide_user.org_id)
                    .first()
                )
                user_info["hide_user_id"] = hide_user.user_id
                user_info["hide_user_name"] = hide_user.user_name or ""
                user_info["hide_user_email"] = hide_user.user_email or ""
                user_info["hide_org_info"] = (
                    {"org_id": hide_org.org_id, "org_name": hide_org.org_name}
                    if hide_org
                    else {"org_id": "", "org_name": ""}
                )
            else:
                if not user_id:
                    return [False, "hide_user_id对应的隐身用户不存在"]
                user_info["hide_user_id"] = ""

        # 6. 组装 res_data 并注入 res_body.body
        data = _parse_request_body(res_body)
        user_info["request_uri"] = req_url
        user_info["api_name"] = api_name
        data["res_data"] = user_info
        res_body.body = json.dumps(data)
        return [True, data]
    except Exception as e:
        LogSprint.error(
            "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
            __file__,
            traceback.extract_stack()[-1].lineno,
            str(e),
            exc_info=True,
        )
        return [False, str(e)]
    finally:
        session01.close()


def _check_user_permission(res_body):
    """
    前端用户认证：JWT + Redis会话验证 + DB用户验证（原有逻辑）

    Args:
        res_body: Tornado HTTPServerRequest 请求对象

    Returns:
        list: [True, data] 表示成功，[False, message] 表示失败
    """
    session01 = DBSession()
    try:
        refresh_token = 1
        req_url = res_body.uri
        api_name = req_url.split("/")[-1]
        if req_url in NOT_REFRESH_TOKEN:
            refresh_token = 0
        token = res_body.headers["token"]
        token_auth_res = token_auth(token, refresh_token)

        if token_auth_res[0] == 0:
            return [False, token_auth_res[1]]

        user_info = token_auth_res[1]

        # 查 DB 验证用户有效性
        enrich_res = _enrich_user_info(session01, user_info["user_id"])
        if not enrich_res[0]:
            return enrich_res

        enriched = enrich_res[1]

        # 处理隐身用户
        hide_user_id = user_info.get("hide_user_id", "")
        if hide_user_id:
            hide_user = (
                session01.query(UsersTable)
                .filter(
                    UsersTable.user_id == str(hide_user_id),
                    UsersTable.status == "hide",
                )
                .first()
            )
            if hide_user:
                hide_org = (
                    session01.query(OrganizationsTable)
                    .filter(OrganizationsTable.org_id == hide_user.org_id)
                    .first()
                )
                enriched["hide_user_id"] = hide_user.user_id
                enriched["hide_user_name"] = hide_user.user_name or ""
                enriched["hide_user_email"] = hide_user.user_email or ""
                enriched["hide_org_info"] = (
                    {"org_id": hide_org.org_id, "org_name": hide_org.org_name}
                    if hide_org
                    else {"org_id": "", "org_name": ""}
                )
            else:
                enriched["hide_user_id"] = ""

        # 组装 res_data 并注入 res_body.body
        data = _parse_request_body(res_body)
        enriched["request_uri"] = req_url
        enriched["api_name"] = api_name
        data["res_data"] = enriched
        res_body.body = json.dumps(data)
        return [True, data]
    except Exception as e:
        LogSprint.error(
            "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
            __file__,
            traceback.extract_stack()[-1].lineno,
            str(e),
            exc_info=True,
        )
        return [False, str(e)]
    finally:
        session01.close()


def token_auth(token, change_token=1):
    """
    token认证

    Args:
        token: 要认证的token
        change_token: 是否更新token过期时间，默认1（更新）

    Returns:
        list: 认证结果，[1, token_dict]表示成功，[0, message]表示失败
    """
    redis_con = redis_connection_method()
    try:
        token_de = token_decrypt(token)  # token解密
        if token_de[0] == 1:  # 解码成功
            token_dict = token_de[1]
            if ALLOW_MULTIPLE_LOGIN:
                token_key = token_dict["jwt_id"] + "_token"
            else:
                token_key = token_dict["user_id"] + "_token"
            n_token = redis_con.get(token_key)
            if n_token and str(n_token, "utf-8") == token:
                if change_token:
                    redis_con.setex(
                        token_key, TOKEN_EXPIRE, token
                    )  # 将用户token值更新到redis 缓存中，会话时间10分钟，用使用时会更新；
                return [1, token_dict]
            else:
                message = "登录信息过期，请重新登录"
                LogSprint.info('\033[1;31m "{0}" \033[0m'.format(message))
                return [0, message]
        else:
            return [0, token_de[1]]
    except Exception as e:
        LogSprint.error(
            "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
            __file__,
            traceback.extract_stack()[-1].lineno,
            str(e),
            exc_info=True,
        )
        return [0, "认证异常"]


def token_decrypt(token, secret=None, algorithms=None):
    """
    token解析（jwt token获取信息）

    Args:
        token: 要解析的token
        secret: JWT密钥，默认使用 USER_JWT_SECRET
        algorithms: JWT算法列表，默认使用 [USER_JWT_ALGORITHM]

    Returns:
        list: 解析结果，[1, result]表示成功，[0, message]表示失败
    """
    if secret is None:
        secret = USER_JWT_SECRET
    if algorithms is None:
        algorithms = [USER_JWT_ALGORITHM]
    try:
        if not token or not isinstance(token, str) or token.count(".") != 2:
            LogSprint.warning("收到无效token格式: %s", repr(token)[:50])
            return [0, "token错误，请重新登录"]
        result = jwt.decode(token, secret, algorithms=algorithms)
        return [1, result]
    except jwt.ExpiredSignatureError:
        LogSprint.warning("token已过期")
        return [0, "token已过期，请重新获取"]
    except Exception as e:
        LogSprint.error(
            "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
            __file__,
            traceback.extract_stack()[-1].lineno,
            str(e),
            exc_info=True,
        )
        return [0, "token错误，请重新登录"]


def get_ak_table(user_id):
    """
    根据ID生成表结构

    Args:
        user_id: 用户ID

    Returns:
        Table: 生成的表结构对象
    """
    try:
        table_name = f"ak_{user_id}"
        return Table(
            table_name,
            metadata,
            Column("id", Integer, primary_key=True, autoincrement=True),
            Column("api_key_id", Integer),
            Column("request_method", String(255)),
            Column("request_params", Text),
            Column("service_id", Integer),
            Column("service_tool_id", Integer),
            Column("response_code", String(255)),
            Column("request_time", String(255)),
            Column("error_type", String(255)),
            Column("response_msec", Integer),
            extend_existing=True,
        )
    except Exception as e:
        LogSprint.error('\033[1;31m "{0}" \033[0m'.format(e))
        return None


def create_table_if_not_exists(user_id):
    """
    检查表是否存在，不存在则创建

    Args:
        user_id: 用户ID

    Returns:
        int: 1表示创建成功或表已存在，0表示创建失败
    """
    session01 = AK_DBSession()
    try:
        table_name = f"ak_{user_id}"
        inspector = inspect(ak_engine)
        if not inspector.has_table(table_name):
            table = get_ak_table(user_id)
            if table is None:
                LogSprint.error('\033[1;31m "{0}" \033[0m'.format("获取表结构失败"))
                return 0
            # 创建表
            table.create(bind=ak_engine)
            LogSprint.info(f"表 {table_name} 创建成功")
            return 1
        else:
            return 1
    except Exception as e:
        LogSprint.error('\033[1;31m "{0}" \033[0m'.format(e))
        session01.close()
        return 0
    finally:
        session01.close()


def create_org(status, data):
    """
    创建组织

    Args:
        status: 审批状态，True表示通过，False表示不通过
        data: 组织创建数据，包含user_id等字段

    Returns:
        bool: 操作结果，True 创建成功  False 创建失败
    """
    session01 = DBSession()
    try:
        org_id = generate_ulid()
        user_id = data["user_id"]
        # 去统一认证平台修改用户状态，没审批之前状态为deleted
        url = AUTH_URL + "/AuthCenter/RegisterUser"
        # res_data = {"user_id": user_id, "type": "status"}
        if status == True:  # 审批通过
            # res_data["status"] = "enable"
            user = session01.query(UsersTable).filter(
                    UsersTable.user_id == user_id
                ).first()
            res_data = {"user_name": user.user_name, "phone": "", "user_email": user.user_email, "password": user.password, "status": "enable"}
            response = request_auth(url, res_data)
            if response["status"] == 200:
                # 修改用户状态为enable
                session01.query(UsersTable).filter(
                    UsersTable.user_id == user_id
                ).update({"status": "enable", "org_id": org_id})
                org_authorization_code = generate_ulid()
                # 将用户与角色绑定
                session01.add(
                    UserRoleTable(
                        user_id=user_id,
                        role_identity="org_admin",
                        role_name="组织管理员",
                        org_id=org_id,
                    )
                )
                # 添加组织
                session01.add(
                    OrganizationsTable(
                        org_id=org_id,
                        org_name=data["org_name"],
                        status="enable",
                        create_by=user_id,
                        authorization_code=org_authorization_code,
                    )
                )
                session01.commit()
                # 创建用户分表
                create_table_if_not_exists(user_id)
                return True
            else:
                return False
        else:
            # 不通过删除用户信息
            res_data["status"] = "deleted"
            response = request_auth(url, res_data)
            if response["status"] == 200:
                session01.query(UsersTable).filter(
                    UsersTable.user_id == user_id
                ).delete()
                session01.commit()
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
    finally:
        session01.close()


def request_auth(url, data):
    """
    请求统一登录认证服务
    :param url:
    :param data:
    :return:
    """
    param = create_sign(data)
    send_data = json.dumps(param)
    headers = {"Content-Type": "application/json"}
    response = requests.request("POST", url, headers=headers, data=send_data)
    response_json = response.json()
    print(response_json)
    return response_json


def add_hide_user(user_id, user_email):
    """
    创建隐藏用户

    :param data:
    user_id
    user_email
    :return:
    """
    session01 = DBSession()
    try:
        user_id = user_id
        user_email = user_email
        org = (
            session01.query(OrganizationsTable)
            .filter(OrganizationsTable.org_name == "PV-org")
            .first()
        )
        org_id = org.org_id if org else "01kd4cedzx2sjmt42c4jsc1jet11"
        user = session01.query(UsersTable).filter(UsersTable.user_id == user_id).first()
        if not user:
            session01.add(
                UsersTable(
                    user_id=user_id,
                    user_email=user_email,
                    org_id=org_id,
                    status="hide",
                )
            )
            create_table_if_not_exists(user_id)
            session01.commit()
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
