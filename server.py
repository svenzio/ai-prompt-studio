"""
ai-prompt-studio
Prototype d'application d'IA générative (Backend API REST Python + Frontend JavaScript).
Permet de tester des templates de prompts métier, d'appeler un service LLM compatible OpenAI
(via variable d'environnement OPENAI_API_KEY) ou un moteur local de démonstration,
et d'historiser les essais dans SQLite.
"""

import json
import os
import re
import sqlite3
import urllib.error
import urllib.request
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
DB_PATH = BASE_DIR / "history.db"

PROMPT_TEMPLATES = {
    "synthese": {
        "label": "Synthèse opérationnelle",
        "description": "Résume un texte métier en points clés actionnables.",
        "system": "Tu es un assistant métier concis. Résume le texte en 3 à 5 puces claires.",
        "template": "Résume le contenu suivant en points clés pour une équipe projet :\n\n{text}",
    },
    "actions": {
        "label": "Extraction d'actions",
        "description": "Extrait les tâches, risques et prochaines étapes d'un compte rendu.",
        "system": "Tu extrais uniquement les actions concrètes et points d'attention.",
        "template": "Identifie les actions à mener et points de vigilance dans ce texte :\n\n{text}",
    },
    "documentation": {
        "label": "Documentation technique",
        "description": "Structure une note technique claire (objectif, usage, bonnes pratiques).",
        "system": "Tu rédiges une documentation technique claire, structurée en Markdown.",
        "template": "Transforme ces notes brutes en fiche de bonnes pratiques claire :\n\n{text}",
    },
    "reformulation": {
        "label": "Reformulation professionnelle",
        "description": "Rend un message plus clair, synthétique et professionnel.",
        "system": "Tu reformules le message en français professionnel, direct et bienveillant.",
        "template": "Reformule ce message de façon claire et professionnelle :\n\n{text}",
    },
}


def build_prompt(template_id: str, user_text: str) -> tuple[str, str]:
    """Construit le prompt système et le prompt utilisateur à partir d'un template."""
    if template_id not in PROMPT_TEMPLATES:
        raise ValueError(f"Template inconnu : {template_id}")
    cleaned = user_text.strip()
    if not cleaned:
        raise ValueError("Le texte d'entrée ne peut pas être vide.")
    tpl = PROMPT_TEMPLATES[template_id]
    return tpl["system"], tpl["template"].format(text=cleaned)


def generate_local_demo(template_id: str, user_text: str) -> str:
    """Moteur local hors-ligne permettant de tester le prototype sans clé API."""
    sentences = [
        s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", user_text.strip()) if s.strip()
    ]
    top_points = sentences[:4] if sentences else [user_text.strip()]

    if template_id == "synthese":
        bullets = "\n".join(f"- {pt}" for pt in top_points)
        return f"Synthèse (mode démo local) :\n{bullets}"
    if template_id == "actions":
        bullets = "\n".join(f"- [ ] Vérifier et traiter : {pt}" for pt in top_points)
        return f"Actions extraites (mode démo local) :\n{bullets}"
    if template_id == "documentation":
        bullets = "\n".join(f"- {pt}" for pt in top_points)
        return (
            "## Fiche technique (mode démo local)\n"
            f"**Points clés :**\n{bullets}\n\n"
            "**Bonne pratique :** valider le résultat sur un jeu d'essai avant diffusion."
        )
    joined = " ".join(top_points)
    return f"Proposition reformulée (mode démo local) :\nBonjour,\n\n{joined}\n\nCordialement."


def call_llm_api(system_prompt: str, user_prompt: str) -> tuple[str, str]:
    """Appelle un endpoint OpenAI-compatible si OPENAI_API_KEY est défini."""
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return "", "demo"

    api_base = os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    payload = json.dumps(
        {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.3,
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        f"{api_base}/chat/completions",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            content = data["choices"][0]["message"]["content"].strip()
            return content, f"api:{model}"
    except (urllib.error.URLError, KeyError, IndexError) as exc:
        raise RuntimeError(f"Erreur lors de l'appel au service IA : {exc}") from exc


def init_db(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Initialise la table SQLite d'historique des générations."""
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS generations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            template_id TEXT NOT NULL,
            mode TEXT NOT NULL,
            input_text TEXT NOT NULL,
            prompt_sent TEXT NOT NULL,
            output_text TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def log_generation(
    db_path: Path,
    template_id: str,
    mode: str,
    input_text: str,
    prompt_sent: str,
    output_text: str,
) -> dict:
    """Enregistre un essai dans SQLite et retourne l'entrée créée."""
    created_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    conn = init_db(db_path)
    try:
        cur = conn.execute(
            """
            INSERT INTO generations (created_at, template_id, mode, input_text, prompt_sent, output_text)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (created_at, template_id, mode, input_text, prompt_sent, output_text),
        )
        conn.commit()
        entry_id = cur.lastrowid
    finally:
        conn.close()

    return {
        "id": entry_id,
        "created_at": created_at,
        "template_id": template_id,
        "mode": mode,
        "prompt_sent": prompt_sent,
        "output_text": output_text,
    }


def fetch_history(db_path: Path = DB_PATH, limit: int = 10) -> list[dict]:
    """Retourne les dernières générations enregistrées."""
    conn = init_db(db_path)
    try:
        rows = conn.execute(
            """
            SELECT id, created_at, template_id, mode, input_text, output_text
            FROM generations
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    finally:
        conn.close()

    return [
        {
            "id": r[0],
            "created_at": r[1],
            "template_id": r[2],
            "mode": r[3],
            "input_text": r[4],
            "output_text": r[5],
        }
        for r in rows
    ]


def handle_generate(template_id: str, user_text: str, db_path: Path = DB_PATH) -> dict:
    """Orchestre la construction du prompt, l'appel IA (ou démo) et la sauvegarde."""
    system_prompt, user_prompt = build_prompt(template_id, user_text)
    output_text, mode = call_llm_api(system_prompt, user_prompt)
    if mode == "demo":
        output_text = generate_local_demo(template_id, user_text)
    return log_generation(db_path, template_id, mode, user_text.strip(), user_prompt, output_text)


class PromptStudioHandler(BaseHTTPRequestHandler):
    """Serveur HTTP minimal servant l'interface JS et les routes API JSON."""

    db_path = DB_PATH

    def _send_json(self, payload: dict | list, status: int = HTTPStatus.OK) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _send_static(self, filename: str, content_type: str) -> None:
        target = STATIC_DIR / filename
        if not target.is_file():
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        raw = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            self._send_static("index.html", "text/html; charset=utf-8")
        elif self.path == "/app.js":
            self._send_static("app.js", "application/javascript; charset=utf-8")
        elif self.path == "/style.css":
            self._send_static("style.css", "text/css; charset=utf-8")
        elif self.path == "/api/templates":
            self._send_json(
                {
                    "templates": PROMPT_TEMPLATES,
                    "api_configured": bool(os.getenv("OPENAI_API_KEY", "").strip()),
                }
            )
        elif self.path == "/api/history":
            self._send_json({"history": fetch_history(self.db_path)})
        else:
            self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        if self.path != "/api/generate":
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(length).decode("utf-8")
        try:
            body = json.loads(raw_body)
            result = handle_generate(
                template_id=body.get("template_id", ""),
                user_text=body.get("text", ""),
                db_path=self.db_path,
            )
            self._send_json(result, HTTPStatus.OK)
        except ValueError as err:
            self._send_json({"error": str(err)}, HTTPStatus.BAD_REQUEST)
        except RuntimeError as err:
            self._send_json({"error": str(err)}, HTTPStatus.BAD_GATEWAY)


def main() -> None:
    port = int(os.getenv("PORT", "8000"))
    init_db(DB_PATH).close()
    server = ThreadingHTTPServer(("127.0.0.1", port), PromptStudioHandler)
    mode = "API LLM configurée" if os.getenv("OPENAI_API_KEY") else "Mode démo local"
    print(f"AI Prompt Studio démarré sur http://127.0.0.1:{port} ({mode})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nArrêt du serveur.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
