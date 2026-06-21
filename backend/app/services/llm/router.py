from typing import AsyncIterator
from app.services.llm.base import BaseProvider, Chunk, ToolDef

class LLMRouter:
    def __init__(self):
        self._providers: dict[str, BaseProvider] = {}

    def register(self, name: str, provider: BaseProvider):
        self._providers[name] = provider

    async def chat(
        self, provider: str, model: str, messages: list[dict],
        tools: list[ToolDef] | None = None, stream: bool = True
    ) -> AsyncIterator[Chunk]:
        p = self._providers.get(provider)
        if not p:
            raise ValueError(f"Unknown provider: {provider}")
        async for chunk in p.chat(model, messages, tools, stream):
            yield chunk

    async def chat_with_fallback(
        self, providers: list[str], model: str, messages: list[dict],
        tools: list[ToolDef] | None = None
    ) -> AsyncIterator[Chunk]:
        last_error = None
        for i, provider_name in enumerate(providers):
            try:
                async for chunk in self.chat(provider_name, model, messages, tools):
                    yield chunk
                return
            except Exception as e:
                last_error = e
                if i < len(providers) - 1:
                    yield Chunk(content=f"\n\n[主模型不可用，切换到 {providers[i+1]}...]\n")
        raise last_error or RuntimeError("All providers failed")

    async def health(self, name: str) -> bool:
        p = self._providers.get(name)
        return await p.health() if p else False
