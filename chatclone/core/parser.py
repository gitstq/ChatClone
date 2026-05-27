"""
Core data parser module - handles importing chat data from various sources.
Supports: WeChat, Telegram, WhatsApp, generic JSON/CSV/TXT formats.
"""

import json
import csv
import re
import os
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from pathlib import Path


class ChatMessage:
    """Represents a single chat message."""

    def __init__(self, sender: str, content: str, timestamp: Optional[str] = None,
                 platform: str = "unknown"):
        self.sender = sender.strip()
        self.content = content.strip()
        self.timestamp = timestamp or ""
        self.platform = platform

    def to_dict(self) -> Dict:
        return {
            "sender": self.sender,
            "content": self.content,
            "timestamp": self.timestamp,
            "platform": self.platform,
        }

    def __repr__(self):
        return f"ChatMessage(sender={self.sender!r}, content={self.content[:50]!r})"


class BaseParser:
    """Base class for all chat data parsers."""

    platform_name = "base"

    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
        if not self.file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

    def parse(self) -> List[ChatMessage]:
        raise NotImplementedError

    def _clean_text(self, text: str) -> str:
        """Remove null bytes and clean up text."""
        text = text.replace("\x00", "")
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
        return text.strip()


class WeChatParser(BaseParser):
    """Parse WeChat exported chat records (TXT format)."""

    platform_name = "wechat"

    # WeChat export format: "2024-01-15 10:30:45 SenderName\nMessage content"
    WECHAT_PATTERN = re.compile(
        r"(\d{4}[-/]\d{1,2}[-/]\d{1,2}\s+\d{1,2}:\d{2}(?::\d{2})?)\s+(.+?)\n(.+?)(?=\d{4}[-/]\d{1,2}[-/]\d{1,2}\s+\d{1,2}:\d{2}|$)",
        re.DOTALL,
    )

    def parse(self) -> List[ChatMessage]:
        content = self.file_path.read_text(encoding="utf-8", errors="replace")
        content = self._clean_text(content)
        messages = []

        for match in self.WECHAT_PATTERN.finditer(content):
            timestamp, sender, msg_content = match.groups()
            msg_content = msg_content.strip()
            if msg_content and len(msg_content) > 0:
                messages.append(
                    ChatMessage(sender=sender, content=msg_content,
                                timestamp=timestamp, platform=self.platform_name)
                )

        return messages


class TelegramParser(BaseParser):
    """Parse Telegram exported JSON chat data."""

    platform_name = "telegram"

    def parse(self) -> List[ChatMessage]:
        content = self.file_path.read_text(encoding="utf-8", errors="replace")
        data = json.loads(content)
        messages = []

        for msg in data.get("messages", []):
            if msg.get("type") != "message":
                continue
            sender = msg.get("from", msg.get("from_id", "Unknown"))
            text_parts = msg.get("text", "")
            if isinstance(text_parts, list):
                text = "".join(
                    p.get("text", "") if isinstance(p, dict) else str(p)
                    for p in text_parts
                )
            else:
                text = str(text_parts)

            text = self._clean_text(text)
            if text:
                timestamp = msg.get("date", "")
                messages.append(
                    ChatMessage(sender=sender, content=text,
                                timestamp=timestamp, platform=self.platform_name)
                )

        return messages


class WhatsAppParser(BaseParser):
    """Parse WhatsApp exported chat data (TXT format)."""

    platform_name = "whatsapp"

    # WhatsApp format: "1/15/24, 10:30 AM - Sender: Message"
    WHATSAPP_PATTERN = re.compile(
        r"(\d{1,2}/\d{1,2}/\d{2,4},?\s+\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM|am|pm)?)\s*[-–]\s*(.+?):\s*(.+?)(?=\d{1,2}/\d{1,2}/\d{2,4},?\s+\d{1,2}:\d{2}|$)",
        re.DOTALL,
    )

    def parse(self) -> List[ChatMessage]:
        content = self.file_path.read_text(encoding="utf-8", errors="replace")
        content = self._clean_text(content)
        messages = []

        for match in self.WHATSAPP_PATTERN.finditer(content):
            timestamp, sender, msg_content = match.groups()
            msg_content = msg_content.strip()
            if msg_content:
                messages.append(
                    ChatMessage(sender=sender, content=msg_content,
                                timestamp=timestamp, platform=self.platform_name)
                )

        return messages


class JSONParser(BaseParser):
    """Parse generic JSON chat data.

    Expected format:
    [
        {"sender": "Name", "content": "Hello", "timestamp": "2024-01-01"},
        ...
    ]
    """

    platform_name = "json"

    def parse(self) -> List[ChatMessage]:
        content = self.file_path.read_text(encoding="utf-8", errors="replace")
        data = json.loads(content)
        messages = []

        if isinstance(data, list):
            items = data
        elif isinstance(data, dict):
            items = data.get("messages", data.get("chats", data.get("data", [])))
        else:
            return messages

        for item in items:
            sender = str(item.get("sender", item.get("from", item.get("name", "Unknown"))))
            text = str(item.get("content", item.get("text", item.get("message", ""))))
            timestamp = str(item.get("timestamp", item.get("date", item.get("time", ""))))
            text = self._clean_text(text)
            if text:
                messages.append(
                    ChatMessage(sender=sender, content=text,
                                timestamp=timestamp, platform=self.platform_name)
                )

        return messages


class CSVParser(BaseParser):
    """Parse generic CSV chat data.

    Expected columns: sender, content, timestamp (optional)
    """

    platform_name = "csv"

    def parse(self) -> List[ChatMessage]:
        messages = []
        with open(self.file_path, "r", encoding="utf-8", errors="replace") as f:
            reader = csv.DictReader(f)
            for row in reader:
                sender = row.get("sender", row.get("from", row.get("name", "Unknown")))
                text = row.get("content", row.get("text", row.get("message", "")))
                timestamp = row.get("timestamp", row.get("date", row.get("time", "")))
                text = self._clean_text(str(text))
                if text:
                    messages.append(
                        ChatMessage(sender=str(sender), content=text,
                                    timestamp=str(timestamp), platform=self.platform_name)
                    )
        return messages


class TXTParser(BaseParser):
    """Parse generic plain text chat data.

    Supports formats:
    - "Name: Message" (colon-separated)
    - "Name - Message" (dash-separated)
    - "Name>> Message" (custom separator)
    """

    platform_name = "txt"

    PATTERNS = [
        re.compile(r"^(.+?)\s*[:：]\s*(.+)$"),
        re.compile(r"^(.+?)\s*[-–—]\s*(.+)$"),
        re.compile(r"^(.+?)\s*>>\s*(.+)$"),
    ]

    def parse(self) -> List[ChatMessage]:
        content = self.file_path.read_text(encoding="utf-8", errors="replace")
        content = self._clean_text(content)
        messages = []

        for line in content.splitlines():
            line = line.strip()
            if not line or len(line) < 3:
                continue

            for pattern in self.PATTERNS:
                match = pattern.match(line)
                if match:
                    sender, text = match.groups()
                    text = text.strip()
                    if text and len(sender) < 50:
                        messages.append(
                            ChatMessage(sender=sender, content=text,
                                        platform=self.platform_name)
                        )
                        break

        return messages


def detect_parser(file_path: str) -> Optional[BaseParser]:
    """Auto-detect the appropriate parser based on file extension and content."""
    path = Path(file_path)
    ext = path.suffix.lower()

    parser_map = {
        ".json": JSONParser,
        ".csv": CSVParser,
        ".txt": TXTParser,
    }

    if ext in parser_map:
        # Try to detect specific platform from content
        if ext == ".txt":
            try:
                sample = path.read_text(encoding="utf-8", errors="replace")[:2000]
                if "Messages" in sample and "from" in sample:
                    return TelegramParser(file_path)
                if re.search(r"\d{4}[-/]\d{1,2}[-/]\d{1,2}\s+\d{1,2}:\d{2}", sample):
                    return WeChatParser(file_path)
                if re.search(r"\d{1,2}/\d{1,2}/\d{2,4},?\s+\d{1,2}:\d{2}", sample):
                    return WhatsAppParser(file_path)
            except Exception:
                pass
            return TXTParser(file_path)
        elif ext == ".json":
            try:
                sample = path.read_text(encoding="utf-8", errors="replace")[:2000]
                data = json.loads(sample)
                if isinstance(data, dict) and "messages" in data:
                    return TelegramParser(file_path)
            except Exception:
                pass
            return JSONParser(file_path)
        elif ext == ".csv":
            return CSVParser(file_path)

    # Fallback: try to detect by reading content
    try:
        sample = path.read_text(encoding="utf-8", errors="replace")[:2000]
        if sample.strip().startswith("{") or sample.strip().startswith("["):
            return JSONParser(file_path)
    except Exception:
        pass

    return TXTParser(file_path)


def parse_chat_file(file_path: str, parser_class=None) -> List[ChatMessage]:
    """Parse a chat file and return a list of ChatMessage objects.

    Args:
        file_path: Path to the chat data file.
        parser_class: Optional parser class to use. If None, auto-detects.

    Returns:
        List of ChatMessage objects.
    """
    if parser_class:
        parser = parser_class(file_path)
    else:
        parser = detect_parser(file_path)

    if parser is None:
        raise ValueError(f"Cannot detect parser for file: {file_path}")

    return parser.parse()
