"""
Tests for ChatClone core modules.
"""

import json
import os
import sys
import tempfile
import unittest

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from chatclone.core.parser import (
    ChatMessage, WeChatParser, TelegramParser, JSONParser,
    CSVParser, TXTParser, parse_chat_file, detect_parser,
)
from chatclone.core.analyzer import StyleAnalyzer, StyleProfile, generate_system_prompt
from chatclone.core.persona import PersonaManager
from chatclone.core.llm import LLMClient, ChatSession


class TestChatMessage(unittest.TestCase):
    """Test ChatMessage class."""

    def test_creation(self):
        msg = ChatMessage(sender="Alice", content="Hello!", timestamp="2024-01-01", platform="test")
        self.assertEqual(msg.sender, "Alice")
        self.assertEqual(msg.content, "Hello!")
        self.assertEqual(msg.timestamp, "2024-01-01")
        self.assertEqual(msg.platform, "test")

    def test_to_dict(self):
        msg = ChatMessage(sender="Bob", content="Hi there")
        d = msg.to_dict()
        self.assertEqual(d["sender"], "Bob")
        self.assertEqual(d["content"], "Hi there")
        self.assertEqual(d["timestamp"], "")
        self.assertEqual(d["platform"], "unknown")


class TestTXTParser(unittest.TestCase):
    """Test TXT parser."""

    def test_colon_separated(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("Alice: Hello, how are you?\n")
            f.write("Bob: I'm fine, thanks!\n")
            f.write("Alice: That's great!\n")
            fpath = f.name

        try:
            parser = TXTParser(fpath)
            messages = parser.parse()
            self.assertEqual(len(messages), 3)
            self.assertEqual(messages[0].sender, "Alice")
            self.assertEqual(messages[0].content, "Hello, how are you?")
            self.assertEqual(messages[1].sender, "Bob")
        finally:
            os.unlink(fpath)

    def test_dash_separated(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("Alice - Hello world\n")
            f.write("Bob - Goodbye\n")
            fpath = f.name

        try:
            parser = TXTParser(fpath)
            messages = parser.parse()
            self.assertEqual(len(messages), 2)
            self.assertEqual(messages[0].content, "Hello world")
        finally:
            os.unlink(fpath)

    def test_empty_lines(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("\n\n")
            f.write("Alice: Hello\n")
            f.write("\n")
            fpath = f.name

        try:
            parser = TXTParser(fpath)
            messages = parser.parse()
            self.assertEqual(len(messages), 1)
        finally:
            os.unlink(fpath)


class TestJSONParser(unittest.TestCase):
    """Test JSON parser."""

    def test_array_format(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump([
                {"sender": "Alice", "content": "Hello", "timestamp": "2024-01-01"},
                {"sender": "Bob", "content": "Hi!", "timestamp": "2024-01-01"},
            ], f)
            fpath = f.name

        try:
            parser = JSONParser(fpath)
            messages = parser.parse()
            self.assertEqual(len(messages), 2)
            self.assertEqual(messages[0].sender, "Alice")
            self.assertEqual(messages[0].content, "Hello")
        finally:
            os.unlink(fpath)

    def test_object_format(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump({
                "messages": [
                    {"sender": "Alice", "content": "Test message"},
                ]
            }, f)
            fpath = f.name

        try:
            parser = JSONParser(fpath)
            messages = parser.parse()
            self.assertEqual(len(messages), 1)
            self.assertEqual(messages[0].content, "Test message")
        finally:
            os.unlink(fpath)


class TestCSVParser(unittest.TestCase):
    """Test CSV parser."""

    def test_basic_csv(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="utf-8") as f:
            f.write("sender,content,timestamp\n")
            f.write("Alice,Hello,2024-01-01\n")
            f.write("Bob,Hi there,2024-01-01\n")
            fpath = f.name

        try:
            parser = CSVParser(fpath)
            messages = parser.parse()
            self.assertEqual(len(messages), 2)
            self.assertEqual(messages[0].sender, "Alice")
            self.assertEqual(messages[1].sender, "Bob")
        finally:
            os.unlink(fpath)


class TestStyleAnalyzer(unittest.TestCase):
    """Test StyleAnalyzer class."""

    def _make_messages(self):
        return [
            ChatMessage(sender="Alice", content="Hello! How are you? 😊"),
            ChatMessage(sender="Alice", content="That's amazing! I love it! 😄"),
            ChatMessage(sender="Alice", content="Bye! See you later! 👋"),
            ChatMessage(sender="Bob", content="hi"),
            ChatMessage(sender="Bob", content="ok"),
            ChatMessage(sender="Bob", content="bye"),
        ]

    def test_analyze_single_sender(self):
        messages = self._make_messages()
        analyzer = StyleAnalyzer(messages)
        profile = analyzer.analyze("Alice")

        self.assertEqual(profile.total_messages, 3)
        self.assertEqual(profile.sender, "Alice")
        self.assertGreater(profile.avg_message_length, 0)
        self.assertGreater(profile.emoji_frequency, 0)
        self.assertGreater(profile.exclamation_ratio, 0)

    def test_analyze_all_senders(self):
        messages = self._make_messages()
        analyzer = StyleAnalyzer(messages)
        profiles = analyzer.analyze_all_senders()

        self.assertIn("Alice", profiles)
        self.assertIn("Bob", profiles)
        self.assertEqual(profiles["Alice"].total_messages, 3)
        self.assertEqual(profiles["Bob"].total_messages, 3)

    def test_generate_system_prompt(self):
        messages = self._make_messages()
        analyzer = StyleAnalyzer(messages)
        profile = analyzer.analyze("Alice")
        prompt = generate_system_prompt(profile, "Alice")

        self.assertIn("Alice", prompt)
        self.assertIn("Style Guidelines", prompt)
        self.assertIn("Important Rules", prompt)

    def test_empty_messages(self):
        analyzer = StyleAnalyzer([])
        profile = analyzer.analyze("Nobody")
        self.assertEqual(profile.total_messages, 0)
        self.assertEqual(profile.avg_message_length, 0)


class TestPersonaManager(unittest.TestCase):
    """Test PersonaManager class."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.mgr = PersonaManager(self.temp_dir)

        # Create a test chat file
        self.test_file = os.path.join(self.temp_dir, "test_chat.txt")
        with open(self.test_file, "w", encoding="utf-8") as f:
            f.write("Alice: Hello, how are you today?\n")
            f.write("Bob: I'm doing great, thanks for asking!\n")
            f.write("Alice: That's wonderful! I'm happy to hear that 😊\n")
            f.write("Bob: What are you up to?\n")
            f.write("Alice: Just working on some code. It's going well!\n")
            f.write("Bob: Nice! Keep up the good work\n")

    def test_create_persona(self):
        persona = self.mgr.create_persona(
            name="Test Persona",
            file_path=self.test_file,
        )

        self.assertIn("id", persona)
        self.assertEqual(persona["name"], "Test Persona")
        self.assertEqual(persona["message_count"], 6)
        self.assertIn("system_prompt", persona)
        self.assertIn("style_profile", persona)

    def test_list_personas(self):
        self.mgr.create_persona(name="P1", file_path=self.test_file)
        self.mgr.create_persona(name="P2", file_path=self.test_file)

        personas = self.mgr.list_personas()
        self.assertEqual(len(personas), 2)

    def test_get_persona(self):
        created = self.mgr.create_persona(name="P1", file_path=self.test_file)
        persona = self.mgr.get_persona(created["id"])

        self.assertIsNotNone(persona)
        self.assertEqual(persona["name"], "P1")

    def test_delete_persona(self):
        created = self.mgr.create_persona(name="P1", file_path=self.test_file)
        result = self.mgr.delete_persona(created["id"])
        self.assertTrue(result)

        persona = self.mgr.get_persona(created["id"])
        self.assertIsNone(persona)

    def test_chat_history(self):
        created = self.mgr.create_persona(name="P1", file_path=self.test_file)
        pid = created["id"]

        self.mgr.save_chat_message(pid, "user", "Hello!")
        self.mgr.save_chat_message(pid, "assistant", "Hi there!")

        history = self.mgr.get_chat_history(pid)
        self.assertEqual(len(history), 2)

        self.mgr.clear_chat_history(pid)
        history = self.mgr.get_chat_history(pid)
        self.assertEqual(len(history), 0)

    def test_get_sample_messages(self):
        created = self.mgr.create_persona(name="P1", file_path=self.test_file)
        messages = self.mgr.get_sample_messages(created["id"])
        self.assertEqual(len(messages), 6)


class TestDetectParser(unittest.TestCase):
    """Test auto-detection of parser."""

    def test_detect_json(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump([{"sender": "A", "content": "B"}], f)
            fpath = f.name
        try:
            parser = detect_parser(fpath)
            self.assertIsInstance(parser, JSONParser)
        finally:
            os.unlink(fpath)

    def test_detect_csv(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="utf-8") as f:
            f.write("sender,content\nA,B\n")
            fpath = f.name
        try:
            parser = detect_parser(fpath)
            self.assertIsInstance(parser, CSVParser)
        finally:
            os.unlink(fpath)

    def test_detect_txt(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("Alice: Hello\n")
            fpath = f.name
        try:
            parser = detect_parser(fpath)
            self.assertIsInstance(parser, TXTParser)
        finally:
            os.unlink(fpath)


if __name__ == "__main__":
    unittest.main()
