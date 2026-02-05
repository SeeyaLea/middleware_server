from sqlalchemy import Column,  Integer,  String, Text
from sqlalchemy.ext.declarative import declarative_base

from project_services.public_module.pg_connection import my_engine

Base = declarative_base()
metadata = Base.metadata


class MsgTable(Base):
    __tablename__ = 'msg_table'

    id = Column(Integer, primary_key=True, comment='表自增id', autoincrement=True)
    title = Column(String(255), comment='标题')
    content = Column(Text, comment='内容')
    user_id = Column(String(255), comment='用户id')
    create_date = Column(String(255), comment='时间')
    status = Column(String(255), comment='状态')


metadata = Base.metadata.create_all(my_engine)  # 将模型映射到数据库中