from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import AsyncIterator

@dataclass
class Chunk:
    content: str = ""
    tool_calls: list[dict] | None = None
    finish_reason: str | None = None

@dataclass
class ModelInfo:
    id: str
    name: str
    provider: str

@dataclass
class ToolDef:
    name: str
    description: str
    parameters: dict

class BaseProvider(ABC):
    @abstractmethod
    async def chat(
        self, model: str, messages: list[dict],
        tools: list[ToolDef] | None = None, stream: bool = True
    ) -> AsyncIterator[Chunk]:
        ...

    @abstractmethod
    async def list_models(self) -> list[ModelInfo]:
        ...

    @abstractmethod
    async def health(self) -> bool:
        ...
