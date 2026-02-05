"""
author:WuZhengJin
date:2025/11/19
"""
from sqlalchemy import Column,  Integer,  String, Text
from sqlalchemy.ext.declarative import declarative_base

from project_services.public_module.pg_connection import my_engine

Base = declarative_base()
metadata = Base.metadata

class UserApiCallLogsTable(Base):
    __tablename__ = 'user_api_call_logs_table'
    id = Column(Integer, primary_key=True, autoincrement= True, comment='表自增id')
    user_id = Column(String(255), comment='用户id')
    mcp_id = Column(Integer, comment='mcp id')
    api_key_id = Column(Integer, comment='api_key_id')
    num = Column(Integer, comment='调用次数')
    failed_num = Column(Integer, comment='失败次数')
    create_date = Column(String(255), comment='调用时间')


class ResponseTimeLogsTable(Base):
    __tablename__ = 'response_time_logs_table'
    id = Column(Integer, primary_key=True, autoincrement= True, comment='表自增id')
    under_100 = Column(Integer, comment='<100ms')
    from_100_to_200 = Column(Integer, comment='100-200ms')
    from_200_to_500 = Column(Integer, comment='200-500ms')
    from_500_to_1000 = Column(Integer, comment='500-1000ms')
    over_1000 = Column(Integer, comment='>1000ms')
    total_num = Column(Integer, comment='总次数')

metadata = Base.metadata.create_all(my_engine)  # 将模型映射到数据库中