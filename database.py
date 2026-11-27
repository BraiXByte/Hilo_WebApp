"""Persistencia local de Hilo: SQLite hilo.db.

Tablas: profile (una fila), tutorials, chat_messages, user_facts.
Sin dependencias externas: solo sqlite3 de la libreria estandar.
"""
import json
import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hilo.db")

DEFAULT_PROFILE = {
    "name": "Juan",
    "trato": "Juan",
    "age": 68,
    # OJO: no inventar la escolaridad. Se llena en Opciones.
    "escolaridad": "No registrado aún",
    "city": "CDMX",
    "pension": "INAPAM",
    "preference": "Quieres que te hable de manera sencilla y directa, te busque soluciones faciles de cumplir por tu cuenta y cerca de tu domicilio.",
    "important": "Tienes una cuenta en Banco Bienestar donde recibes tu pension, tienes problemas para caminar distancias largas y sueles tomarte la presion cada tercer dia.",
}

# Tutoriales de la pantalla 7 (mismos que en Flutter, lib/data.dart).
DEFAULT_TUTORIALS = [
    {
        "id": "bienestar",
        "title": "¿Cómo retirar dinero con mi tarjeta Bienestar?",
        "question": "donde puedo sacar dinero de mi tarjeta bienestar",
        "steps": [
            "La opción más directa: En cualquier sucursal o cajero automático del Banco del Bienestar, donde retiras sin cobro adicional por comisión.",
            "Otras alternativas: En cajeros de otros bancos o en cajas de supermercados/tiendas participantes, aunque ahí sí suelen cobrar una comisión extra por retiro o consulta.",
            "Tip rápido: Lleva tu tarjeta física y ten a la mano tu NIP; si hay mucha fila en un cajero, revisa si hay otra sucursal cercana en tu alcaldía.",
        ],
        "numbered": False,
    },
    {
        "id": "imss",
        "title": "¿Dónde puedo sacar mis citas en el IMSS?",
        "question": "tengo citas para esta semana?",
        "steps": [
            "Tienes registrada una cita médica de rutina esta semana a las 9:00 a. m. en la Clínica de Medicina Familiar 50 del IMSS.",
            "Lleva identificación oficial vigente (INE, pasaporte o cédula profesional).",
            "Lleva tu Cartilla Nacional de Salud o documento con tu Número de Seguridad Social (NSS).",
            "Lleva tu CURP (en copia o impresa, por si te la solicitan).",
            "Lleva tu comprobante de cita (digital en tu teléfono o impreso, si lo generaste en línea).",
        ],
        "numbered": False,
    },
    {
        "id": "mercado-libre",
        "title": "¿Cómo pedir por Mercado Libre?",
        "question": "como pedir por Mercado Libre",
        "steps": [
            "Busca el producto y revisa que el vendedor tenga buenas calificaciones.",
            "Elige la opción de envío a tu domicilio o a un punto de entrega cercano.",
            "Paga con tu tarjeta o en efectivo en tienda participante, según te convenga.",
            "Guarda tu número de guía para seguir tu pedido sin salir de casa.",
        ],
        "numbered": False,
    },
    {
        "id": "luz",
        "title": "¿Dónde puedo pagar mi recibo de la luz?",
        "question": "donde puedo pagar mi recibo de la luz",
        "steps": [
            "Puedes pagarlo en la app o el portal de CFE con tu número de servicio.",
            "También en tiendas de conveniencia y supermercados participantes.",
            "Lleva tu recibo impreso o el número de servicio a la mano.",
            "Guarda tu comprobante de pago para cualquier aclaración.",
        ],
        "numbered": False,
    },
]


def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """CREATE TABLE IF NOT EXISTS profile (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            name TEXT, trato TEXT, age INTEGER, escolaridad TEXT,
            city TEXT, pension TEXT, preference TEXT, important TEXT)"""
    )
    cur.execute(
        """CREATE TABLE IF NOT EXISTS tutorials (
            id TEXT PRIMARY KEY, title TEXT, question TEXT,
            steps TEXT, numbered INTEGER DEFAULT 0)"""
    )
    cur.execute(
        """CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT, text TEXT, steps TEXT, numbered INTEGER DEFAULT 0,
            closing TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"""
    )
    cur.execute(
        """CREATE TABLE IF NOT EXISTS user_facts (
            id TEXT PRIMARY KEY, text TEXT)"""
    )
    # Perfil por defecto, solo si no existe.
    cur.execute("SELECT COUNT(*) FROM profile")
    if cur.fetchone()[0] == 0:
        p = DEFAULT_PROFILE
        cur.execute(
            "INSERT INTO profile VALUES (1,?,?,?,?,?,?,?,?)",
            (p["name"], p["trato"], p["age"], p["escolaridad"], p["city"],
             p["pension"], p["preference"], p["important"]),
        )
    # Tutoriales por defecto, solo si la tabla esta vacia.
    cur.execute("SELECT COUNT(*) FROM tutorials")
    if cur.fetchone()[0] == 0:
        for t in DEFAULT_TUTORIALS:
            cur.execute(
                "INSERT INTO tutorials VALUES (?,?,?,?,?)",
                (t["id"], t["title"], t["question"],
                 json.dumps(t["steps"], ensure_ascii=False),
                 1 if t["numbered"] else 0),
            )
    conn.commit()
    conn.close()


# --- Perfil ---------------------------------------------------------------
def get_profile():
    conn = _connect()
    row = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
    conn.close()
    if row is None:
        return dict(DEFAULT_PROFILE)
    return dict(row)


def save_profile(data):
    cur_profile = get_profile()
    merged = {**cur_profile, **{k: v for k, v in data.items() if k in cur_profile}}
    if "age" in merged:
        try:
            merged["age"] = int(merged["age"])
        except (TypeError, ValueError):
            merged["age"] = cur_profile["age"]
    conn = _connect()
    conn.execute(
        "INSERT OR REPLACE INTO profile VALUES (1,?,?,?,?,?,?,?,?)",
        (merged["name"], merged["trato"], merged["age"], merged["escolaridad"],
         merged["city"], merged["pension"], merged["preference"], merged["important"]),
    )
    conn.commit()
    conn.close()
    return merged


# --- Tutoriales -----------------------------------------------------------
def _row_to_tutorial(row):
    d = dict(row)
    try:
        d["steps"] = json.loads(d["steps"])
    except (TypeError, ValueError):
        d["steps"] = []
    d["numbered"] = bool(d.get("numbered"))
    return d


def get_tutorials():
    conn = _connect()
    rows = conn.execute("SELECT * FROM tutorials ORDER BY rowid").fetchall()
    conn.close()
    return [_row_to_tutorial(r) for r in rows]


def add_tutorial(title, question, steps, numbered=False):
    import time
    tid = str(int(time.time() * 1000))
    conn = _connect()
    conn.execute(
        "INSERT INTO tutorials VALUES (?,?,?,?,?)",
        (tid, title, question or title,
         json.dumps(list(steps), ensure_ascii=False), 1 if numbered else 0),
    )
    conn.commit()
    conn.close()
    return {"id": tid, "title": title, "question": question or title,
            "steps": list(steps), "numbered": bool(numbered)}


def delete_tutorial(tid):
    conn = _connect()
    cur = conn.execute("DELETE FROM tutorials WHERE id = ?", (tid,))
    conn.commit()
    conn.close()
    return cur.rowcount > 0


# --- Chat -----------------------------------------------------------------
def get_chat_history(limit=20):
    conn = _connect()
    rows = conn.execute(
        "SELECT * FROM chat_messages ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    out = []
    for r in reversed(rows):
        d = dict(r)
        d["steps"] = json.loads(d["steps"]) if d.get("steps") else []
        d["numbered"] = bool(d.get("numbered"))
        out.append(d)
    return out


def save_chat_message(role, text, steps=None, numbered=False, closing=None):
    conn = _connect()
    conn.execute(
        "INSERT INTO chat_messages (role, text, steps, numbered, closing) VALUES (?,?,?,?,?)",
        (role, text, json.dumps(list(steps or []), ensure_ascii=False),
         1 if numbered else 0, closing),
    )
    conn.commit()
    conn.close()


# --- Datos del usuario (user_facts) ---------------------------------------
def get_user_facts():
    conn = _connect()
    rows = conn.execute("SELECT text FROM user_facts").fetchall()
    conn.close()
    return [r["text"] for r in rows]


def add_user_fact(text):
    import time
    fid = str(int(time.time() * 1000))
    conn = _connect()
    conn.execute("INSERT OR IGNORE INTO user_facts VALUES (?,?)", (fid, text))
    conn.commit()
    conn.close()
    return fid
