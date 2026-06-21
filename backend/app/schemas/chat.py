from datetime import datetime
from typing import Any
from pydantic import BaseModel, model_validator

class SessionCreate(BaseModel):
    title: str = "新建对话"
    model_name: str = ""
    template_id: str | None = None

class SessionUpdate(BaseModel):
    title: str | None = None
    template_id: str | None = None

class SessionRead(BaseModel):
    id: str
    title: str
    model_name: str
    template_id: str | None
    is_active: bool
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
            # Handle ORM object (from_attributes)
            d = {}
            for field in ("id", "title", "model_name", "template_id", "is_active", "created_at", "updated_at"):
                val = getattr(data, field, None)
                if isinstance(val, datetime):
                    val = val.isoformat()
                d[field] = val
            return d
        return data

    class Config:
        from_attributes = True

class ChatRequest(BaseModel):
    content: str

class MessageRead(BaseModel):
    id: int
    role: str
    content: str
    tool_calls: dict | None
    tokens: int
    created_at: str

    @model_validator(mode="before")
    @classmethod
    def serialize_dates(cls, data: Any) -> Any:
        if isinstance(data, dict):
            if "created_at" in data and isinstance(data["created_at"], datetime):
                data["created_at"] = data["created_at"].isoformat()
        else:
            d = {}
            for field in ("id", "role", "content", "tool_calls", "tokens", "created_at"):
                val = getattr(data, field, None)
                if isinstance(val, datetime):
                    val = val.isoformat()
                d[field] = val
            return d
        return data

    class Config:
        from_attributes = True
