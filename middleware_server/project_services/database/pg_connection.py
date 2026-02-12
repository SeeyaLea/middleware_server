"""
author:jiaodc
date:2025/7/29
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from contextlib import contextmanager
from urllib.parse import quote_plus as urlquote

from project_services import config


# 初始化数据库连接:
my_con_info = (
    f"postgresql://{config.MYDB_USER}:{urlquote(config.MYDB_PASSWD)}@"
    f"{config.MYDB_ADRESS}:{config.MYDB_PORT}/{config.MYDB_NAME}"
)
my_engine = create_engine(
    url=my_con_info,
    echo=False,
    max_overflow=120,
    pool_size=100,
    pool_recycle=120,
    echo_pool=False,
    pool_pre_ping=True,
    pool_timeout=60,
)
DBSession = sessionmaker(bind=my_engine)  # 创建DBSession类型,使用工厂模式


# 分表数据库连接:
ak_con_info = (
    f"postgresql://{config.AK_USER}:{urlquote(config.AK_PASSWD)}@"
    f"{config.AK_ADRESS}:{config.AK_PORT}/{config.AK_NAME}"
)
ak_engine = create_engine(
    url=ak_con_info,
    echo=False,
    max_overflow=120,
    pool_size=100,
    pool_recycle=120,
    echo_pool=False,
    pool_pre_ping=True,
    pool_timeout=60,
)
AK_DBSession = sessionmaker(bind=ak_engine)  # 创建DBSession类型,使用工厂模式


@contextmanager
def get_db_session():
    """创建主业务数据库连接会话"""
    session = DBSession()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()


@contextmanager
def get_ak_db_session():
    """创建分表数据库连接会话"""
    session = AK_DBSession()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()


# pool_size: 连接池大小；22
# pool_recycle:连接回收时间，这个值必须要比数据库自身配置的interactive_timeout值小；
# pool_pre_ping:预检测池中连接是否有效，并替换无效连接；
# pool_use_lifo：使用后进先出的方式获取连接，允许多余连接保持空闲；
# echo_pool：会打印输出连接池的异常信息，帮助排查问题；
# max_overflow： 最大允许溢出连接池大小的连接数量。

# pool_pre_ping=True 断开连接-悲观处理方法，主动ping一下
# pool_class=QueuePool,


# Base = declarative_base()  # 创建对象的基类


# def init_table():
#     """创建所有定义的表到数据库中"""
#     Base.metadata.create_all(my_engine)
#     Base.metadata.create(my_engine)
#
#
# def drop_table():
#     """从数据库中删除所有定义的表"""
#     Base.metadata.drop_all(my_engine)
