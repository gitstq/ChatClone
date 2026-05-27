"""
LLM integration module - handles communication with language models.
Supports OpenAI-compatible API endpoints (OpenAI, Claude via proxy, local LLMs, etc.)
"""

import json
import os
import urllib.request
import urllib.error
import urllib.parse
from typing import Dict, List, Optional, Generator


class LLMClient:
    """Client for OpenAI-compatible LLM APIs."""

    def __init__(
        self,
        api_key: str = "",
        base_url: str = "https://api.openai.com/v1",
        model: str = "gpt-3.5-turbo",
        temperature: float = 0.8,
        max_tokens: int = 1024,
        timeout: int = 60,
    ):
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout

    def _make_request(self, endpoint: str, data: Dict) -> Dict:
        """Make an HTTP request to the API."""
        url = f"{self.base_url}/{endpoint}"
        headers = {
            "Content-Type": "application/json",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        body = json.dumps(data).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"API request failed ({e.code}): {error_body}"
            ) from e
        except urllib.error.URLError as e:
            raise RuntimeError(
                f"Connection failed: {e.reason}. "
                f"Please check your network and API endpoint."
            ) from e

    def chat(
        self,
        messages: List[Dict],
        system_prompt: str = "",
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """Send a chat completion request.

        Args:
            messages: List of {"role": "user"/"assistant", "content": "..."} dicts.
            system_prompt: Optional system prompt to prepend.
            temperature: Override default temperature.
            max_tokens: Override default max tokens.

        Returns:
            The assistant's response text.
        """
        api_messages = []
        if system_prompt:
            api_messages.append({"role": "system", "content": system_prompt})
        api_messages.extend(messages)

        data = {
            "model": self.model,
            "messages": api_messages,
            "temperature": temperature or self.temperature,
            "max_tokens": max_tokens or self.max_tokens,
        }

        result = self._make_request("chat/completions", data)
        return result["choices"][0]["message"]["content"]

    def chat_stream(
        self,
        messages: List[Dict],
        system_prompt: str = "",
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Generator[str, None, None]:
        """Send a streaming chat completion request.

        Yields:
            Chunks of the assistant's response text.
        """
        api_messages = []
        if system_prompt:
            api_messages.append({"role": "system", "content": system_prompt})
        api_messages.extend(messages)

        data = {
            "model": self.model,
            "messages": api_messages,
            "temperature": temperature or self.temperature,
            "max_tokens": max_tokens or self.max_tokens,
            "stream": True,
        }

        url = f"{self.base_url}/chat/completions"
        headers = {
            "Content-Type": "application/json",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        body = json.dumps(data).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                buffer = ""
                for chunk in iter(lambda: resp.read(1), b""):
                    buffer += chunk.decode("utf-8", errors="replace")
                    while "\n" in buffer:
                        line, buffer = buffer.split("\n", 1)
                        line = line.strip()
                        if line.startswith("data: "):
                            data_str = line[6:]
                            if data_str == "[DONE]":
                                return
                            try:
                                chunk_data = json.loads(data_str)
                                delta = chunk_data.get("choices", [{}])[0].get(
                                    "delta", {}
                                )
                                content = delta.get("content", "")
                                if content:
                                    yield content
                            except json.JSONDecodeError:
                                continue
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"API request failed ({e.code}): {error_body}"
            ) from e

    def test_connection(self) -> Dict:
        """Test the API connection.

        Returns:
            Dict with "success" bool and "message" string.
        """
        try:
            response = self.chat(
                messages=[{"role": "user", "content": "Hi"}],
                max_tokens=10,
            )
            return {"success": True, "message": "Connection successful!", "response": response}
        except Exception as e:
            return {"success": False, "message": str(e)}


class ChatSession:
    """Manages a chat session with a persona."""

    def __init__(
        self,
        persona_id: str,
        system_prompt: str,
        llm_client: LLMClient,
        history: Optional[List[Dict]] = None,
    ):
        self.persona_id = persona_id
        self.system_prompt = system_prompt
        self.llm = llm_client
        self.messages = history or []

    def send_message(self, user_message: str) -> str:
        """Send a message and get the persona's response."""
        self.messages.append({"role": "user", "content": user_message})
        response = self.llm.chat(self.messages, self.system_prompt)
        self.messages.append({"role": "assistant", "content": response})
        return response

    def get_history(self) -> List[Dict]:
        """Get the full conversation history."""
        return list(self.messages)

    def clear_history(self):
        """Clear the conversation history."""
        self.messages = []
