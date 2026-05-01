import asyncio
from Infrastructure.LLM.OpenAIClient import OpenAIClient
from Infrastructure.LLM.LocalClient import LocalClient

_instances: dict = {}
_lock = asyncio.Lock()


class LLMFactory:

    @staticmethod
    async def create_async(provider: str):
        provider = provider.lower()

        async with _lock:
            if provider not in _instances:
                if provider == "openai":
                    _instances[provider] = OpenAIClient()
                elif provider == "local":
                    _instances[provider] = await LocalClient.create()
                else:
                    raise ValueError(f"Provider inválido: {provider}")

        return _instances[provider]
