import traceback
import requests
import json
import _thread
from project_services.mcp_module.models import McpServiceTable, McpToolsTable
from project_services.public_module.pg_connection import DBSession
from project_services.system_config_module.os_logs import LogSprint


def ping_mcp_ser(secret_encrypted, credential_type, service_url):  # 注册服务时判断服务是否正常
    try:
        secret_encrypted = credential_type + " " + secret_encrypted
        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json, text/event-stream',
            'Authorization': secret_encrypted,
        }
        params = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "ping",
        }
        response = requests.request("POST", service_url, headers=headers, data=json.dumps(params))
        if response.status_code == 200:
            return True
        else:
            return False

    except Exception as e:
        LogSprint.error("\033[1;31m 在%s的第%d行发生错误: %s \033[0m", __file__,
                         traceback.extract_stack()[-1].lineno, str(e), exc_info=True)
        return False


def ping_mcp_service(body):  # 页面ping 并获取工具
    try:
        service_id = body.get("service_id", "")
        secret_encrypted = body.get("secret_encrypted", "")
        credential_type = body.get("credential_type", "")
        service_url = body["service_url"]
        secret_encrypted = credential_type + " " + secret_encrypted
        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json, text/event-stream',
            'Authorization': secret_encrypted,
        }
        params = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "ping",
        }
        response = requests.request("POST", service_url, headers=headers, data=json.dumps(params))
        # print(response.status_code, response.text)
        if response.status_code == 200:
            data = {
                "service_id": service_id
            }
            _thread.start_new_thread(get_mcp_tools, (data,))
            return True
        else:
            return False
    except Exception as e:
        LogSprint.error("\033[1;31m 在%s的第%d行发生错误: %s \033[0m", __file__,
                        traceback.extract_stack()[-1].lineno, str(e), exc_info=True)
        return False


def get_mcp_tools(body):
    session01 = DBSession()
    try:
        service_id = body.get("service_id", "")
        if not service_id:
            return False
        _info = session01.query(McpServiceTable).filter(McpServiceTable.service_id == service_id).first()
        # if _info and _info.status == "RUNNING":
        if _info:
            # 重新添加工具
            secret_encrypted = _info.secret_encrypted
            credential_type = _info.credential_type
            service_url = _info.service_url
            secret_encrypted = credential_type + " " + secret_encrypted
            headers = {
                'Content-Type': 'application/json',
                'Accept': 'application/json, text/event-stream',
                'Authorization': secret_encrypted,
            }
            params = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/list"
            }
            response = requests.request("POST", service_url, headers=headers, data=json.dumps(params))
            if response.status_code == 200:
                data = json.loads(response.text)
                # lines = response.text.strip().split('\n')
                # json_line = None
                # for line in lines:
                #     if line.startswith('data:'):
                #         json_line = line.replace('data:', '').strip()
                # data = json.loads(json_line.encode('latin-1').decode('utf-8'))
            else:
                return False
            temp02 = session01.query(McpToolsTable).filter(McpToolsTable.service_id == service_id)
            if temp02.count():
                for item in data["result"]["tools"]:
                    temp02.update({
                        "tool_name": item["name"],
                        "tool_desc": item["description"],
                        "input_schema": json.dumps(item.get("inputSchema", {})),
                        "output_schema": json.dumps(item.get("outputSchema", {}))
                        })
                    session01.commit()
                LogSprint.info("\033[1;32m %s \033[0m", "MCP服务已更新工具")
                return True
            else:  # 新添加工具
                _list = []
                for item in data["result"]["tools"]:
                    _list.append(McpToolsTable(
                        service_id=service_id,
                        tool_name=item["name"],
                        tool_desc=item["description"],
                        input_schema=json.dumps(item.get("inputSchema", {})),
                        output_schema=json.dumps(item.get("outputSchema", {}))
                    ))
                session01.add_all(_list)
                session01.commit()
                LogSprint.info("\033[1;32m %s \033[0m", "MCP服务添加工具成功")
                return True
        else:
            LogSprint.info("MCP服务不存在")
            return False
    except Exception as e:
        LogSprint.error("\033[1;31m An error occurred in %s at line %d: %s\033[0m", __file__,
                        traceback.extract_stack()[-1].lineno, str(e), exc_info=True)
        return False
    finally:
        session01.close()
