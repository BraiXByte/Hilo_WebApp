"""Master Prompt de Hilo.

Lee el System Prompt oficial tal cual (docs/system_prompt_hilo.txt) y
rellena los placeholders {{nombre_trato}}, {{edad}}, {{escolaridad}},
{{ubicacion}}, {{contexto_usuario}} y {{modo}} con el perfil real guardado.
No se inventa ningun dato: la escolaridad queda en "No registrado aún"
hasta que Juan la llene en Opciones.
"""
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
PROMPT_PATH = os.path.join(_HERE, "docs", "system_prompt_hilo.txt")

_JSON_FORMAT = """
FORMATO TECNICO PARA LA APP (no cambia las reglas de arriba, solo como devolver la respuesta para poder mostrarla en pasos):
Devuelve SOLO este JSON, sin texto fuera de el:
{"intro": "frase cercana de 1-2 lineas", "steps": ["paso 1", "paso 2", "paso 3"], "numbered": true, "closing": "pregunta para guardar como tutorial", "tutorialTitle": "titulo corto con pregunta"}
Usa "numbered": true para tramites con orden, y false para listas de opciones o documentos.
"""


def load_system_prompt():
    with open(PROMPT_PATH, encoding="utf-8") as f:
        return f.read()


def build_master_prompt(profile, user_facts, modo):
    """modo: 'ONLINE' o 'OFFLINE'."""
    contexto_parts = [
        f"Pension: {profile.get('pension', '')}.",
        f"Lo que prefiere: {profile.get('preference', '')}",
        f"Lo importante: {profile.get('important', '')}",
    ]
    if user_facts:
        contexto_parts.append("Datos guardados: " + "; ".join(user_facts))
    contexto = " ".join(contexto_parts)

    trato = profile.get("trato") or profile.get("name", "Juan")
    text = load_system_prompt()
    text = text.replace("{{nombre_trato}}", str(trato))
    text = text.replace("{{edad}}", str(profile.get("age", "")))
    text = text.replace("{{escolaridad}}", str(profile.get("escolaridad", "No registrado aún")))
    text = text.replace("{{ubicacion}}", str(profile.get("city", "CDMX")))
    text = text.replace("{{contexto_usuario}}", contexto)
    text = text.replace("{{modo}}", modo)
    return text + _JSON_FORMAT
