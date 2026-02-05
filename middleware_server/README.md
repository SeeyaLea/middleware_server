#系统说明

## 版本 v0.1
MCP Middleware
主要功能：MCP 服务的统一网关、管理和监控。
开始时间 2025年7月
仓库地址

---
###表结构
用户表
- user_id
- username
- password
- email
- phone
- user_type(1超管、2子管、3普通用户)
- company_id
- status
- create_time
- update_time
- description


角色表
- role_id
- role_name
- parent_id
- status
- description
- create_time
- update_time

菜单信息表
- menu_id
- menu_name
- parent_id

权限策略表
用户-角色绑定表
菜单-权限策略绑定表
日志表


## 版本 v0.2
Omni Middleware
**Features**
* 集成 UnPuzzle 训练模型的部署
* 集成 vLLM 的统一网关、管理和监控
开始时间：2026.2.5
