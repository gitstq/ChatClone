"""
Web application module - Flask-based Web UI for ChatClone.
"""

import os
import json
from flask import (
    Flask, render_template, request, jsonify, send_from_directory,
    send_file, abort,
)
from ..core.persona import PersonaManager
from ..core.llm import LLMClient, ChatSession


def create_app(data_dir: str = None, host: str = "0.0.0.0", port: int = 7860) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(
        __name__,
        template_folder=os.path.join(os.path.dirname(__file__), "templates"),
        static_folder=os.path.join(os.path.dirname(__file__), "static"),
    )
    app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024  # 100MB max upload

    persona_mgr = PersonaManager(data_dir)

    # Store active chat sessions
    active_sessions: dict = {}

    def get_session(persona_id: str) -> Optional[ChatSession]:
        """Get or create a chat session for a persona."""
        if persona_id not in active_sessions:
            persona = persona_mgr.get_persona(persona_id)
            if not persona:
                return None
            config = get_llm_config()
            client = LLMClient(
                api_key=config.get("api_key", ""),
                base_url=config.get("base_url", "https://api.openai.com/v1"),
                model=config.get("model", "gpt-3.5-turbo"),
                temperature=config.get("temperature", 0.8),
                max_tokens=config.get("max_tokens", 1024),
            )
            history = persona_mgr.get_chat_history(persona_id)
            msg_history = [
                {"role": h["role"], "content": h["content"]} for h in history
            ]
            active_sessions[persona_id] = ChatSession(
                persona_id=persona_id,
                system_prompt=persona["system_prompt"],
                llm_client=client,
                history=msg_history,
            )
        return active_sessions[persona_id]

    def get_llm_config() -> dict:
        """Get LLM configuration from environment or defaults."""
        config_path = os.path.join(
            persona_mgr.data_dir, "config.json"
        )
        if os.path.exists(config_path):
            with open(config_path, "r") as f:
                return json.load(f)
        return {
            "api_key": os.environ.get("OPENAI_API_KEY", ""),
            "base_url": os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
            "model": os.environ.get("OPENAI_MODEL", "gpt-3.5-turbo"),
            "temperature": 0.8,
            "max_tokens": 1024,
        }

    # ---- Routes ----

    @app.route("/")
    def index():
        """Main page."""
        personas = persona_mgr.list_personas()
        config = get_llm_config()
        return render_template(
            "index.html",
            personas=personas,
            config=config,
        )

    @app.route("/api/personas", methods=["GET"])
    def api_list_personas():
        """List all personas."""
        personas = persona_mgr.list_personas()
        return jsonify({"success": True, "personas": personas})

    @app.route("/api/personas", methods=["POST"])
    def api_create_persona():
        """Create a new persona from uploaded file."""
        if "file" not in request.files:
            return jsonify({"success": False, "error": "No file uploaded"}), 400

        file = request.files["file"]
        if not file.filename:
            return jsonify({"success": False, "error": "No file selected"}), 400

        name = request.form.get("name", file.filename)
        target_sender = request.form.get("target_sender", "").strip() or None
        description = request.form.get("description", "").strip()

        # Save uploaded file temporarily
        upload_dir = persona_mgr.data_dir / "uploads"
        upload_dir.mkdir(parents=True, exist_ok=True)
        file_path = upload_dir / file.filename
        file.save(str(file_path))

        try:
            persona = persona_mgr.create_persona(
                name=name,
                file_path=str(file_path),
                target_sender=target_sender,
                description=description,
            )
            return jsonify({"success": True, "persona": persona})
        except ValueError as e:
            return jsonify({"success": False, "error": str(e)}), 400
        except Exception as e:
            return jsonify({"success": False, "error": f"Failed to create persona: {str(e)}"}), 500

    @app.route("/api/personas/<persona_id>", methods=["GET"])
    def api_get_persona(persona_id: str):
        """Get persona details."""
        persona = persona_mgr.get_persona(persona_id)
        if not persona:
            return jsonify({"success": False, "error": "Persona not found"}), 404
        return jsonify({"success": True, "persona": persona})

    @app.route("/api/personas/<persona_id>", methods=["DELETE"])
    def api_delete_persona(persona_id: str):
        """Delete a persona."""
        if persona_mgr.delete_persona(persona_id):
            active_sessions.pop(persona_id, None)
            return jsonify({"success": True})
        return jsonify({"success": False, "error": "Persona not found"}), 404

    @app.route("/api/personas/<persona_id>/messages", methods=["GET"])
    def api_get_messages(persona_id: str):
        """Get sample messages for a persona."""
        sender = request.args.get("sender", "").strip() or None
        limit = request.args.get("limit", 50, type=int)
        messages = persona_mgr.get_sample_messages(persona_id, sender, limit)
        return jsonify({"success": True, "messages": messages})

    @app.route("/api/personas/<persona_id>/chat", methods=["POST"])
    def api_chat(persona_id: str):
        """Send a message to a persona and get response."""
        data = request.get_json()
        if not data or "message" not in data:
            return jsonify({"success": False, "error": "No message provided"}), 400

        session = get_session(persona_id)
        if not session:
            return jsonify({"success": False, "error": "Persona not found"}), 404

        user_message = data["message"]
        try:
            response = session.send_message(user_message)
            persona_mgr.save_chat_message(persona_id, "user", user_message)
            persona_mgr.save_chat_message(persona_id, "assistant", response)
            return jsonify({"success": True, "response": response})
        except Exception as e:
            return jsonify({"success": False, "error": str(e)}), 500

    @app.route("/api/personas/<persona_id>/history", methods=["GET"])
    def api_get_history(persona_id: str):
        """Get chat history."""
        limit = request.args.get("limit", 100, type=int)
        history = persona_mgr.get_chat_history(persona_id, limit)
        return jsonify({"success": True, "history": history})

    @app.route("/api/personas/<persona_id>/history", methods=["DELETE"])
    def api_clear_history(persona_id: str):
        """Clear chat history."""
        persona_mgr.clear_chat_history(persona_id)
        active_sessions.pop(persona_id, None)
        return jsonify({"success": True})

    @app.route("/api/config", methods=["GET"])
    def api_get_config():
        """Get current LLM configuration."""
        config = get_llm_config()
        # Mask API key for security
        if config.get("api_key"):
            key = config["api_key"]
            config["api_key_masked"] = key[:8] + "..." + key[-4:] if len(key) > 12 else "***"
        else:
            config["api_key_masked"] = ""
        config.pop("api_key", None)
        return jsonify({"success": True, "config": config})

    @app.route("/api/config", methods=["POST"])
    def api_set_config():
        """Update LLM configuration."""
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "error": "No config data"}), 400

        config = get_llm_config()
        if "api_key" in data and data["api_key"]:
            config["api_key"] = data["api_key"]
        if "base_url" in data:
            config["base_url"] = data["base_url"]
        if "model" in data:
            config["model"] = data["model"]
        if "temperature" in data:
            config["temperature"] = float(data["temperature"])
        if "max_tokens" in data:
            config["max_tokens"] = int(data["max_tokens"])

        config_path = persona_mgr.data_dir / "config.json"
        with open(config_path, "w") as f:
            json.dump(config, f, indent=2, ensure_ascii=False)

        # Clear all active sessions to apply new config
        active_sessions.clear()

        return jsonify({"success": True, "message": "Configuration updated"})

    @app.route("/api/test-connection", methods=["POST"])
    def api_test_connection():
        """Test the LLM API connection."""
        config = get_llm_config()
        client = LLMClient(
            api_key=config.get("api_key", ""),
            base_url=config.get("base_url", "https://api.openai.com/v1"),
            model=config.get("model", "gpt-3.5-turbo"),
        )
        result = client.test_connection()
        return jsonify(result)

    @app.route("/api/personas/<persona_id>/senders", methods=["GET"])
    def api_get_senders(persona_id: str):
        """Get list of unique senders in a persona's messages."""
        messages = persona_mgr.get_sample_messages(persona_id, limit=10000)
        senders = list(set(m["sender"] for m in messages))
        sender_counts = {}
        for m in messages:
            sender_counts[m["sender"]] = sender_counts.get(m["sender"], 0) + 1
        sorted_senders = sorted(
            [{"name": s, "count": sender_counts[s]} for s in senders],
            key=lambda x: x["count"],
            reverse=True,
        )
        return jsonify({"success": True, "senders": sorted_senders})

    return app
