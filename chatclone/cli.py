#!/usr/bin/env python3
"""
ChatClone CLI - Command-line interface for creating and managing AI chat personas.
"""

import argparse
import json
import os
import sys


def cmd_create(args):
    """Create a new persona from a chat file."""
    from chatclone.core import parse_chat_file, StyleAnalyzer, generate_system_prompt

    if not os.path.exists(args.file):
        print(f"❌ File not found: {args.file}")
        sys.exit(1)

    print(f"📂 Parsing chat file: {args.file}")
    messages = parse_chat_file(args.file)

    if not messages:
        print("❌ No messages found. Please check the file format.")
        sys.exit(1)

    print(f"✅ Parsed {len(messages)} messages")

    # Determine target sender
    if args.sender:
        target = args.sender
    else:
        sender_counts = {}
        for m in messages:
            sender_counts[m.sender] = sender_counts.get(m.sender, 0) + 1
        target = max(sender_counts, key=sender_counts.get)
        print(f"📊 Top senders:")
        for s, c in sorted(sender_counts.items(), key=lambda x: -x[1])[:5]:
            print(f"   {s}: {c} messages")

    print(f"\n🎯 Analyzing style for: {target}")
    analyzer = StyleAnalyzer(messages)
    profile = analyzer.analyze(target)

    print(f"\n📋 Style Profile for '{target}':")
    print(f"   Total messages: {profile.total_messages}")
    print(f"   Avg message length: {profile.avg_message_length:.1f} chars")
    print(f"   Emoji frequency: {profile.emoji_frequency:.1%}")
    print(f"   Exclamation ratio: {profile.exclamation_ratio:.1%}")
    print(f"   Question ratio: {profile.question_ratio:.1%}")
    print(f"   Formality score: {profile.formality_score:.1%}")
    print(f"   Vocabulary richness: {profile.vocabulary_richness:.1%}")

    if profile.top_emojis:
        print(f"   Top emojis: {' '.join(e for e, _ in profile.top_emojis[:5])}")

    if profile.greeting_words:
        print(f"   Greetings: {', '.join(profile.greeting_words[:5])}")

    prompt = generate_system_prompt(profile, target)

    if args.output:
        output = {
            "name": args.name or target,
            "target_sender": target,
            "message_count": len(messages),
            "style_profile": profile.to_dict(),
            "system_prompt": prompt,
        }
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(output, f, indent=2, ensure_ascii=False)
        print(f"\n💾 Saved to: {args.output}")
    else:
        print(f"\n📝 Generated System Prompt:")
        print("-" * 60)
        print(prompt)
        print("-" * 60)


def cmd_serve(args):
    """Start the Web UI server."""
    try:
        from chatclone.web import create_app
    except ImportError:
        print("❌ Flask is required for the web server. Install with: pip install flask")
        sys.exit(1)

    app = create_app(data_dir=args.data_dir)
    print(f"🚀 ChatClone Web UI starting...")
    print(f"🌐 Access at: http://{args.host}:{args.port}")
    print(f"📂 Data directory: {args.data_dir or 'default'}")
    print(f"⏹️  Press Ctrl+C to stop")
    app.run(host=args.host, port=args.port, debug=args.debug)


def cmd_list(args):
    """List all personas."""
    from chatclone.core import PersonaManager

    mgr = PersonaManager(args.data_dir)
    personas = mgr.list_personas()

    if not personas:
        print("📋 No personas found. Create one with: chatclone create <file>")
        return

    print(f"📋 Found {len(personas)} persona(s):\n")
    for p in personas:
        print(f"   🧬 {p['name']}")
        print(f"      ID: {p['id']}")
        print(f"      Target: {p['target_sender']} | Messages: {p['message_count']} | Platform: {p['platform']}")
        print(f"      Created: {p['created_at']}")
        print()


def cmd_analyze(args):
    """Analyze chat file and show style report."""
    from chatclone.core import parse_chat_file, StyleAnalyzer

    if not os.path.exists(args.file):
        print(f"❌ File not found: {args.file}")
        sys.exit(1)

    messages = parse_chat_file(args.file)
    if not messages:
        print("❌ No messages found.")
        sys.exit(1)

    analyzer = StyleAnalyzer(messages)

    if args.sender:
        profiles = {args.sender: analyzer.analyze(args.sender)}
    else:
        profiles = analyzer.analyze_all_senders()

    for sender, profile in profiles.items():
        print(f"\n{'='*50}")
        print(f"📊 Style Analysis: {sender}")
        print(f"{'='*50}")
        print(json.dumps(profile.to_dict(), indent=2, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(
        prog="chatclone",
        description="🧬 ChatClone - Lightweight AI Chat Persona Training Engine",
    )
    parser.add_argument("-v", "--version", action="version", version="%(prog)s 1.0.0")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Create command
    create_parser = subparsers.add_parser("create", help="Create a new persona")
    create_parser.add_argument("file", help="Path to chat data file")
    create_parser.add_argument("-n", "--name", help="Persona name")
    create_parser.add_argument("-s", "--sender", help="Target sender to mimic")
    create_parser.add_argument("-o", "--output", help="Output JSON file path")

    # Serve command
    serve_parser = subparsers.add_parser("serve", help="Start Web UI server")
    serve_parser.add_argument("--host", default="0.0.0.0", help="Bind host (default: 0.0.0.0)")
    serve_parser.add_argument("-p", "--port", type=int, default=7860, help="Bind port (default: 7860)")
    serve_parser.add_argument("-d", "--data-dir", help="Data directory path")
    serve_parser.add_argument("--debug", action="store_true", help="Enable debug mode")

    # List command
    list_parser = subparsers.add_parser("list", help="List all personas")
    list_parser.add_argument("-d", "--data-dir", help="Data directory path")

    # Analyze command
    analyze_parser = subparsers.add_parser("analyze", help="Analyze chat style")
    analyze_parser.add_argument("file", help="Path to chat data file")
    analyze_parser.add_argument("-s", "--sender", help="Analyze specific sender")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    commands = {
        "create": cmd_create,
        "serve": cmd_serve,
        "list": cmd_list,
        "analyze": cmd_analyze,
    }

    commands[args.command](args)


if __name__ == "__main__":
    main()
