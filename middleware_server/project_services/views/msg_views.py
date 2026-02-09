#!/usr/bin python
# -*- coding:utf-8-*-
"""

author: the Dawn

date: 2025/12/09

消息视图模块

提供消息相关的视图功能，主要包括：
1. 获取用户未读消息数量
2. 查询用户消息列表，支持分页和条件过滤
3. 标记用户所有消息为已读
4. 标记用户指定消息为已读
5. 删除用户指定消息
6. 删除用户所有消息

"""

import traceback
from project_services.models.msg import MsgTable
from project_services.database.pg_connection import DBSession
from project_services.utils.public_tools import (
    RE_EXCEPT,
    RE_SUCCESS,
    result_json,
)
from project_services.services.os_logs import LogSprint


class MessageViews(object):
    def __init__(self):
        """
        初始化MessageViews实例

        创建数据库会话对象，用于后续的数据库操作

        Args:
            无

        Returns:
            无
        """
        self.session01 = DBSession()

    def msg_nums(self, body):
        """
        获取用户未读消息数量

        查询指定用户的未读消息数量

        Args:
            body: 包含请求信息的字典
                - res_data: 响应数据
                    - user_id: 用户ID

        Returns:
            dict: 包含未读消息数量的JSON响应
                - code: 响应代码
                - message: 响应消息
                - data: 未读消息数量
        """
        try:
            user_id = body["res_data"]["user_id"]
            msg_nums = (
                self.session01.query(MsgTable)
                .filter(MsgTable.user_id == user_id)
                .filter(MsgTable.status == "unread")
                .count()
            )
            return result_json(RE_SUCCESS, "获取消息数量成功", msg_nums)
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "获取异常")
        finally:
            self.session01.close()

    def msg_list(self, body):
        """
        获取用户消息列表

        根据用户ID、消息标题、消息状态等条件查询消息列表，并支持分页

        Args:
            body: 包含请求信息的字典
                - res_data: 响应数据
                    - user_id: 用户ID
                - title: 消息标题关键词，可选
                - status: 消息状态，可选（unread/read）
                - page: 页码，默认1
                - page_size: 每页大小，默认100

        Returns:
            dict: 包含消息列表的JSON响应
                - code: 响应代码
                - message: 响应消息
                - data: 消息列表数据
                    - page: 当前页码
                    - page_size: 每页大小
                    - total: 总记录数
                    - records: 消息记录列表
        """
        try:
            user_id = body["res_data"]["user_id"]
            title = body.get("title", "")
            status = body.get("status", "")
            page = body.get("page", 1)
            page_size = body.get("page_size", 100)
            page_num = (page - 1) * page_size
            query = (
                self.session01.query(MsgTable)
                .filter(MsgTable.user_id == user_id)
                .filter(MsgTable.title.like("%" + title + "%"))
            )
            if status != "":
                query = query.filter(MsgTable.status == status)
            query = query.order_by(MsgTable.id.desc())
            temp_list = query.offset(page_num).limit(page_size).all()
            total = query.count()
            msg_list = []
            for item in temp_list:
                msg = item.__dict__
                msg.pop("_sa_instance_state")
                msg_list.append(msg)
            data = {
                "page": page,
                "page_size": page_size,
                "total": total,
                "records": msg_list,
            }
            return result_json(RE_SUCCESS, "查询消息列表成功", data)
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "查询异常")
        finally:
            self.session01.close()

    def read_all_msg(self, body):
        """
        标记用户所有消息为已读

        将指定用户的所有消息状态更新为已读

        Args:
            body: 包含请求信息的字典
                - res_data: 响应数据
                    - user_id: 用户ID

        Returns:
            dict: 包含操作结果的JSON响应
                - code: 响应代码
                - message: 响应消息
        """
        try:
            user_id = body["res_data"]["user_id"]
            self.session01.query(MsgTable).filter(MsgTable.user_id == user_id).update(
                {"status": "read"}
            )
            self.session01.commit()
            return result_json(RE_SUCCESS, "成功")
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "异常")
        finally:
            self.session01.close()

    def read_msg(self, body):
        """
        标记用户指定消息为已读

        将指定用户的指定消息列表状态更新为已读

        Args:
            body: 包含请求信息的字典
                - res_data: 响应数据
                    - user_id: 用户ID
                - msg_list: 要标记为已读的消息ID列表

        Returns:
            dict: 包含操作结果的JSON响应
                - code: 响应代码
                - message: 响应消息
        """
        try:
            user_id = body["res_data"]["user_id"]
            msg_list = body.get("msg_list", [])
            self.session01.query(MsgTable).filter(MsgTable.user_id == user_id).filter(
                MsgTable.id.in_(msg_list)
            ).update({"status": "read"})
            self.session01.commit()
            return result_json(RE_SUCCESS, "成功")
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "异常")
        finally:
            self.session01.close()

    def delete_msg(self, body):
        """
        删除用户指定消息

        删除指定用户的指定消息列表

        Args:
            body: 包含请求信息的字典
                - res_data: 响应数据
                    - user_id: 用户ID
                - msg_list: 要删除的消息ID列表

        Returns:
            dict: 包含操作结果的JSON响应
                - code: 响应代码
                - message: 响应消息
        """
        try:
            user_id = body["res_data"]["user_id"]
            msg_list = body.get("msg_list", [])
            self.session01.query(MsgTable).filter(MsgTable.user_id == user_id).filter(
                MsgTable.id.in_(msg_list)
            ).delete()
            self.session01.commit()
            return result_json(RE_SUCCESS, "删除成功")
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "删除异常")
        finally:
            self.session01.close()

    def delete_all_msg(self, body):
        """
        删除用户所有消息

        删除指定用户的所有消息

        Args:
            body: 包含请求信息的字典
                - res_data: 响应数据
                    - user_id: 用户ID

        Returns:
            dict: 包含操作结果的JSON响应
                - code: 响应代码
                - message: 响应消息
        """
        try:
            user_id = body["res_data"]["user_id"]
            self.session01.query(MsgTable).filter(MsgTable.user_id == user_id).delete()
            self.session01.commit()
            return result_json(RE_SUCCESS, "删除成功")
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "删除异常")
        finally:
            self.session01.close()
