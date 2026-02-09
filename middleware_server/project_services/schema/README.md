# Schema 模块说明

本模块包含使用 Pydantic 进行请求参数验证的 Schema 模型。

## service_view.py

### ServiceMarketListRequest

用于验证服务市场列表接口的请求参数。

#### 使用示例

```python
from project_services.schema.service_view import ServiceMarketListRequest

# 正确的请求示例
valid_request = {
    "page": 1,
    "page_size": 20,
    "indexs": {
        "search": "测试服务",
        "role": "org_admin",
        "status": "all",
        "visibility": "all"
    },
    "res_data": {  # 由 token_auth 装饰器注入
        "user_id": "user123",
        "org_info": {
            "org_id": "org123",
            "org_name": "测试组织"
        }
    }
}

try:
    request = ServiceMarketListRequest(**valid_request)
    print(f"验证成功: page={request.page}, page_size={request.page_size}")
    print(f"搜索关键词: {request.indexs.search}")
    print(f"角色: {request.indexs.role}")
except Exception as e:
    print(f"验证失败: {e}")
```

#### 参数说明

**顶层参数：**
- `page` (int, optional): 页码，默认为1，必须 >= 1
- `page_size` (int, optional): 每页条数，默认为20，范围 1-100
- `indexs` (ServiceMarketListIndexs): 查询条件对象
- `res_data` (dict, optional): 用户认证信息，由后端自动注入

**indexs 对象参数：**
- `search` (str, optional): 服务名称搜索关键词，默认为空字符串
- `role` (str, required): 当前角色，可选值：
  - `"admin"`: 超级管理员
  - `"org_admin"`: 组织管理员
  - `"user"`: 普通用户
  - `"service_provider"`: 服务提供者
- `status` (str, optional): 订阅状态筛选，默认为 "all"，可选值：
  - `"all"`: 全部服务
  - `"not_subscribed"`: 未订阅的服务
- `visibility` (str, optional): 可见性筛选，默认为 "all"，可选值：
  - `"self"`: 仅自己创建的服务
  - `"org"`: 本组织的服务
  - `"all"`: 全部可见的服务

#### 验证规则

1. **页码验证**：page 必须 >= 1
2. **分页大小验证**：page_size 必须在 1-100 之间
3. **角色验证**：role 必须是预定义的四个角色之一
4. **状态验证**：status 只能是 "all" 或 "not_subscribed"
5. **可见性验证**：visibility 只能是 "self"、"org" 或 "all"

#### 错误示例

```python
# 错误示例1：页码小于1
invalid_request_1 = {
    "page": 0,  # 错误：页码必须 >= 1
    "indexs": {"role": "user"}
}

# 错误示例2：page_size 超出范围
invalid_request_2 = {
    "page_size": 200,  # 错误：最大值为100
    "indexs": {"role": "user"}
}

# 错误示例3：角色不合法
invalid_request_3 = {
    "indexs": {
        "role": "invalid_role"  # 错误：不是有效的角色
    }
}

# 错误示例4：status 值不合法
invalid_request_4 = {
    "indexs": {
        "role": "user",
        "status": "my_org"  # 错误：不是有效的 status 值
    }
}
```

## 优势

使用 Pydantic 进行参数验证的优势：

1. **类型安全**：自动进行类型检查和转换
2. **数据验证**：自动验证数据的有效性（范围、枚举值等）
3. **清晰的文档**：通过类型注解和 Field 描述提供清晰的 API 文档
4. **IDE 支持**：提供更好的代码补全和类型提示
5. **错误信息**：提供详细、友好的错误信息
6. **可维护性**：集中管理验证逻辑，易于维护和扩展
