from sqlalchemy import Column,  Integer,  String, Text
from sqlalchemy.ext.declarative import declarative_base

from project_services.public_module.pg_connection import my_engine

Base = declarative_base()
metadata = Base.metadata


class ApiKeysTable(Base):
    __tablename__ = 'api_keys_table'

    api_key_id = Column(Integer, primary_key=True, comment='表自增id', autoincrement=True)
    user_id = Column(String(255), comment='')
    name = Column(String(255), comment='')
    key_hash = Column(String(255), comment='')
    masked_key = Column(String(255), comment='')
    status = Column(String(255), comment='')
    rate_limit = Column(Integer, comment='')
    create_date = Column(String(255), comment='')
    update_date = Column(String(255), comment='')



metadata = Base.metadata.create_all(my_engine)  # 将模型映射到数据库中