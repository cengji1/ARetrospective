"""
文件说明：公共模型基础定义。
作用：提供 Pydantic/SQLModel 共用配置，统一接口字段命名和序列化行为。
"""

import re  # 导入依赖模块或业务对象，供后续代码使用。

from pydantic import BaseModel, ConfigDict, model_validator  # 导入依赖模块或业务对象，供后续代码使用。
from pydantic.alias_generators import to_camel  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import SQLModel  # 导入依赖模块或业务对象，供后续代码使用。


_CAMEL_CONFIG = ConfigDict( # 设置 _CAMEL_CONFIG，保存后续处理需要使用的值。
    alias_generator=to_camel, # 设置 alias_generator，保存后续处理需要使用的值。
    populate_by_name=True, # 设置 populate_by_name，保存后续处理需要使用的值。
    from_attributes=True, # 设置 from_attributes，保存后续处理需要使用的值。
)


class CamelModel(BaseModel):  # 定义 CamelModel 类，用来描述数据模型、配置或业务对象。
    """Pure Pydantic DTO base with camelCase aliases."""

    model_config = _CAMEL_CONFIG # 设置 model_config，保存后续处理需要使用的值。


class RequestModel(BaseModel):  # 定义 RequestModel 类，用来描述数据模型、配置或业务对象。
    """Request DTO base without alias generation."""

    model_config = ConfigDict(populate_by_name=True) # 设置 model_config，保存后续处理需要使用的值。

    @model_validator(mode="before") # 给下面的函数或类添加框架约定的额外能力。
    @classmethod # 给下面的函数或类添加框架约定的额外能力。
    def normalize_input_keys(cls, value):  # 定义 normalize_input_keys 函数，把这段可复用处理逻辑集中封装。
        if not isinstance(value, dict):  # 判断 not isinstance(value, dict)，决定是否进入这个处理分支。
            return value  # 返回当前函数的处理结果或页面要渲染的结构。
        return {_to_snake_case(key): item for key, item in value.items()}  # 返回当前函数的处理结果或页面要渲染的结构。


class CamelSQLModel(SQLModel):  # 定义 CamelSQLModel 类，用来描述数据模型、配置或业务对象。
    """SQLModel base with camelCase aliases for table models."""

    model_config = _CAMEL_CONFIG # 设置 model_config，保存后续处理需要使用的值。


def _to_snake_case(value: str) -> str:  # 定义 _to_snake_case 函数，把这段可复用处理逻辑集中封装。
    return re.sub(r"(?<!^)(?=[A-Z])", "_", value).lower()  # 返回当前函数的处理结果或页面要渲染的结构。
