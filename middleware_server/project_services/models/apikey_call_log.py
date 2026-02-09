"""
API Key 调用日志模型
根据 api_key 动态生成表，每个 api_key 对应一张独立的日志表
"""

from sqlalchemy import Column, Integer, String, Text, Float, inspect
from sqlalchemy.ext.declarative import declarative_base

from project_services.database.pg_connection import ak_engine, AK_DBSession

Base = declarative_base()


def get_apikey_call_log_model(api_key: str):
    """
    根据 api_key 动态生成对应的日志表模型

    Args:
        api_key: API密钥，用于生成唯一的表名

    Returns:
        动态生成的 ORM 模型类
    """
    # 动态创建模型类
    class ApiKeyCallLog(Base):
        __tablename__ = api_key
        __table_args__ = {"extend_existing": True}

        id = Column(
            Integer,
            primary_key=True,
            comment="表自增id",
            autoincrement=True
        )
        api_key_id = Column(
            Integer,
            comment="关联的 api_key 表主键ID"
        )
        request_method = Column(
            String(50),
            comment="请求方法，如 GET、POST、PUT、DELETE 等"
        )
        request_params = Column(
            Text,
            comment="请求参数，JSON格式存储"
        )
        service_id = Column(
            Integer,
            comment="服务ID"
        )
        service_tool_id = Column(
            Integer,
            comment="服务工具ID"
        )
        response_code = Column(
            Integer,
            comment="响应状态码"
        )
        request_time = Column(
            String(50),
            comment="请求时间，格式: YYYY-MM-DD HH:MM:SS"
        )
        request_msec = Column(
            Float,
            comment="请求耗时，单位毫秒"
        )
        error_type = Column(
            String(255),
            comment="错误类型，成功时为空"
        )

    return ApiKeyCallLog


def create_apikey_call_log_table(api_key: str):
    """
    根据 api_key 创建对应的日志表（如果不存在）

    Args:
        api_key: API密钥

    Returns:
        动态生成的 ORM 模型类
    """
    model = get_apikey_call_log_model(api_key)

    # 检查表是否已存在
    inspector = inspect(ak_engine)
    if model.__tablename__ not in inspector.get_table_names():
        # 创建表
        model.__table__.create(ak_engine)

    return model


def drop_apikey_call_log_table(api_key: str):
    """
    删除指定 api_key 对应的日志表

    Args:
        api_key: API密钥
    """
    model = get_apikey_call_log_model(api_key)

    # 检查表是否存在
    inspector = inspect(ak_engine)
    if model.__tablename__ in inspector.get_table_names():
        # 删除表
        model.__table__.drop(ak_engine)


def insert_call_log(api_key: str, log_data: dict):
    """
    插入一条调用日志记录

    Args:
        api_key: API密钥
        log_data: 日志数据字典，包含以下字段:
            - api_key_id: int
            - request_method: str
            - request_params: str (JSON格式)
            - service_id: int
            - service_tool_id: int
            - response_code: int
            - request_time: str
            - request_msec: float
            - error_type: str (可选)

    Returns:
        插入的记录ID
    """
    model = create_apikey_call_log_table(api_key)

    session = AK_DBSession()
    try:
        log_record = model(
            api_key_id=log_data.get("api_key_id"),
            request_method=log_data.get("request_method"),
            request_params=log_data.get("request_params"),
            service_id=log_data.get("service_id"),
            service_tool_id=log_data.get("service_tool_id"),
            response_code=log_data.get("response_code"),
            request_time=log_data.get("request_time"),
            request_msec=log_data.get("request_msec"),
            error_type=log_data.get("error_type")
        )
        session.add(log_record)
        session.commit()
        return log_record.id
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()
