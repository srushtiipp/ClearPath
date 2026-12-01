"""Google Gemini provider (google-genai SDK). Timeout + one retry so a slow call never freezes the app."""
import os
import time
from .base import LLMProvider
from .. import config


class GeminiProvider(LLMProvider):
    name = "gemini"

    def __init__(self, model: str | None = None):
        from google import genai
        from google.genai import types
        if not os.getenv("GEMINI_API_KEY"):
            raise RuntimeError("GEMINI_API_KEY missing. Copy backend/.env.example to backend/.env and add your key.")
        self.types = types
        self.client = genai.Client(http_options=types.HttpOptions(timeout=config.LLM_TIMEOUT_SECONDS * 1000))
        self.model = model or config.GEMINI_MODEL

    def _call(self, **kw):
        try:
            return self.client.models.generate_content(**kw)
        except Exception:
            time.sleep(2)
            return self.client.models.generate_content(**kw)

    @staticmethod
    def _tokens(resp) -> int:
        u = getattr(resp, "usage_metadata", None)
        return int(getattr(u, "total_token_count", 0) or 0) if u else 0

    def structured(self, system, user, schema):
        resp = self._call(model=self.model, contents=user, config=self.types.GenerateContentConfig(
            system_instruction=system, temperature=0,
            response_mime_type="application/json", response_schema=schema))
        return schema.model_validate_json(resp.text), self._tokens(resp)

    def text(self, system, user):
        resp = self._call(model=self.model, contents=user, config=self.types.GenerateContentConfig(
            system_instruction=system, temperature=0))
        return resp.text, self._tokens(resp)


_provider = None


def get_provider() -> LLMProvider:
    global _provider
    if _provider is None:
        _provider = GeminiProvider()
    return _provider
