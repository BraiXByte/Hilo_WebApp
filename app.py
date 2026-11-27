"""Hilo - Asistente Personal Inteligente (web).

Backend Flask + frontend HTML/CSS/JS. Sirve la app y la API REST.
La API KEY de Gemini solo vive en la variable de entorno GEMINI_API_KEY
del servidor; el frontend nunca la ve.

API:
  GET  /                  -> app web (templates/index.html)
  GET  /api/status       -> {online, has_key, model, test}
  GET  /api/profile      -> perfil guardado
  POST /api/profile      -> guarda perfil (JSON)
  GET  /api/chat         -> historial (SQLite)
  POST /api/chat         -> {message} -> respuesta de Gemini u offline
  GET  /api/tutorials    -> tutoriales guardados
  POST /api/tutorials    -> {title, question, steps, numbered}
  DELETE /api/tutorials/<id>
  GET  /api/export       -> JSON con perfil + tutoriales + hechos (migracion)
  POST /api/import       -> importa ese JSON (migracion desde otro telefono)

Modo offline estricto (regla 6 del System Prompt): sin key o sin red,
solo se responde con tutoriales guardados en SQLite.
"""
import os

from flask import Flask, jsonify, render_template, request

import database
import gemini
from prompts import build_master_prompt

app = Flask(__name__)
database.init_db()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/status")
def status():
    return jsonify({
        "online": gemini.has_key(),
        "has_key": gemini.has_key(),
        "model": gemini.FALLBACK_MODELS[0],
        "models": gemini.FALLBACK_MODELS,
        "test": gemini.test_connection() if gemini.has_key() else "Falta GEMINI_API_KEY.",
    })


@app.route("/api/profile", methods=["GET", "POST"])
def profile():
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        return jsonify(database.save_profile(data))
    return jsonify(database.get_profile())


@app.route("/api/chat", methods=["GET", "POST"])
def chat():
    if request.method == "GET":
        return jsonify(database.get_chat_history())
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    if not message:
        return jsonify({"error": "Escribe tu pregunta primero."}), 400

    profile = database.get_profile()
    facts = database.get_user_facts()
    tutorials = database.get_tutorials()
    history_rows = database.get_chat_history(limit=10)
    history = [{"role": ("user" if r["role"] == "user" else "model"),
                "text": r["text"]} for r in history_rows]

    database.save_chat_message("user", message)

    if gemini.has_key():
        master = build_master_prompt(profile, facts, "ONLINE")
        answer, model, _err = gemini.ask_gemini(message, profile, facts, history, master)
        modo = "ONLINE"
    else:
        answer = gemini.offline_answer(message, tutorials)
        model, modo = None, "OFFLINE"

    database.save_chat_message("assistant", answer["intro"],
                               steps=answer["steps"],
                               numbered=answer.get("numbered", False),
                               closing=answer.get("closing"))
    return jsonify({**answer, "model": model, "modo": modo})


@app.route("/api/tutorials", methods=["GET", "POST"])
def tutorials():
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        title = (data.get("title") or "").strip()
        steps = data.get("steps") or []
        if isinstance(steps, str):
            steps = [s.strip() for s in steps.splitlines() if s.strip()]
        if not title or not steps:
            return jsonify({"error": "Falta el título o los pasos."}), 400
        return jsonify(database.add_tutorial(
            title, data.get("question") or title, steps,
            numbered=bool(data.get("numbered", False)))), 201
    return jsonify(database.get_tutorials())


@app.route("/api/tutorials/<tid>", methods=["DELETE"])
def delete_tutorial(tid):
    if database.delete_tutorial(tid):
        return jsonify({"ok": True})
    return jsonify({"error": "Tutorial no encontrado."}), 404


@app.route("/api/export")
def export_data():
    return jsonify({
        "app": "Hilo",
        "profile": database.get_profile(),
        "tutorials": database.get_tutorials(),
        "user_facts": database.get_user_facts(),
        "chat": database.get_chat_history(limit=50),
    })


@app.route("/api/import", methods=["POST"])
def import_data():
    data = request.get_json(silent=True) or {}
    if "profile" in data:
        database.save_profile(data["profile"])
    for t in data.get("tutorials") or []:
        if t.get("title") and t.get("steps"):
            database.add_tutorial(t["title"], t.get("question") or t["title"],
                                  t["steps"], numbered=bool(t.get("numbered")))
    for fact in data.get("user_facts") or []:
        if fact:
            database.add_user_fact(str(fact))
    return jsonify({"ok": True, "profile": database.get_profile(),
                    "tutorials": database.get_tutorials()})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    print("Hilo en http://127.0.0.1:5000  (key configurada: "
          f"{'sí' if gemini.has_key() else 'NO - modo offline'})")
    app.run(host="127.0.0.1", port=port, debug=True)
