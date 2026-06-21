from datetime import datetime
from typing import Any
from pydantic import BaseModel, model_validator

class VariableDef(BaseModel):
    name: str
    type: str
    default_value: str | None = None
    description: str = ""

class TemplateCreate(BaseModel):
    name: str
    category: str = "通用"
    content: dict = {}

class TemplateUpdate(BaseModel):
    name: str | None = None
    content: dict | None = None
    variables: list[VariableDef] | None = None
    style_config: dict | None = None

class TemplateRead(BaseModel):
    id: str
    name: str
    type: str
    category: str
    version: int
    content: dict
    variables: list[dict]
    created_by: int
    created_at: str
    updated_at: str

    @model_validator(mode="before")
    @classmethod
    def serialize_dates(cls, data: Any) -> Any:
        if isinstance(data, dict):
            for key in ("created_at", "updated_at"):
                if key in data and isinstance(data[key], datetime):
                    data[key] = data[key].isoformat()
        else:
            d = {}
            for field in ("id", "name", "type", "category", "version", "content", "variables", "created_by", "created_at", "updated_at"):
                val = getattr(data, field, None)
                if isinstance(val, datetime):
                    val = val.isoformat()
                d[field] = val
            return d
        return data

    class Config:
        from_attributes = True
