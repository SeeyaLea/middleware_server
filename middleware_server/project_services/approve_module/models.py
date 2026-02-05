from sqlalchemy import Column,  Integer,  String, Text
from sqlalchemy.ext.declarative import declarative_base

from project_services.public_module.pg_connection import my_engine

Base = declarative_base()
metadata = Base.metadata


class ApprovalTable(Base):
    __tablename__ = 'approval_table'

    id = Column(Integer, primary_key=True, comment='表自增id', autoincrement=True)
    submitted_by = Column(String(255), comment='')
    org_id = Column(String(255), comment='')
    submitted_date = Column(String(255), comment='')
    status = Column(String(255), comment='')
    reviewed_by = Column(String(255), comment='')
    reviewed_date = Column(String(255), comment='')
    reason = Column(Text, comment='')
    req_type = Column(String(255), comment='')
    content = Column(Text, comment='')
    params = Column(Text, comment='')


metadata = Base.metadata.create_all(my_engine)  # 将模型映射到数据库中