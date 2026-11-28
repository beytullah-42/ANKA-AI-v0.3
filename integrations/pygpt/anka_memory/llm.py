"""LlamaIndex adapter for PyGPT's optional ANKA-backed Ollama workflows."""

from typing import Any, Sequence
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import json

from llama_index.core.llms import (
    ChatMessage,
    ChatResponse,
    CompletionResponse,
    CustomLLM,
    LLMMetadata,
    MessageRole,
)
from pygpt_net.item.model import ModelItem
from pygpt_net.provider.llms.ollama.provider import OllamaLLM


ANKA_CHAT_URL = "http://127.0.0.1:8765/api/agent/answer"


class AnkaChatLLM(CustomLLM):
    """LlamaIndex adapter for ANKA's local, safety-filtered chat endpoint."""

    model_name: str = "benim-anka"
    context_window: int = 8192
    num_output: int = 2048

    @property
    def metadata(self) -> LLMMetadata:
        return LLMMetadata(
            context_window=self.context_window,
            num_output=self.num_output,
            is_chat_model=True,
            model_name=self.model_name,
        )

    def _request(self, messages: Sequence[ChatMessage]) -> str:
        payload = {
            "messages": [
                {
                    "role": message.role.value,
                    "content": message.content or "",
                }
                for message in messages
            ]
        }
        request = Request(
            ANKA_CHAT_URL,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json", "Accept": "application/json"},
        )
        try:
            with urlopen(request, timeout=190) as response:
                result = json.load(response)
        except HTTPError as exc:
            detail = exc.read(1000).decode("utf-8", errors="replace")
            raise RuntimeError(f"ANKA sohbet isteği başarısız ({exc.code}): {detail}") from exc
        except (URLError, TimeoutError) as exc:
            raise RuntimeError(f"ANKA yerel sunucusuna bağlanılamadı: {exc}") from exc

        if not isinstance(result, dict) or not isinstance(result.get("reply"), str):
            raise RuntimeError("ANKA sunucusundan geçersiz yanıt alındı.")
        return result["reply"]

    def chat(self, messages: Sequence[ChatMessage], **kwargs: Any) -> ChatResponse:
        return ChatResponse(
            message=ChatMessage(
                role=MessageRole.ASSISTANT,
                content=self._request(messages),
            )
        )

    def stream_chat(self, messages: Sequence[ChatMessage], **kwargs: Any):
        reply = self._request(messages)
        yield ChatResponse(
            message=ChatMessage(
                role=MessageRole.ASSISTANT,
                content=reply,
            ),
            delta=reply,
        )

    def complete(self, prompt: str, formatted: bool = False, **kwargs: Any) -> CompletionResponse:
        message = ChatMessage(role=MessageRole.USER, content=prompt)
        return CompletionResponse(text=self._request([message]))

    def stream_complete(self, prompt: str, formatted: bool = False, **kwargs: Any):
        reply = self._request([ChatMessage(role=MessageRole.USER, content=prompt)])
        yield CompletionResponse(text=reply, delta=reply)


class AnkaOllamaProvider(OllamaLLM):
    """Keep PyGPT's existing Ollama model entries, but route chat via ANKA."""

    def __init__(self, *args: Any, **kwargs: Any):
        super().__init__(*args, **kwargs)
        self.name = "ANKA (yerel ve güvenli)"
        self.description = "ANKA'nın yerel Ollama modeli; Türkçe kimlik ve yanıt filtresi etkin."

    def llama(
        self,
        window,
        model: ModelItem,
        stream: bool = False,
    ) -> AnkaChatLLM:
        model_name = (model.get_ollama_model() or model.id or "benim-anka").strip()
        return AnkaChatLLM(model_name=model_name)
