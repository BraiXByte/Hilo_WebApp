"""Gemini desde el backend (Python).

La API KEY NUNCA llega al frontend: solo se lee de la variable de
entorno GEMINI_API_KEY en este proceso. Nunca se hardcodea.

Modelos validos para la key de Carlos (de su ListModels):
  gemini-2.5-flash, gemini-flash-latest, gemini-3-flash-preview,
  gemini-2.5-flash-lite, gemini-3.5-flash
NO usar gemini-1.5-flash ni gemini-2.0-flash (retirados, dan 404).

Descubrimiento dinamico: GET /v1beta/models?key=..., filtra los que
soportan generateContent, excluye tts/image/embedding/transcribe/omni,
y prefiere en ese orden: 2.5-flash, flash-latest, 3-flash-preview,
3.5-flash, 2.5-flash-lite. Si falla, usa la lista fija.
Si Gemini devuelve error, se muestra el mensaje real de Google.
"""
import json
import os
import re

import requests

BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

FALLBACK_MODELS = [
    "gemini-2.5-flash",
    "gemini-flash-latest",
    "gemini-3-flash-preview",
    "gemini-3.5-flash",
    "gemini-2.5-flash-lite",
]

PREFERRED = FALLBACK_MODELS[:]  # mismo orden de preferencia

_EXCLUDE = ("tts", "image", "embedding", "transcribe", "omni",
            "lyria", "robotics", "antigravity", "deep-research")


def get_api_key():
    return (os.environ.get("GEMINI_API_KEY") or "").strip()


def has_key():
    key = get_api_key()
    return bool(key) and key != "TU_API_KEY_AQUI"


def discover_models():
    """Lista de modelos generateContent para ESTA key, en orden de preferencia."""
    if not has_key():
        return []
    try:
        res = requests.get(f"{BASE_URL}?key={get_api_key()}", timeout=10)
        if res.status_code != 200:
            return []
        names = []
        for m in res.json().get("models", []):
            methods = m.get("supportedGenerationMethods") or []
            if "generateContent" not in methods:
                continue
            name = (m.get("name") or "").replace("models/", "")
            if not name or any(x in name for x in _EXCLUDE):
                continue
            names.append(name)
        names.sort(key=lambda n: PREFERRED.index(n) if n in PREFERRED else 99)
        return names
    except Exception:
        return []


def _gemini_error_message(body):
    try:
        data = json.loads(body)
        err = data.get("error") or {}
        msg = err.get("message") or ""
        status = err.get("status") or ""
        if msg:
            return f"{status}: {msg}" if status else msg
    except Exception:
        pass
    return body[:200]


def fix_steps_for(status, error):
    lower = (error or "").lower()
    if "free tier is not available" in lower:
        return [
            "Este proyecto no tiene free tier: crear otra key en el MISMO proyecto no lo arregla.",
            "Opción gratis: en AI Studio > Projects, verifica el proyecto con tu teléfono (Verify project), o crea un proyecto nuevo limpio en Google Cloud y crea la key ahí.",
            "Opción segura para la demo: en AI Studio dale a 'Configurar la facturación', vincula una cuenta de facturación y prepaga 5 USD. Para una demo son centavos.",
        ]
    if "generative language api has not been used" in lower or "api not enabled" in lower or "permission_denied" in lower:
        return [
            "Activa la Generative Language API en Google Cloud Console: APIs y servicios > Biblioteca > busca 'Generative Language API' > Habilitar.",
            "Espera 1 o 2 minutos y vuelve a intentarlo.",
            "Si sigue, crea una key nueva en Google AI Studio.",
        ]
    if "api key not valid" in lower or "api_key_invalid" in lower or "api key expired" in lower:
        return [
            "Tu key no es válida o venció. Crea una nueva en Google AI Studio.",
            "En Windows, corre: set GEMINI_API_KEY=TU_KEY  y luego  python app.py",
        ]
    if "not_found" in lower or ("model" in lower and "not found" in lower):
        return [
            "Ese modelo ya no existe en tu proyecto. La app ya prueba gemini-2.5-flash, gemini-flash-latest y gemini-3-flash-preview.",
            "Revisa en AI Studio qué modelo tienes disponible.",
        ]
    if "service_blocked" in lower or "blocked" in lower:
        return [
            "Esa key está bloqueada. Crea una key nueva en AI Studio, sin restricciones de app Android.",
        ]
    return [
        "Revisa que tengas internet.",
        "Revisa que la variable GEMINI_API_KEY esté puesta antes de arrancar el servidor.",
        "Si el error sigue, prueba con otra key en Google AI Studio.",
    ]


def _parse_gemini_text(text, query):
    """Gemini debe devolver JSON; si devuelve texto plano, se convierte a pasos."""
    try:
        data = json.loads(text)
        return {
            "intro": data.get("intro") or "",
            "steps": list(data.get("steps") or []),
            "numbered": bool(data.get("numbered", False)),
            "closing": data.get("closing") or "",
            "tutorialTitle": data.get("tutorialTitle") or query,
        }
    except Exception:
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        steps = []
        for line in lines:
            if line.startswith(("-", "•")) or re.match(r"^\d+[.)]", line):
                steps.append(re.sub(r"^[-•\d.)\s]+", "", line).strip())
        steps = [s for s in steps if s]
        return {
            "intro": lines[0] if lines else text,
            "steps": steps,
            "numbered": False,
            "closing": "¿Quieres que guardemos esto como tutorial?",
            "tutorialTitle": query,
        }


# --- Respuestas locales: solo para modo OFFLINE (regla 6) ------------------
# Son las mismas de Flutter (lib/data.dart). Online NUNCA se usan:
# online responde Gemini, y si Gemini falla se muestra su error real.
def find_canned_answer(query):
    q = query.lower()
    if "licencia" in q:
        return {
            "intro": "¡Qué emoción dar ese paso! En la CDMX lo tienes muy a la mano y es súper sencillo seguir el hilo:",
            "steps": [
                "Reúne tus básicos: Identificación oficial vigente, comprobante de domicilio de la CDMX (no mayor a 3 meses) y tu línea de captura pagada.",
                "Agenda tu cita: Entra al portal de la Secretaría de Movilidad (SEMOVI) con tu Llave CDMX y aparta día y hora en el módulo que más te convenga.",
                "Acude con tus papeles: Lleva todo impreso y en original a tu cita (si es primera vez, considera la evaluación/requisitos vigentes del tipo de licencia que necesites).",
            ],
            "numbered": True,
            "closing": "¿Quieres que guardemos esto como un tutorial para tenerlo listo cuando lo necesites?",
            "tutorialTitle": "¿Cómo tramitar mi licencia de conducir?",
        }
    if "bienestar" in q or "tarjeta" in q or "sacar dinero" in q or "retirar" in q:
        return {
            "intro": "¡Sin comisiones y bien cerquita de ti en la CDMX!",
            "steps": [
                "La opción más directa: En cualquier sucursal o cajero automático del Banco del Bienestar, donde retiras sin cobro adicional por comisión.",
                "Otras alternativas: En cajeros de otros bancos o en cajas de supermercados/tiendas participantes, aunque ahí sí suelen cobrar una comisión extra por retiro o consulta.",
                "Tip rápido: Lleva tu tarjeta física y ten a la mano tu NIP; si hay mucha fila en un cajero, revisa si hay otra sucursal cercana en tu alcaldía.",
            ],
            "numbered": False,
            "closing": "¿Te gustaría guardar estos pasos en Tutoriales para tenerlos listos sin gastar datos?",
            "tutorialTitle": "¿Cómo retirar dinero con mi tarjeta Bienestar?",
        }
    if "cita" in q or "imss" in q or "medica" in q or "medico" in q:
        return {
            "intro": "¡Sí, claro que sí! Tienes registrada una cita médica de rutina esta semana a las 9:00 a. m. en la Clínica de Medicina Familiar 50 del IMSS. Para que llegues con toda calma y sin contratiempos, esta es la lista de documentos que pide el IMSS:",
            "steps": [
                "Identificación oficial vigente (INE, pasaporte o cédula profesional).",
                "Cartilla Nacional de Salud o documento con tu Número de Seguridad Social (NSS).",
                "CURP (en copia o impresa, por si te la solicitan).",
                "Comprobante de cita (digital en tu teléfono o impreso, si lo generaste en línea).",
            ],
            "numbered": False,
            "closing": "¿Quieres que te recuerde este recordatorio y lo guardemos para revisarlo sin conexión antes de salir?",
            "tutorialTitle": "¿Dónde puedo sacar mis citas en el IMSS?",
        }
    if "mercado libre" in q:
        return {
            "intro": "Claro, pedir por Mercado Libre es sencillo si seguimos el hilo paso a paso:",
            "steps": [
                "Busca el producto y revisa las calificaciones del vendedor.",
                "Elige envío a domicilio o a un punto cercano a tu casa.",
                "Paga como te sea más cómodo y guarda tu número de guía.",
            ],
            "numbered": False,
            "closing": "¿Quieres que lo guardemos como tutorial?",
            "tutorialTitle": "¿Cómo pedir por Mercado Libre?",
        }
    if "luz" in q or "recibo" in q or "cfe" in q:
        return {
            "intro": "Tu recibo de la luz lo puedes pagar sin salir lejos de casa:",
            "steps": [
                "En la app o portal de CFE con tu número de servicio.",
                "En tiendas de conveniencia y supermercados participantes.",
                "Lleva tu recibo o tu número de servicio y guarda el comprobante.",
            ],
            "numbered": False,
            "closing": "¿Quieres que lo guardemos como tutorial?",
            "tutorialTitle": "¿Dónde puedo pagar mi recibo de la luz?",
        }
    return None


def offline_answer(query, tutorials):
    """OFFLINE estricto: solo tutoriales guardados. Nada inventado."""
    canned = find_canned_answer(query)
    if canned:
        out = dict(canned)
        out["intro"] = canned["intro"] + " (Te lo muestro sin internet, desde tus tutoriales guardados.)"
        return out
    return {
        "intro": "Estoy sin internet en este momento, así que solo puedo ayudarte con tus tutoriales guardados y tus datos.",
        "steps": [t["title"] for t in tutorials],
        "numbered": False,
        "closing": "Para verificar una noticia o un dato nuevo necesito conexión. ¿Quieres que abramos uno de estos tutoriales?",
        "tutorialTitle": "Modo sin internet",
    }


def ask_gemini(query, profile, user_facts, history, master_prompt):
    """Llama a Gemini. Devuelve (answer_dict, model_usado, error_o_None).

    history: lista de dicts {"role": "user"/"model", "text": ...} (max 10).
    """
    if not has_key():
        return None, None, "Falta GEMINI_API_KEY."

    contents = []
    for m in history[-10:]:
        contents.append({"role": m["role"], "parts": [{"text": m["text"]}]})
    contents.append({"role": "user", "parts": [{"text": query}]})

    models_to_try = list(dict.fromkeys(discover_models() + FALLBACK_MODELS))
    last_error, last_status = "", 0
    for model in models_to_try:
        try:
            res = requests.post(
                f"{BASE_URL}/{model}:generateContent?key={get_api_key()}",
                headers={"Content-Type": "application/json"},
                json={
                    "systemInstruction": {"parts": [{"text": master_prompt}]},
                    "contents": contents,
                    "generationConfig": {
                        "temperature": 0.4,
                        "maxOutputTokens": 900,
                        "responseMimeType": "application/json",
                    },
                },
                timeout=20,
            )
            if res.status_code == 200:
                body = res.json()
                text = body["candidates"][0]["content"]["parts"][0]["text"]
                return _parse_gemini_text(text, query), model, None
            last_status = res.status_code
            last_error = _gemini_error_message(res.text)
            if res.status_code != 404:
                break  # 403/400: otro modelo no lo arregla
        except Exception as e:  # sin red, timeout...
            last_error, last_status = str(e), 0
            break

    answer = {
        "intro": f"No pude conectar con Gemini (error {last_status}). {last_error}",
        "steps": fix_steps_for(last_status, last_error),
        "numbered": False,
        "closing": "¿Quieres que lo intentemos de nuevo?",
        "tutorialTitle": "Error de conexión con Gemini",
    }
    return answer, None, last_error


def test_connection():
    if not has_key():
        return "Falta GEMINI_API_KEY."
    try:
        res = requests.get(f"{BASE_URL}?key={get_api_key()}", timeout=10)
        if res.status_code == 200:
            return "OK: key válida, API activa."
        return f"Error {res.status_code}: {_gemini_error_message(res.text)}"
    except Exception as e:
        return f"Sin conexión: {e}"
