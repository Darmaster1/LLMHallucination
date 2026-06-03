"""
LLM Client
----------
Unified interface for querying multiple LLM providers:
OpenAI, Google Gemini, Groq (Llama), Anthropic Claude.
"""

from __future__ import annotations

import os
from typing import Literal

ModelName = Literal["gpt-3.5-turbo", "gpt-4o", "gemini-1.5-flash", "llama3-8b-8192", "claude-3-haiku-20240307"]

MODELS: dict[str, dict] = {
    "gpt-3.5-turbo":         {"provider": "openai",    "display": "GPT-3.5 Turbo"},
    "gpt-4o":                {"provider": "openai",    "display": "GPT-4o"},
    "gemini-2.0-flash":      {"provider": "gemini",    "display": "Gemini 2.0 Flash"},
    "llama-3.1-8b-instant":  {"provider": "groq",      "display": "Llama 3.1 (8B) via Groq"},
    "claude-3-haiku-20240307":{"provider": "anthropic","display": "Claude 3 Haiku"},
}


class LLMClient:
    """Routes prompt to the correct provider and returns text."""

    def generate(self, prompt: str, model: str = "gpt-3.5-turbo") -> str:
        info = MODELS.get(model, {})
        provider = info.get("provider", "openai")

        if provider == "openai":
            return self._openai(prompt, model)
        if provider == "gemini":
            return self._gemini(prompt, model)
        if provider == "groq":
            return self._groq(prompt, model)
        if provider == "anthropic":
            return self._anthropic(prompt, model)
        raise ValueError(f"Unknown provider for model: {model}")

    # ------------------------------------------------------------------

    def _openai(self, prompt: str, model: str) -> str:
        from openai import OpenAI
        client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=1024,
        )
        return resp.choices[0].message.content.strip()

    def _gemini(self, prompt: str, model: str) -> str:
        import google.generativeai as genai
        genai.configure(api_key=os.environ["GEMINI_API_KEY"])
        m = genai.GenerativeModel(model)
        resp = m.generate_content(prompt)
        return resp.text.strip()

    def _groq(self, prompt: str, model: str) -> str:
        from groq import Groq
        client = Groq(api_key=os.environ["GROQ_API_KEY"])
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1024,
        )
        return resp.choices[0].message.content.strip()

    def _anthropic(self, prompt: str, model: str) -> str:
        import anthropic
        client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
        resp = client.messages.create(
            model=model,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
        return resp.content[0].text.strip()
