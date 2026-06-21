from typing import AsyncIterator
from openai import AsyncOpenAI
from app.core.config import settings
from app.services.llm.base import BaseProvider, Chunk, ModelInfo, ToolDef

class BaiLianProvider(BaseProvider):
    def __init__(self, api_key: str | None = None, base_url: str | None = None):
        self.client = AsyncOpenAI(
            api_key=api_key or settings.BAILIAN_API_KEY,
            base_url=base_url or "https://dashscope.aliyuncs.com/compatible-mode/v1",
        )

    async def chat(self, model: str, messages: list[dict], tools: list[ToolDef] | None = None, stream: bool = True) -> AsyncIterator[Chunk]:
        kwargs = {"model": model, "messages": messages, "stream": stream}
        if tools:
            kwargs["tools"] = [{"type": "function", "function": {"name": t.name, "description": t.description, "parameters": t.parameters}} for t in tools]
        response = await self.client.chat.completions.create(**kwargs)
        if stream:
            async for part in response:
                delta = part.choices[0].delta if part.choices else None
                tc = None
                if delta and delta.tool_calls:
                    tc = [{"name": tc.function.name, "args": tc.function.arguments} for tc in delta.tool_calls]
                yield Chunk(content=delta.content or "" if delta else "", tool_calls=tc, finish_reason=part.choices[0].finish_reason if part.choices else None)
        else:
            choice = response.choices[0]
            tc = None
            if choice.message.tool_calls:
                tc = [{"name": tc.function.name, "args": tc.function.arguments} for tc in choice.message.tool_calls]
            yield Chunk(content=choice.message.content or "", tool_calls=tc, finish_reason=choice.finish_reason)

    async def list_models(self) -> list[ModelInfo]:
        return [
            ModelInfo("qwen-max", "通义千问-Max", "bailian"),
            ModelInfo("qwen-plus", "通义千问-Plus", "bailian"),
            ModelInfo("qwen-turbo", "通义千问-Turbo", "bailian"),
        ]

    async def health(self) -> bool:
        try:
            await self.client.models.list()
            return True
        except Exception:
            return False
