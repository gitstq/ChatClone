"""
Style analysis module - analyzes chat patterns to extract personality traits.
"""

import re
import math
from collections import Counter, defaultdict
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field


@dataclass
class StyleProfile:
    """Represents a user's chat style profile."""

    sender: str = ""
    total_messages: int = 0
    avg_message_length: float = 0.0
    median_message_length: float = 0.0
    emoji_frequency: float = 0.0
    top_emojis: List[Tuple[str, int]] = field(default_factory=list)
    punctuation_style: Dict[str, float] = field(default_factory=dict)
    greeting_words: List[str] = field(default_factory=list)
    closing_words: List[str] = field(default_factory=list)
    common_phrases: List[Tuple[str, int]] = field(default_factory=list)
    time_pattern: Dict[str, int] = field(default_factory=dict)
    exclamation_ratio: float = 0.0
    question_ratio: float = 0.0
    formality_score: float = 0.5  # 0=very casual, 1=very formal
    response_speed: str = "medium"  # fast, medium, slow
    vocabulary_richness: float = 0.0  # unique words / total words

    def to_dict(self) -> Dict:
        return {
            "sender": self.sender,
            "total_messages": self.total_messages,
            "avg_message_length": round(self.avg_message_length, 1),
            "median_message_length": round(self.median_message_length, 1),
            "emoji_frequency": round(self.emoji_frequency, 3),
            "top_emojis": self.top_emojis[:10],
            "punctuation_style": self.punctuation_style,
            "greeting_words": self.greeting_words[:10],
            "closing_words": self.closing_words[:10],
            "common_phrases": self.common_phrases[:15],
            "time_pattern": self.time_pattern,
            "exclamation_ratio": round(self.exclamation_ratio, 3),
            "question_ratio": round(self.question_ratio, 3),
            "formality_score": round(self.formality_score, 2),
            "response_speed": self.response_speed,
            "vocabulary_richness": round(self.vocabulary_richness, 3),
        }


# Common emoji patterns
EMOJI_PATTERN = re.compile(
    "["
    "\U0001F600-\U0001F64F"  # emoticons
    "\U0001F300-\U0001F5FF"  # symbols & pictographs
    "\U0001F680-\U0001F6FF"  # transport & map
    "\U0001F1E0-\U0001F1FF"  # flags
    "\U00002702-\U000027B0"
    "\U000024C2-\U0001F251"
    "\U0001f926-\U0001f937"
    "\U00010000-\U0010ffff"
    "\u2640-\u2642"
    "\u2600-\u2B55"
    "\u200d"
    "\u23cf"
    "\u23e9"
    "\u231a"
    "\ufe0f"
    "\u3030"
    "\u23f3"
    "\u23f0"
    "\u23f1"
    "\u23f2"
    "]+",
    flags=re.UNICODE,
)

# Common greeting patterns
GREETING_WORDS = {
    "hi", "hello", "hey", "yo", "sup", "morning", "evening", "afternoon",
    "greetings", "howdy", "hola", "bonjour", "你好", "早上好", "下午好",
    "晚上好", "嗨", "哈喽", "喂", "在吗", "哈", "嘿", "早", "晚安",
    "good morning", "good evening", "good afternoon", "what's up", "whats up",
}

# Common closing patterns
CLOSING_WORDS = {
    "bye", "goodbye", "see you", "later", "gtg", "gotta go", "night",
    "good night", "take care", "cya", "ttyl", "brb", "再见", "拜拜",
    "晚安", "回头见", "下次聊", "先走了", "88", "886", "拜", "溜了",
}

# Formality indicators
FORMAL_WORDS = {
    "please", "thank you", "thanks", "sincerely", "regards", "dear",
    "appreciate", "certainly", "indeed", "furthermore", "consequently",
    "would you", "could you", "may i", "i would like to",
    "请", "谢谢", "感谢", "麻烦", "辛苦", "您好", "请问",
}

# Casual indicators
CASUAL_WORDS = {
    "lol", "lmao", "haha", "omg", "wtf", "bruh", "ngl", "imo",
    "tbh", "idk", "rn", "tho", "nvm", "smh", "yikes",
    "哈哈", "呵呵", "233", "666", "草", "卧槽", "笑死",
}


class StyleAnalyzer:
    """Analyzes chat messages to build a style profile."""

    def __init__(self, messages: List):
        self.messages = messages

    def analyze(self, target_sender: Optional[str] = None) -> StyleProfile:
        """Analyze messages and return a StyleProfile.

        Args:
            target_sender: If specified, only analyze messages from this sender.
                          If None, analyze all messages.
        """
        if target_sender:
            msgs = [m for m in self.messages if m.sender == target_sender]
        else:
            msgs = self.messages

        if not msgs:
            return StyleProfile(sender=target_sender or "unknown")

        profile = StyleProfile(sender=target_sender or "all")
        profile.total_messages = len(msgs)

        # Message length analysis
        lengths = [len(m.content) for m in msgs]
        profile.avg_message_length = sum(lengths) / len(lengths) if lengths else 0
        sorted_lengths = sorted(lengths)
        mid = len(sorted_lengths) // 2
        profile.median_message_length = (
            sorted_lengths[mid] if len(sorted_lengths) % 2 == 1
            else (sorted_lengths[mid - 1] + sorted_lengths[mid]) / 2
        )

        # Emoji analysis
        emoji_counts = Counter()
        emoji_msgs = 0
        for m in msgs:
            emojis = EMOJI_PATTERN.findall(m.content)
            if emojis:
                emoji_msgs += 1
                for e in "".join(emojis):
                    emoji_counts[e] += 1
        profile.emoji_frequency = emoji_msgs / len(msgs) if msgs else 0
        profile.top_emojis = emoji_counts.most_common(10)

        # Punctuation style
        punct_counts = Counter()
        for m in msgs:
            for ch in m.content:
                if ch in "。，！？!?.~,;；:：…—":
                    punct_counts[ch] += 1
        total_punct = sum(punct_counts.values()) or 1
        profile.punctuation_style = {
            k: round(v / total_punct, 3) for k, v in punct_counts.most_common()
        }

        # Exclamation and question ratios
        excl_count = sum(1 for m in msgs if "!" in m.content or "！" in m.content)
        ques_count = sum(1 for m in msgs if "?" in m.content or "？" in m.content)
        profile.exclamation_ratio = excl_count / len(msgs)
        profile.question_ratio = ques_count / len(msgs)

        # Greeting and closing words
        greeting_counts = Counter()
        closing_counts = Counter()
        for m in msgs:
            words = set(m.content.lower().split())
            for g in GREETING_WORDS:
                if g in words:
                    greeting_counts[g] += 1
            for c in CLOSING_WORDS:
                if c in words:
                    closing_counts[c] += 1
        profile.greeting_words = [w for w, _ in greeting_counts.most_common(10)]
        profile.closing_words = [w for w, _ in closing_counts.most_common(10)]

        # Common phrases (2-4 word n-grams)
        phrase_counts = Counter()
        for m in msgs:
            words = m.content.lower().split()
            for n in range(2, 5):
                for i in range(len(words) - n + 1):
                    phrase = " ".join(words[i : i + n])
                    if len(phrase) > 4:
                        phrase_counts[phrase] += 1
        profile.common_phrases = phrase_counts.most_common(15)

        # Time pattern analysis
        time_counts = defaultdict(int)
        for m in msgs:
            if m.timestamp:
                hour_match = re.search(r"(\d{1,2}):(\d{2})", m.timestamp)
                if hour_match:
                    hour = int(hour_match.group(1))
                    if 6 <= hour < 12:
                        time_counts["morning"] += 1
                    elif 12 <= hour < 18:
                        time_counts["afternoon"] += 1
                    elif 18 <= hour < 22:
                        time_counts["evening"] += 1
                    else:
                        time_counts["night"] += 1
        profile.time_pattern = dict(time_counts)

        # Formality score
        formal_count = 0
        casual_count = 0
        for m in msgs:
            words = set(m.content.lower().split())
            formal_count += len(words & FORMAL_WORDS)
            casual_count += len(words & CASUAL_WORDS)
        total_style = formal_count + casual_count or 1
        profile.formality_score = formal_count / total_style

        # Vocabulary richness (type-token ratio)
        all_words = []
        for m in msgs:
            all_words.extend(m.content.lower().split())
        unique_words = set(all_words)
        profile.vocabulary_richness = len(unique_words) / len(all_words) if all_words else 0

        return profile

    def analyze_all_senders(self) -> Dict[str, StyleProfile]:
        """Analyze style for each unique sender."""
        senders = set(m.sender for m in self.messages)
        return {sender: self.analyze(sender) for sender in senders}


def generate_system_prompt(profile: StyleProfile, target_name: str = "User") -> str:
    """Generate a system prompt for an LLM based on the style profile."""
    prompt_parts = [
        f"You are roleplaying as {target_name}. You must mimic their exact chat style.",
        "",
        "## Style Guidelines:",
        f"- Average message length: {profile.avg_message_length:.0f} characters. "
        f"Keep your responses around this length.",
        f"- Emoji usage rate: {profile.emoji_frequency:.0%} of messages contain emojis.",
    ]

    if profile.top_emojis:
        emoji_str = " ".join(e for e, _ in profile.top_emojis[:5])
        prompt_parts.append(f"- Favorite emojis: {emoji_str}")

    if profile.exclamation_ratio > 0.3:
        prompt_parts.append("- You use exclamations VERY frequently! Be enthusiastic!")
    elif profile.exclamation_ratio < 0.05:
        prompt_parts.append("- You rarely use exclamations. Stay calm and measured.")

    if profile.question_ratio > 0.2:
        prompt_parts.append("- You ask lots of questions. Be curious and inquisitive.")

    if profile.formality_score > 0.6:
        prompt_parts.append("- You speak formally and politely.")
    elif profile.formality_score < 0.3:
        prompt_parts.append("- You speak very casually and informally.")

    if profile.greeting_words:
        prompt_parts.append(f"- Common greetings: {', '.join(profile.greeting_words[:5])}")

    if profile.common_phrases:
        phrases = [p for p, _ in profile.common_phrases[:5]]
        prompt_parts.append(f"- Common phrases you use: {', '.join(phrases)}")

    if profile.time_pattern:
        peak = max(profile.time_pattern, key=profile.time_pattern.get)
        prompt_parts.append(f"- Most active time: {peak}")

    prompt_parts.extend([
        "",
        "## Important Rules:",
        "1. Stay in character at ALL times.",
        "2. Never break character or mention you are an AI.",
        f"3. Your vocabulary richness is {profile.vocabulary_richness:.0%} - "
        "use a similar level of word variety.",
        "4. Match the punctuation style exactly.",
    ])

    return "\n".join(prompt_parts)
