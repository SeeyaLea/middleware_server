import traceback
import json
import asyncio
import threading
from typing import Optional

import httpx
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.client.sse import sse_client

from project_services.models.service import ServiceTable, McpToolsTable
from project_services.database.pg_connection import DBSession
from project_services.services.os_logs import LogSprint


class MCPClient:
    """MCP 客户端，用于与 MCP 服务进行通信"""

    def __init__(
        self,
        service_url: str,
        secret_encrypted: str = "",
        credential_type: str = "",
        transport_type: str = "streamable-http",
        timeout: float = 30.0,
    ):
        self.service_url = service_url
        self.secret_encrypted = secret_encrypted
        self.credential_type = credential_type
        self.transport_type = transport_type
        self.timeout = timeout
        self.session: Optional[ClientSession] = None

    def _get_auth_headers(self) -> dict:
        """获取认证头"""
        headers = {}
        if self.secret_encrypted:
            auth_value = (
                f"{self.credential_type} {self.secret_encrypted}"
                if self.credential_type
                else self.secret_encrypted
            )
            headers["Authorization"] = auth_value
        return headers

    async def _ping_async(self) -> bool:
        """异步 ping MCP 服务"""
        try:
            headers = self._get_auth_headers()

            if self.transport_type == "sse":
                async with sse_client(
                    url=self.service_url,
                    headers=headers,
                    timeout=self.timeout,
                ) as (read_stream, write_stream):
                    async with ClientSession(read_stream, write_stream) as session:
                        await session.initialize()
                        await session.send_ping()
                        return True
            else:
                # streamable-http transport
                async with httpx.AsyncClient(
                    headers=headers,
                    timeout=self.timeout,
                    follow_redirects=True,
                ) as http_client:
                    async with streamable_http_client(
                        url=self.service_url,
                        http_client=http_client,
                    ) as (read_stream, write_stream, _):
                        async with ClientSession(read_stream, write_stream) as session:
                            await session.initialize()
                            await session.send_ping()
                            return True

        except Exception as e:
            LogSprint.error(
                "\033[1;31m MCP ping error: %s \033[0m",
                str(e),
                exc_info=True,
            )
            return False

    async def _list_tools_async(self) -> Optional[list]:
        """异步获取 MCP 服务的工具列表"""
        try:
            headers = self._get_auth_headers()

            if self.transport_type == "sse":
                async with sse_client(
                    url=self.service_url,
                    headers=headers,
                    timeout=self.timeout,
                ) as (read_stream, write_stream):
                    async with ClientSession(read_stream, write_stream) as session:
                        await session.initialize()
                        result = await session.list_tools()
                        if hasattr(result, "tools"):
                            return result.tools
                        return []
            else:
                # streamable-http transport
                async with httpx.AsyncClient(
                    headers=headers,
                    timeout=self.timeout,
                    follow_redirects=True,
                ) as http_client:
                    async with streamable_http_client(
                        url=self.service_url,
                        http_client=http_client,
                    ) as (read_stream, write_stream, _):
                        async with ClientSession(read_stream, write_stream) as session:
                            await session.initialize()
                            result = await session.list_tools()

                            if hasattr(result, "tools"):
                                LogSprint.info(f"Get MCP Tools: {result.tools}")
                                return result.tools
                            return []

        except Exception as e:
            LogSprint.error(
                "\033[1;31m MCP list_tools error: %s \033[0m",
                str(e),
                exc_info=True,
            )
            return None

    def ping(self) -> bool:
        """同步 ping MCP 服务（供外部调用）"""
        try:
            return asyncio.run(self._ping_async())
        except Exception as e:
            LogSprint.error(
                "\033[1;31m MCP ping sync error: %s \033[0m",
                str(e),
                exc_info=True,
            )
            return False

    def list_tools(self) -> Optional[list]:
        """同步获取工具列表（供外部调用）"""
        try:
            return asyncio.run(self._list_tools_async())
        except Exception as e:
            LogSprint.error(
                "\033[1;31m MCP list_tools sync error: %s \033[0m",
                str(e),
                exc_info=True,
            )
            return None


def ping_mcp_ser(
    secret_encrypted, credential_type, service_url
):  # 注册服务时判断服务是否正常
    """使用 MCP SDK 进行 ping 检测"""
    try:
        client = MCPClient(
            service_url=service_url,
            secret_encrypted=secret_encrypted,
            credential_type=credential_type,
        )
        return client.ping()

    except Exception as e:
        LogSprint.error(
            "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
            __file__,
            traceback.extract_stack()[-1].lineno,
            str(e),
            exc_info=True,
        )
        return False


def ping_mcp_service(body):  # 页面ping 并获取工具
    """页面 ping 并异步获取工具"""
    try:
        service_id = body.get("service_id", "")
        secret_encrypted = body.get("secret_encrypted", "")
        credential_type = body.get("credential_type", "")
        service_url = body["service_url"]

        client = MCPClient(
            service_url=service_url,
            secret_encrypted=secret_encrypted,
            credential_type=credential_type,
        )

        if client.ping():
            data = {"service_id": service_id}
            # 使用 threading 替代 _thread，更安全
            thread = threading.Thread(target=get_mcp_tools, args=(data,))
            thread.daemon = True
            thread.start()
            return True
        else:
            return False

    except Exception as e:
        LogSprint.error(
            "\033[1;31m 在%s的第%d行发生错误: %s \033[0m",
            __file__,
            traceback.extract_stack()[-1].lineno,
            str(e),
            exc_info=True,
        )
        return False


def get_mcp_tools(body):
    """获取 MCP 服务的工具列表并保存到数据库"""
    session01 = DBSession()
    try:
        service_id = body.get("service_id", "")
        if not service_id:
            return False

        _info = (
            session01.query(ServiceTable)
            .filter(ServiceTable.service_id == service_id)
            .first()
        )

        if _info:
            # 使用 MCP SDK 获取工具列表
            client = MCPClient(
                service_url=_info.service_url,
                secret_encrypted=_info.secret_encrypted,
                credential_type=_info.credential_type,
            )

            tools = client.list_tools()
            if tools is None:
                return False

            # 先删除旧工具，再添加新工具（避免更新逻辑的问题）
            session01.query(McpToolsTable).filter(
                McpToolsTable.service_id == service_id
            ).delete()
            session01.commit()

            # 添加新工具
            _list = []
            for tool in tools:
                # 从 Tool 对象中提取属性
                tool_name = tool.name if hasattr(tool, "name") else str(tool)
                tool_desc = tool.description if hasattr(tool, "description") else ""
                input_schema = (
                    json.dumps(tool.inputSchema)
                    if hasattr(tool, "inputSchema") and tool.inputSchema
                    else "{}"
                )
                # MCP SDK 的 Tool 对象可能没有 outputSchema
                output_schema = (
                    json.dumps(tool.outputSchema)
                    if hasattr(tool, "outputSchema") and tool.outputSchema
                    else "{}"
                )

                _list.append(
                    McpToolsTable(
                        service_id=service_id,
                        tool_name=tool_name,
                        tool_desc=tool_desc,
                        input_schema=input_schema,
                        output_schema=output_schema,
                    )
                )

            if _list:
                session01.add_all(_list)
                session01.commit()
                LogSprint.info("\033[1;32m %s \033[0m", "MCP服务工具同步成功")

            return True
        else:
            LogSprint.info("MCP服务不存在")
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
