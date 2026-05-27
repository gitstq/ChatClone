"""
Persona builder module - creates and manages AI chat personas.
"""

import json
import os
import sqlite3
import time
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from pathlib import Path

from .parser import ChatMessage, parse_chat_file
from .analyzer import StyleAnalyzer, StyleProfile, generate_system_prompt


class PersonaManager:
    """Manages chat personas - creation, storage, retrieval."""

    def __init__(self, data_dir: str = None):
        if data_dir is None:
            data_dir = os.path.join(os.path.dirname(__file__), "..", "data")
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.data_dir / "personas.db"
        self._init_db()

    def _init_db(self):
        """Initialize the SQLite database."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS personas (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT DEFAULT '',
                    target_sender TEXT DEFAULT '',
                    platform TEXT DEFAULT '',
                    system_prompt TEXT DEFAULT '',
                    style_profile TEXT DEFAULT '{}',
                    message_count INTEGER DEFAULT 0,
                    created_at TEXT DEFAULT '',
                    updated_at TEXT DEFAULT ''
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    persona_id TEXT NOT NULL,
                    sender TEXT NOT NULL,
                    content TEXT NOT NULL,
                    timestamp TEXT DEFAULT '',
                    platform TEXT DEFAULT '',
                    FOREIGN KEY (persona_id) REFERENCES personas(id)
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS chat_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    persona_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    timestamp TEXT DEFAULT '',
                    FOREIGN KEY (persona_id) REFERENCES personas(id)
                )
            """)
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_messages_persona ON messages(persona_id)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_chat_history_persona ON chat_history(persona_id)"
            )

    def create_persona(
        self,
        name: str,
        file_path: str,
        target_sender: Optional[str] = None,
        description: str = "",
    ) -> Dict:
        """Create a new persona from a chat data file.

        Args:
            name: Display name for the persona.
            file_path: Path to the chat data file.
            target_sender: The sender whose style to mimic. If None, uses the most active sender.
            description: Optional description of the persona.

        Returns:
            Dict with persona info including system prompt.
        """
        # Parse chat file
        messages = parse_chat_file(file_path)
        if not messages:
            raise ValueError("No messages found in the file. Please check the format.")

        # Determine target sender
        if not target_sender:
            sender_counts = {}
            for m in messages:
                sender_counts[m.sender] = sender_counts.get(m.sender, 0) + 1
            target_sender = max(sender_counts, key=sender_counts.get)

        # Analyze style
        analyzer = StyleAnalyzer(messages)
        profile = analyzer.analyze(target_sender)

        # Generate system prompt
        system_prompt = generate_system_prompt(profile, target_sender)

        # Generate unique ID
        persona_id = f"persona_{int(time.time())}_{hash(name) % 10000:04d}"
        now = datetime.now().isoformat()

        # Store in database
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """INSERT INTO personas
                   (id, name, description, target_sender, platform,
                    system_prompt, style_profile, message_count, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    persona_id, name, description, target_sender,
                    messages[0].platform if messages else "unknown",
                    system_prompt, json.dumps(profile.to_dict(), ensure_ascii=False),
                    len(messages), now, now,
                ),
            )

            # Store messages
            for msg in messages:
                conn.execute(
                    """INSERT INTO messages
                       (persona_id, sender, content, timestamp, platform)
                       VALUES (?, ?, ?, ?, ?)""",
                    (persona_id, msg.sender, msg.content, msg.timestamp, msg.platform),
                )

        return {
            "id": persona_id,
            "name": name,
            "target_sender": target_sender,
            "message_count": len(messages),
            "system_prompt": system_prompt,
            "style_profile": profile.to_dict(),
        }

    def get_persona(self, persona_id: str) -> Optional[Dict]:
        """Get persona details by ID."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT * FROM personas WHERE id = ?", (persona_id,)
            ).fetchone()

            if not row:
                return None

            return {
                "id": row["id"],
                "name": row["name"],
                "description": row["description"],
                "target_sender": row["target_sender"],
                "platform": row["platform"],
                "system_prompt": row["system_prompt"],
                "style_profile": json.loads(row["style_profile"]),
                "message_count": row["message_count"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
            }

    def list_personas(self) -> List[Dict]:
        """List all personas."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT id, name, description, target_sender, platform, "
                "message_count, created_at FROM personas ORDER BY created_at DESC"
            ).fetchall()

            return [
                {
                    "id": row["id"],
                    "name": row["name"],
                    "description": row["description"],
                    "target_sender": row["target_sender"],
                    "platform": row["platform"],
                    "message_count": row["message_count"],
                    "created_at": row["created_at"],
                }
                for row in rows
            ]

    def delete_persona(self, persona_id: str) -> bool:
        """Delete a persona and all associated data."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM messages WHERE persona_id = ?", (persona_id,))
            conn.execute(
                "DELETE FROM chat_history WHERE persona_id = ?", (persona_id,)
            )
            cursor = conn.execute(
                "DELETE FROM personas WHERE id = ?", (persona_id,)
            )
            return cursor.rowcount > 0

    def get_sample_messages(
        self, persona_id: str, sender: Optional[str] = None, limit: int = 50
    ) -> List[Dict]:
        """Get sample messages for a persona."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            if sender:
                rows = conn.execute(
                    "SELECT sender, content, timestamp FROM messages "
                    "WHERE persona_id = ? AND sender = ? ORDER BY id LIMIT ?",
                    (persona_id, sender, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT sender, content, timestamp FROM messages "
                    "WHERE persona_id = ? ORDER BY id LIMIT ?",
                    (persona_id, limit),
                ).fetchall()

            return [dict(row) for row in rows]

    def save_chat_message(
        self, persona_id: str, role: str, content: str
    ):
        """Save a chat message to history."""
        now = datetime.now().isoformat()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """INSERT INTO chat_history (persona_id, role, content, timestamp)
                   VALUES (?, ?, ?, ?)""",
                (persona_id, role, content, now),
            )

    def get_chat_history(self, persona_id: str, limit: int = 100) -> List[Dict]:
        """Get chat history for a persona."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT role, content, timestamp FROM chat_history "
                "WHERE persona_id = ? ORDER BY id DESC LIMIT ?",
                (persona_id, limit),
            ).fetchall()
            return [dict(row) for row in reversed(rows)]

    def clear_chat_history(self, persona_id: str):
        """Clear chat history for a persona."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "DELETE FROM chat_history WHERE persona_id = ?", (persona_id,)
            )
