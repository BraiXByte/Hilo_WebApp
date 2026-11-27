# Hilo — Asistente Personal Inteligente (web)

Refactorización del prototipo Flutter/Dart a **HTML/CSS/JS + backend Python (Flask)**.
Hackatón Nacional de Innovación con IA Aplicada · Ingenio Incluyente UVM 2026,
equipo Syntax Error, UVM Campus Reforma. ODS 10 y ODS 11.

Para adultos mayores y personas con poca familiaridad digital, en CDMX.
Lenguaje simple y directo, sin infantilizar, letra grande, móvil primero.

## Qué hay en esta carpeta

```
hilo_web/
├── app.py                  # Flask: sirve la app y la API /api/*
├── gemini.py               # Llamada REST a Gemini (solo backend, la key no sale de aquí)
├── prompts.py              # Master Prompt: System Prompt oficial + placeholders
├── database.py             # SQLite hilo.db: profile, tutorials, chat_messages, user_facts
├── requirements.txt        # Flask, requests
├── templates/index.html    # Las 8 pantallas en una sola app web
├── static/css/style.css    # Claro/oscuro, móvil primero, letra grande
├── static/js/app.js        # Navegación, chat, tutoriales, perfil, localStorage
├── static/img/logo_hilo.png
├── docs/system_prompt_hilo.txt   # System Prompt oficial, tal cual
└── README.md
```

### Las 8 pantallas (en una sola app web)

1. **Home claro** y 2. **Home oscuro**: header HILO + logo, “¿En qué te ayudaré hoy?”,
   input “Inicia la conversación…”, toggle 🌙 Modo Oscuro / ☀️ Modo Claro arriba a la
   derecha, botones Tutoriales / Opciones abajo.
3. **Chat licencia CDMX**: 3 pasos — documentos básicos, cita SEMOVI con Llave CDMX,
   acudir con originales — y oferta de guardar como tutorial.
4. **Chat Tarjeta Bienestar**: sucursales/cajeros Banco del Bienestar sin comisión,
   alternativas con comisión, consejo del NIP y las filas.
5. **Chat citas IMSS**: cita de rutina 9:00 a. m. en Clínica de Medicina Familiar 50
   del IMSS; documentos: INE, Cartilla/NSS, CURP, comprobante de cita.
6. **Menú lateral**: panel azul claro, ✕ para cerrar, Nueva petición, Tutoriales,
   Opciones, Exportar / Importar datos.
7. **Tutoriales**: grid con retirar dinero Bienestar, citas IMSS, pedir por Mercado
   Libre, pagar recibo de la luz; input “Crear un tutorial…”.
8. **Opciones/perfil**: ¿Quién soy? / Lo que prefiero / Lo importante; formulario
   “Cambiar información…” (nombre, trato, edad, escolaridad, ciudad, preferencia,
   importante).

**Onboarding**: al entrar por primera vez pregunta “¿Es la primera vez que
trabajamos juntos?”, con setup de perfil nuevo. Migrar desde otro teléfono se
simplificó a **exportar/importar datos en JSON** (botones en Opciones y en el
menú lateral), sin QR/Bluetooth real.

**Perfil por defecto**: Juan, trato “Juan”, 68 años, CDMX, pensionado INAPAM.
Escolaridad: **“No registrado aún”** (no se inventó). Preferencia: lenguaje
simple y directo, soluciones fáciles cerca de casa. Lo importante: cuenta de
pensión en Banco del Bienestar, dificultad para caminar largas distancias,
se mide la presión arterial cada tercer día.

## Cómo correrlo en Windows

```bat
cd hilo_web
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
set GEMINI_API_KEY=TU_KEY
python app.py
```

Abre http://127.0.0.1:5000 en el navegador.

> **Sin key también arranca**, pero queda en modo **Offline**: solo responde con
> los tutoriales guardados en SQLite y dice que necesita conexión para verificar
> información nueva (regla 6 del System Prompt). La key nunca se escribe en el
> código ni en el frontend: solo va en la variable de entorno `GEMINI_API_KEY`
> del servidor. Si cambias de key, cierra el servidor y vuelve a arrancarlo.

En Linux/macOS es igual, con `python3 -m venv venv`, `source venv/bin/activate`
y `export GEMINI_API_KEY=TU_KEY`.

## API REST

| Método | Ruta | Qué hace |
|---|---|---|
| GET | `/` | App web |
| GET | `/api/status` | `{online, has_key, model, test}` |
| GET/POST | `/api/profile` | Perfil de Juan (GET lo lee, POST lo guarda) |
| GET/POST | `/api/chat` | Historial / enviar mensaje (Gemini u offline) |
| GET/POST | `/api/tutorials` | Listar / crear tutoriales |
| DELETE | `/api/tutorials/<id>` | Borrar un tutorial |
| GET | `/api/export` | JSON con perfil + tutoriales + datos (migración) |
| POST | `/api/import` | Importa ese JSON (migración) |

## Gemini: modelos y errores

El backend llama a `POST https://generativelanguage.googleapis.com/v1beta/models/<modelo>:generateContent?key=...`
con `systemInstruction` = Master Prompt (System Prompt oficial con los
placeholders rellenados), historial de los últimos 10 mensajes, temperatura
0.4 y `responseMimeType: application/json`.

Antes de generar, hace **descubrimiento dinámico**: `GET /v1beta/models?key=...`,
filtra los que soportan `generateContent`, excluye tts/image/embedding/
transcribe/omni, y prefiere en este orden: `gemini-2.5-flash`,
`gemini-flash-latest`, `gemini-3-flash-preview`, `gemini-3.5-flash`,
`gemini-2.5-flash-lite`. Si el descubrimiento falla, usa esa lista fija.
**No se usan `gemini-1.5-flash` ni `gemini-2.0-flash`** (retirados, dan 404).

Si Gemini devuelve error, la app muestra el **mensaje real de Google**
(status + `error.message`), con pasos de arreglo según el caso (free tier no
disponible, API no habilitada, key inválida, modelo no encontrado). No hay
respuestas genéricas inventadas en modo online.

## Memoria real

- **Backend SQLite** (`hilo.db`, se crea solo al arrancar): tablas `profile`,
  `tutorials`, `chat_messages`, `user_facts`. Los tutoriales de ejemplo se
  siembran la primera vez.
- **Frontend localStorage**: perfil, chat y tutoriales se guardan también en
  el navegador (`hilo_profile`, `hilo_chat`, `hilo_tutorials`), para que la
  app siga mostrando lo guardado aunque el servidor no responda.

## Cómo probar (3 preguntas)

1. **“¿Qué puedes hacer?”** — Con key: responde Gemini con el Master Prompt.
   Sin key: modo offline, lista los tutoriales guardados.
2. **“¿Es verdad lo del pterodáctilo en Ciudad Juárez?”** — Debe decir que es
   falso/engañoso, en palabras sencillas (animales extintos hace millones de
   años, imágenes manipuladas, sin fuentes oficiales), por la regla 3 del
   System Prompt.
3. **La misma pregunta en modo avión / sin key** — Debe decir que necesita
   conexión para verificar información nueva y solo ofrecer tutoriales
   guardados. Para probarlo sin apagar el wifi: cierra el servidor
   (`Ctrl+C`), arráncalo sin `set GEMINI_API_KEY` y recarga la página.

También prueba los 3 ejemplos del Home (licencia, Bienestar, IMSS) y el
toggle de modo oscuro, el menú lateral, crear/borrar un tutorial en la
pantalla 7 y cambiar la escolaridad en Opciones.

## Git

```bash
git init
git add .
git commit -m "Hilo web v1 - Flask + HTML/CSS/JS, Gemini, SQLite"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/Hilo.git
git push -u origin main
```

El `.gitignore` ya excluye `venv/`, `__pycache__/`, `*.db` y `.env`.
**Nunca subas tu API KEY a GitHub.**

## Pendiente / limitaciones honestas

- No se pudo hacer una prueba end-to-end con la key real de Carlos en este
  entorno: la key no está aquí (y no debe estarlo) y no hay un servidor
  corriendo con internet verificado. La prueba real es arrancar con
  `set GEMINI_API_KEY=...` en su PC y hacer las 3 preguntas de arriba.
- El APK de Flutter ya no aplica: ahora es una app web. Para probarla en el
  teléfono, abre http://IP-DE-TU-PC:5000 en el navegador del teléfono estando
  en la misma red wifi (el servidor escucha en 127.0.0.1; para eso cambia
  `host="127.0.0.1"` por `host="0.0.0.0"` en `app.py`).
- La migración es exportar/importar JSON, no QR/Bluetooth real (decisión
  simplificada para el hackatón).
