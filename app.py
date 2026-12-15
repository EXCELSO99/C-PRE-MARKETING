import os
from datetime import datetime, timezone
from flask import Flask, jsonify, make_response, redirect, render_template_string, request, url_for

app = Flask(__name__)
# --- SESIÓN PERMANENTE ENTRE ACTUALIZACIONES ---
from datetime import timedelta as _td_sess
import os as _os_sess
from flask import session as _fl_sess

_APP_SECRET = (
    _os_sess.environ.get("CPRE_SECRET_KEY")
    or _os_sess.environ.get("SECRET_KEY")
    or "cpre-persistencia-sesion-fija-2026"
)
app.secret_key = _APP_SECRET
app.config["SECRET_KEY"] = _APP_SECRET
app.config["PERMANENT_SESSION_LIFETIME"] = _td_sess(days=3650)
app.config["SESSION_REFRESH_EACH_REQUEST"] = True
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = _os_sess.environ.get("RENDER", "").lower() == "true"

@app.before_request
def _renovar_sesion_activa():
    try:
        if any(k in _fl_sess for k in ("user", "user_id", "username", "email", "logged_in", "auth_user")):
            _fl_sess.permanent = True
            _fl_sess.modified = True
    except Exception:
        pass

# Configuración segura respaldada por variables de entorno en Render
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "cpre_marketing_dev_secret_key")
app.config["GOOGLE_API_KEY"] = os.environ.get("GOOGLE_API_KEY", "")
app.config["TERMS_VERSION"] = "1.0.0"
app.config["NEWS_REFRESH_HOURS"] = 3.5

# Estado inicial en memoria para validación rápida antes de conectar base de datos
APP_STATE = {
    "app_name": "C-PRE Marketing",
    "version": "1.0.0-stage1",
    "accepted_sessions": set(),
    "featured_visuals": {
        "welcome_style": "floating_card",
        "palette": "white_blue_red",
        "sparks": ["yellow", "blue", "red"],
    },
}

BASE_STYLES = """
<style>
  :root {
    --bg-white: #FFFFFF;
    --accent-blue: #0052CC;
    --accent-red: #D92D20;
    --spark-yellow: #FACC15;
    --spark-blue: #2563EB;
    --spark-red: #EF4444;
    --text-main: #111827;
    --text-muted: #4B5563;
    --border-soft: #E5E7EB;
  }

  * {
    box-sizing: border-box;
    margin: 0;
    padding: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  }

  body {
    background-color: var(--bg-white);
    color: var(--text-main);
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    overflow-x: hidden;
    position: relative;
  }

  /* Destellos dinámicos tricolor flotantes */
  .spark {
    position: fixed;
    width: 190px;
    height: 190px;
    border-radius: 50%;
    filter: blur(68px);
    opacity: 0.22;
    pointer-events: none;
    z-index: 0;
    animation: floatSpark 7s ease-in-out infinite alternate;
  }

  .spark.yellow {
    background: var(--spark-yellow);
    top: 8%;
    left: -50px;
  }

  .spark.blue {
    background: var(--spark-blue);
    top: 42%;
    right: -50px;
    animation-delay: 2s;
  }

  .spark.red {
    background: var(--spark-red);
    bottom: 12%;
    left: 25%;
    animation-delay: 4s;
  }

  @keyframes floatSpark {
    0% { transform: translateY(0px) scale(0.95); }
    100% { transform: translateY(-18px) scale(1.12); }
  }

  /* Encabezado superior con acento azul y buscador arriba a la derecha */
  .top-header {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    height: 60px;
    background: rgba(255, 255, 255, 0.96);
    backdrop-filter: blur(10px);
    border-bottom: 3px solid var(--accent-blue);
    padding: 0 14px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    z-index: 100;
  }

  .brand-title {
    font-size: 1.05rem;
    font-weight: 800;
    color: var(--accent-blue);
    letter-spacing: -0.3px;
    white-space: nowrap;
  }

  .brand-title span {
    color: var(--accent-red);
  }

  .search-box {
    flex: 0 1 165px;
    display: flex;
    align-items: center;
  }

  .search-box input {
    width: 100%;
    padding: 7px 12px;
    border-radius: 999px;
    border: 1.5px solid var(--border-soft);
    font-size: 0.85rem;
    color: var(--text-main);
    background: #F9FAFB;
    outline: none;
    transition: border-color 0.2s ease, background-color 0.2s ease;
  }

  .search-box input:focus {
    border-color: var(--accent-blue);
    background: var(--bg-white);
  }

  /* Área principal */
  .main-stage {
    position: relative;
    z-index: 1;
    flex: 1;
    margin-top: 60px;
    margin-bottom: 74px;
    padding: 18px 14px;
    display: flex;
    flex-direction: column;
    gap: 16px;
  }

  .floating-panel {
    background: rgba(255, 255, 255, 0.92);
    backdrop-filter: blur(12px);
    border: 1px solid var(--border-soft);
    border-radius: 18px;
    padding: 18px;
    box-shadow: 0 10px 28px rgba(17, 24, 39, 0.07);
    animation: popIn 0.35s ease-out;
  }

  @keyframes popIn {
    from { opacity: 0; transform: translateY(10px) scale(0.98); }
    to { opacity: 1; transform: translateY(0) scale(1); }
  }

  .badge-row {
    display: inline-flex;
    gap: 8px;
    margin-bottom: 10px;
    flex-wrap: wrap;
  }

  .pill-blue {
    background: rgba(0, 82, 204, 0.1);
    color: var(--accent-blue);
    font-size: 0.75rem;
    font-weight: 700;
    padding: 4px 10px;
    border-radius: 999px;
  }

  .pill-red {
    background: rgba(217, 45, 32, 0.1);
    color: var(--accent-red);
    font-size: 0.75rem;
    font-weight: 700;
    padding: 4px 10px;
    border-radius: 999px;
  }

  h1, h2 {
    color: var(--text-main);
    margin-bottom: 8px;
  }

  h1 {
    font-size: 1.3rem;
    line-height: 1.25;
  }

  h2 {
    font-size: 1.05rem;
  }

  p {
    color: var(--text-muted);
    font-size: 0.92rem;
    line-height: 1.5;
  }

  .policy-box {
    margin-top: 12px;
    padding: 12px;
    border-radius: 12px;
    background: #F9FAFB;
    border-left: 4px solid var(--accent-red);
    font-size: 0.85rem;
    color: var(--text-muted);
  }

  .policy-box a {
    color: var(--accent-blue);
    font-weight: 700;
    text-decoration: none;
  }

  .checkbox-line {
    margin-top: 14px;
    display: flex;
    align-items: flex-start;
    gap: 10px;
    font-size: 0.88rem;
    color: var(--text-main);
  }

  .checkbox-line input {
    margin-top: 3px;
    width: 17px;
    height: 17px;
    accent-color: var(--accent-blue);
  }

  .btn-primary {
    margin-top: 16px;
    width: 100%;
    padding: 12px 16px;
    border: none;
    border-radius: 12px;
    background: linear-gradient(90deg, var(--accent-blue), var(--accent-red));
    color: var(--bg-white);
    font-size: 0.95rem;
    font-weight: 700;
    cursor: pointer;
    box-shadow: 0 6px 16px rgba(0, 82, 204, 0.22);
  }

  /* Barra inferior anclada con acento rojo */
  .bottom-dock {
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    height: 62px;
    background: rgba(255, 255, 255, 0.96);
    backdrop-filter: blur(10px);
    border-top: 3px solid var(--accent-red);
    display: flex;
    align-items: center;
    justify-content: space-around;
    padding: 0 6px;
    z-index: 100;
  }

  .dock-btn {
    text-decoration: none;
    color: var(--text-muted);
    font-size: 0.72rem;
    font-weight: 600;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 3px;
    padding: 6px 8px;
    border-radius: 10px;
  }

  .dock-btn.active {
    color: var(--accent-blue);
    background: rgba(0, 82, 204, 0.08);
    font-weight: 700;
  }
</style>
"""

PRIVACY_GATE_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>C-PRE Marketing | Privacidad y Términos</title>
  """ + BASE_STYLES + """
</head>
<body>
  <div class="spark yellow"></div>
  <div class="spark blue"></div>
  <div class="spark red"></div>

  <header class="top-header">
    <div class="brand-title">C-PRE <span>MARKETING</span></div>
    <form class="search-box" action="/search" method="get">
      <input type="search" name="q" placeholder="Buscar..." aria-label="Buscar">
    </form>
  </header>

  <main class="main-stage">
    <section class="floating-panel">
      <div class="badge-row">
        <span class="pill-blue">ETAPA 1 · BASE</span>
        <span class="pill-red">PRIVACIDAD OBLIGATORIA</span>
      </div>
      <h1>Bienvenido a C-PRE Marketing</h1>
      <p>
        Antes de iniciar sesión o conectar tus cuentas sociales, revisa y acepta nuestras
        políticas de privacidad y términos de uso.
      </p>

      <div class="policy-box">
        Protegemos los datos de tu sesión y nunca exponemos claves privadas en el navegador.
        Consulta el texto completo en <a href="/legal/privacy">Política de Privacidad</a> y
        <a href="/legal/terms">Términos de Uso</a> (versión {{ terms_version }}).
      </div>

      <form action="/accept-terms" method="post">
        <label class="checkbox-line">
          <input type="checkbox" name="accept_terms" value="yes" required>
          <span>Acepto la Política de Privacidad y los Términos de Uso de C-PRE Marketing.</span>
        </label>
        <button type="submit" class="btn-primary">Continuar al acceso</button>
      </form>
    </section>
  </main>

  <nav class="bottom-dock">
    <a href="/" class="dock-btn active"><span>Inicio</span></a>
    <a href="/roulette" class="dock-btn"><span>Ruleta</span></a>
    <a href="/studio" class="dock-btn"><span>Estudio</span></a>
    <a href="/profe-web" class="dock-btn"><span>Profe Web</span></a>
    <a href="/profile" class="dock-btn"><span>Perfil</span></a>
  </nav>
</body>
</html>
"""

LEGAL_DOC_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>{{ doc_title }} | C-PRE Marketing</title>
  """ + BASE_STYLES + """
</head>
<body>
  <div class="spark yellow"></div>
  <div class="spark blue"></div>
  <div class="spark red"></div>

  <header class="top-header">
    <div class="brand-title">C-PRE <span>MARKETING</span></div>
    <form class="search-box" action="/search" method="get">
      <input type="search" name="q" placeholder="Buscar..." aria-label="Buscar">
    </form>
  </header>

  <main class="main-stage">
    <section class="floating-panel">
      <div class="badge-row">
        <span class="pill-blue">DOCUMENTACIÓN LEGAL</span>
        <span class="pill-red">v{{ terms_version }}</span>
      </div>
      <h1>{{ doc_title }}</h1>
      <p>{{ doc_body }}</p>
      <a href="/" style="display:inline-block; margin-top:14px; color:#0052CC; font-weight:700; text-decoration:none;">
        ← Volver a la pantalla inicial
      </a>
    </section>
  </main>

  <nav class="bottom-dock">
    <a href="/" class="dock-btn active"><span>Inicio</span></a>
    <a href="/roulette" class="dock-btn"><span>Ruleta</span></a>
    <a href="/studio" class="dock-btn"><span>Estudio</span></a>
    <a href="/profe-web" class="dock-btn"><span>Profe Web</span></a>
    <a href="/profile" class="dock-btn"><span>Perfil</span></a>
  </nav>
</body>
</html>
"""


def get_client_token() -> str:
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "local").split(",")[0].strip()
    ua = request.headers.get("User-Agent", "unknown")[:60]
    return f"{ip}|{ua}"


def has_accepted_terms() -> bool:
    cookie_val = request.cookies.get("cpre_terms_ok", "")
    return cookie_val == app.config["TERMS_VERSION"] or get_client_token() in APP_STATE["accepted_sessions"]


@app.route("/")
def entry_point():
    if not has_accepted_terms():
        return render_template_string(
            PRIVACY_GATE_TEMPLATE,
            terms_version=app.config["TERMS_VERSION"],
        )
    if "/auth" in {rule.rule for rule in app.url_map.iter_rules()}:
        return redirect(url_for("auth_hub"))
    return jsonify({
        "status": "ok",
        "stage": 1,
        "message": "Privacidad aceptada. Listo para continuar con las siguientes etapas de C-PRE Marketing.",
    })


@app.post("/accept-terms")
def accept_terms():
    if not request.form.get("accept_terms"):
        return redirect(url_for("entry_point"))
    APP_STATE["accepted_sessions"].add(get_client_token())
    target = url_for("auth_hub") if "/auth" in {rule.rule for rule in app.url_map.iter_rules()} else url_for("entry_point")
    resp = make_response(redirect(target))
    resp.set_cookie(
        "cpre_terms_ok",
        app.config["TERMS_VERSION"],
        max_age=60 * 60 * 24 * 30,
        httponly=True,
        samesite="Lax",
    )
    return resp


@app.get("/legal/privacy")
def legal_privacy():
    return render_template_string(
        LEGAL_DOC_TEMPLATE,
        doc_title="Política de Privacidad",
        doc_body=(
            "C-PRE Marketing utiliza los datos estrictamente necesarios para autenticar tu sesión, "
            "mostrar contenido relevante y operar herramientas como Profe Web o la ruleta. "
            "Las credenciales sensibles y API keys se gestionan del lado del servidor."
        ),
        terms_version=app.config["TERMS_VERSION"],
    )


@app.get("/legal/terms")
def legal_terms():
    return render_template_string(
        LEGAL_DOC_TEMPLATE,
        doc_title="Términos de Uso",
        doc_body=(
            "Al utilizar C-PRE Marketing te comprometes a publicar contenido propio o autorizado, "
            "respetar las normas de moderación de la comunidad y usar la plataforma de forma responsable."
        ),
        terms_version=app.config["TERMS_VERSION"],
    )


@app.get("/api/health")
def api_health():
    return jsonify({
        "status": "healthy",
        "app": APP_STATE["app_name"],
        "version": APP_STATE["version"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }), 200
import hashlib
import re

# Registro de usuarios en memoria para esta etapa (luego se conectará a persistencia/BD)
USERS_STORE = {}

FEDERATED_PROVIDERS = [
    {
        "id": "tiktok",
        "name": "TikTok",
        "subtitle": "Conecta tu cuenta creadora",
        "icon_type": "tiktok",
    },
    {
        "id": "instagram",
        "name": "Instagram",
        "subtitle": "Sincroniza perfil y reels",
        "icon_type": "instagram",
    },
    {
        "id": "chrome",
        "name": "Chrome",
        "subtitle": "Acceso rápido con navegador",
        "icon_type": "chrome",
    },
    {
        "id": "github",
        "name": "GitHub",
        "subtitle": "Vincula repositorios y scripts",
        "icon_type": "github",
    },
    {
        "id": "youtube",
        "name": "YouTube",
        "subtitle": "Conecta canal y métricas",
        "icon_type": "youtube",
    },
    {
        "id": "facebook",
        "name": "Facebook",
        "subtitle": "Conecta páginas y audiencia",
        "icon_type": "facebook_3d",
    },
]

AUTH_STYLES = """
<style>
  .auth-card {
    background: rgba(255, 255, 255, 0.94);
    backdrop-filter: blur(12px);
    border: 1px solid var(--border-soft);
    border-radius: 20px;
    padding: 18px;
    box-shadow: 0 12px 30px rgba(17, 24, 39, 0.08);
    animation: popIn 0.35s ease-out;
  }

  .auth-header-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 10px;
  }

  .session-pill {
    font-size: 0.75rem;
    font-weight: 700;
    padding: 5px 10px;
    border-radius: 999px;
    background: #F3F4F6;
    color: var(--text-main);
  }

  .session-pill.logged {
    background: rgba(0, 82, 204, 0.12);
    color: var(--accent-blue);
  }

  .providers-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 12px;
    margin-top: 14px;
  }

  .provider-btn {
    width: 100%;
    text-align: left;
    background: #0B0D10;
    color: #FFFFFF;
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 16px;
    padding: 12px;
    display: flex;
    align-items: center;
    gap: 10px;
    cursor: pointer;
    box-shadow: 0 8px 20px rgba(0, 0, 0, 0.16);
    transition: transform 0.18s ease, border-color 0.18s ease;
  }

  .provider-btn:active {
    transform: scale(0.97);
    border-color: var(--accent-blue);
  }

  .provider-icon-wrap {
    width: 44px;
    height: 44px;
    border-radius: 12px;
    background: #050608;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    box-shadow: inset 0 1px 1px rgba(255, 255, 255, 0.25), 0 4px 10px rgba(0, 0, 0, 0.5);
  }

  .provider-icon-wrap svg {
    width: 28px;
    height: 28px;
    display: block;
  }

  .provider-meta {
    min-width: 0;
  }

  .provider-name {
    font-size: 0.9rem;
    font-weight: 800;
    color: #FFFFFF;
    line-height: 1.2;
  }

  .provider-sub {
    font-size: 0.7rem;
    color: #CBD5E1;
    margin-top: 2px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .divider-or {
    display: flex;
    align-items: center;
    gap: 10px;
    margin: 18px 0 12px;
    color: var(--text-muted);
    font-size: 0.78rem;
    font-weight: 700;
  }

  .divider-or::before,
  .divider-or::after {
    content: "";
    flex: 1;
    height: 1px;
    background: var(--border-soft);
  }

  .form-stack {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }

  .input-field {
    width: 100%;
    padding: 11px 13px;
    border-radius: 12px;
    border: 1.5px solid var(--border-soft);
    background: #F9FAFB;
    font-size: 0.9rem;
    color: var(--text-main);
    outline: none;
  }

  .input-field:focus {
    border-color: var(--accent-blue);
    background: #FFFFFF;
  }

  .btn-secondary-blue {
    width: 100%;
    padding: 11px 14px;
    border: 1.5px solid var(--accent-blue);
    border-radius: 12px;
    background: rgba(0, 82, 204, 0.06);
    color: var(--accent-blue);
    font-size: 0.9rem;
    font-weight: 700;
    cursor: pointer;
  }

  .btn-logout {
    margin-top: 10px;
    width: 100%;
    padding: 10px 14px;
    border: 1.5px solid var(--accent-red);
    border-radius: 12px;
    background: rgba(217, 45, 32, 0.07);
    color: var(--accent-red);
    font-size: 0.86rem;
    font-weight: 700;
    cursor: pointer;
  }

  .flash-banner {
    padding: 11px 13px;
    border-radius: 12px;
    font-size: 0.85rem;
    font-weight: 600;
    margin-bottom: 12px;
  }

  .flash-ok {
    background: rgba(0, 82, 204, 0.1);
    border-left: 4px solid var(--accent-blue);
    color: var(--text-main);
  }

  .flash-err {
    background: rgba(217, 45, 32, 0.1);
    border-left: 4px solid var(--accent-red);
    color: var(--accent-red);
  }
</style>
"""

SVG_DEFS_3D = """
<svg width="0" height="0" style="position:absolute; pointer-events:none;" aria-hidden="true">
  <defs>
    <linearGradient id="cpreChromeGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="28%" stop-color="#C7D0DC"/>
      <stop offset="55%" stop-color="#475569"/>
      <stop offset="82%" stop-color="#E2E8F0"/>
      <stop offset="100%" stop-color="#1E293B"/>
    </linearGradient>
    <linearGradient id="cpreDarkGlass" x1="15%" y1="5%" x2="85%" y2="95%">
      <stop offset="0%" stop-color="#F8FAFC" stop-opacity="0.95"/>
      <stop offset="35%" stop-color="#64748B" stop-opacity="0.72"/>
      <stop offset="70%" stop-color="#111827" stop-opacity="0.92"/>
      <stop offset="100%" stop-color="#E2E8F0" stop-opacity="0.85"/>
    </linearGradient>
  </defs>
</svg>
"""


def render_provider_svg(icon_type: str) -> str:
    if icon_type == "tiktok":
        return """
        <svg viewBox="0 0 48 48">
          <path d="M29 8v18.5a6.5 6.5 0 1 1-6.5-6.5c.7 0 1.4.1 2 .3v4.4a2.5 2.5 0 1 0 2.5 2.5V8h4.2c.8 3.6 3.5 6.2 7 6.8v4.2c-3.1-.3-5.8-1.6-7-3.6"
                fill="url(#cpreDarkGlass)" stroke="url(#cpreChromeGrad)" stroke-width="2.1" stroke-linejoin="round"/>
          <circle cx="38" cy="10" r="1.6" fill="#FFFFFF"/>
        </svg>
        """
    if icon_type == "instagram":
        return """
        <svg viewBox="0 0 48 48">
          <rect x="10" y="10" width="28" height="28" rx="8"
                fill="none" stroke="url(#cpreChromeGrad)" stroke-width="3.2"/>
          <circle cx="24" cy="24" r="6.8"
                  fill="none" stroke="url(#cpreChromeGrad)" stroke-width="3"/>
          <circle cx="32.5" cy="15.5" r="2.3"
                  fill="url(#cpreDarkGlass)" stroke="#FFFFFF" stroke-width="1.2"/>
        </svg>
        """
    if icon_type == "chrome":
        return """
        <svg viewBox="0 0 48 48">
          <circle cx="24" cy="24" r="15" fill="none" stroke="url(#cpreChromeGrad)" stroke-width="2.6"/>
          <circle cx="24" cy="24" r="6.2" fill="none" stroke="url(#cpreChromeGrad)" stroke-width="2.6"/>
          <path d="M24 17.8h13.2M18.6 27.1L11.5 14.8M29.4 27.1L22.3 39.2"
                stroke="url(#cpreChromeGrad)" stroke-width="2.4" stroke-linecap="round"/>
        </svg>
        """
    if icon_type == "github":
        return """
        <svg viewBox="0 0 48 48">
          <circle cx="24" cy="24" r="15" fill="url(#cpreDarkGlass)" stroke="url(#cpreChromeGrad)" stroke-width="2.2"/>
          <path d="M17.5 19.5c-1-1.6-1-3.2-.5-4.2 1.4.1 2.8.8 3.7 1.8 1-.3 2.1-.4 3.3-.4s2.3.1 3.3.4c.9-1 2.3-1.7 3.7-1.8.5 1 .5 2.6-.5 4.2.8 1 1.2 2.2 1.2 3.7 0 4.5-2.6 6.7-6.4 7.3.6.6 1 1.5 1 2.7v3.4"
                fill="none" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
        """
    if icon_type == "youtube":
        return """
        <svg viewBox="0 0 48 48">
          <rect x="8" y="13" width="32" height="22" rx="7"
                fill="url(#cpreDarkGlass)" stroke="url(#cpreChromeGrad)" stroke-width="2.5"/>
          <polygon points="21,19 30,24 21,29"
                   fill="url(#cpreDarkGlass)" stroke="#FFFFFF" stroke-width="2.2" stroke-linejoin="round"/>
          <circle cx="12" cy="15" r="1.5" fill="#FFFFFF"/>
        </svg>
        """
    # facebook_3d recreado en estética cristal/metálico oscuro
    return """
    <svg viewBox="0 0 48 48">
      <rect x="9" y="9" width="30" height="30" rx="8.5"
            fill="url(#cpreDarkGlass)" stroke="url(#cpreChromeGrad)" stroke-width="2.5"/>
      <path d="M27.5 39V26.5h4l.6-4.6h-4.6v-2.9c0-1.3.4-2.3 2.3-2.3h2.5v-4.1c-.4-.1-1.9-.2-3.6-.2-3.6 0-6 2.2-6 6.2v3.1h-4v4.6h4V39"
            fill="none" stroke="url(#cpreChromeGrad)" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
      <circle cx="13" cy="12" r="1.5" fill="#FFFFFF"/>
    </svg>
    """


AUTH_HUB_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>Acceso | C-PRE Marketing</title>
  """ + BASE_STYLES + AUTH_STYLES + """
</head>
<body>
  """ + SVG_DEFS_3D + """
  <div class="spark yellow"></div>
  <div class="spark blue"></div>
  <div class="spark red"></div>

  <header class="top-header">
    <div class="brand-title">C-PRE <span>MARKETING</span></div>
    <form class="search-box" action="/search" method="get">
      <input type="search" name="q" placeholder="Buscar..." aria-label="Buscar">
    </form>
  </header>

  <main class="main-stage">
    <section class="auth-card">
      <div class="auth-header-row">
        <div class="badge-row" style="margin-bottom:0;">
          <span class="pill-blue">ETAPA 2 · ACCESO</span>
          <span class="pill-red">FEDERADO 3D</span>
        </div>
        {% if current_user %}
          <span class="session-pill logged">@{{ current_user.username }}</span>
        {% else %}
          <span class="session-pill">Invitado</span>
        {% endif %}
      </div>

      <h1>Conecta o inicia sesión</h1>
      <p>
        Elige una plataforma con tu icono metálico oscuro o entra con tu cuenta de C-PRE Marketing.
      </p>

      {% if flash_msg %}
        <div class="flash-banner {{ 'flash-err' if flash_error else 'flash-ok' }}">
          {{ flash_msg }}
        </div>
      {% endif %}

      <div class="providers-grid">
        {% for p in providers %}
          <form action="/auth/provider/{{ p.id }}" method="post">
            <button type="submit" class="provider-btn">
              <div class="provider-icon-wrap">{{ p.svg | safe }}</div>
              <div class="provider-meta">
                <div class="provider-name">{{ p.name }}</div>
                <div class="provider-sub">{{ p.subtitle }}</div>
              </div>
            </button>
          </form>
        {% endfor %}
      </div>

      <div class="divider-or">O INGRESA CON TU CUENTA</div>

      <form class="form-stack" action="/auth/login" method="post">
        <input class="input-field" type="text" name="username" placeholder="Usuario o correo (ej. celso_cpre)" required>
        <input class="input-field" type="password" name="password" placeholder="Contraseña (mín. 6 caracteres)" required>
        <button type="submit" class="btn-primary" style="margin-top:4px;">Iniciar sesión</button>
      </form>

      <form class="form-stack" action="/auth/register" method="post" style="margin-top:12px;">
        <input class="input-field" type="text" name="reg_username" placeholder="Crear nuevo usuario" required>
        <input class="input-field" type="password" name="reg_password" placeholder="Crear contraseña (mín. 6 caracteres)" required>
        <button type="submit" class="btn-secondary-blue">Crear cuenta nueva</button>
      </form>

      {% if current_user %}
        <form action="/auth/logout" method="post">
          <button type="submit" class="btn-logout">Cerrar sesión ({{ current_user.provider }})</button>
        </form>
      {% endif %}
    </section>
  </main>

  <nav class="bottom-dock">
    <a href="/auth" class="dock-btn active"><span>Acceso</span></a>
    <a href="/roulette" class="dock-btn"><span>Ruleta</span></a>
    <a href="/studio" class="dock-btn"><span>Estudio</span></a>
    <a href="/profe-web" class="dock-btn"><span>Profe Web</span></a>
    <a href="/profile" class="dock-btn"><span>Perfil</span></a>
  </nav>
</body>
</html>
"""


def _hash_password(raw_password: str) -> str:
    return hashlib.sha256(f"{app.config['SECRET_KEY']}:{raw_password}".encode("utf-8")).hexdigest()


def _sanitize_username(raw_name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_.-]", "", (raw_name or "").strip().lower())
    return cleaned[:24]


def get_active_session_user():
    session_token = request.cookies.get("cpre_session_id", "")
    if not session_token:
        return None
    sessions_map = APP_STATE.setdefault("active_sessions", {})
    return sessions_map.get(session_token)


def _render_auth_page(flash_msg: str = "", flash_error: bool = False):
    enriched = []
    for item in FEDERATED_PROVIDERS:
        copy_item = dict(item)
        copy_item["svg"] = render_provider_svg(item["icon_type"])
        enriched.append(copy_item)
    return render_template_string(
        AUTH_HUB_TEMPLATE,
        providers=enriched,
        current_user=get_active_session_user(),
        flash_msg=flash_msg,
        flash_error=flash_error,
    )






@app.get("/auth")
def auth_hub():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    msg = request.args.get("msg", "")
    err = request.args.get("err", "0") == "1"
    return _render_auth_page(flash_msg=msg, flash_error=err)


@app.post("/auth/provider/<provider_id>")
def auth_provider_connect(provider_id: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    valid_ids = {p["id"]: p["name"] for p in FEDERATED_PROVIDERS}
    if provider_id not in valid_ids:
        return redirect(url_for("auth_hub", msg="Proveedor no reconocido.", err=1))

    provider_name = valid_ids[provider_id]
    user_record = {
        "username": f"{provider_id}_creator",
        "provider": provider_name,
        "connected_at": datetime.now(timezone.utc).isoformat(),
    }
    token = hashlib.sha256(f"{get_client_token()}:{provider_id}:{user_record['connected_at']}".encode("utf-8")).hexdigest()[:24]
    APP_STATE.setdefault("active_sessions", {})[token] = user_record

    resp = make_response(redirect(url_for("auth_hub", msg=f"Conectado vía {provider_name} (@{user_record['username']}).")))
    resp.set_cookie("cpre_session_id", token, max_age=60 * 60 * 24 * 7, httponly=True, samesite="Lax")
    return resp


@app.post("/auth/login")
def auth_login():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    username = _sanitize_username(request.form.get("username", ""))
    password = request.form.get("password", "")
    if not username or len(password) < 6:
        return redirect(url_for("auth_hub", msg="Verifica tu usuario y contraseña (mín. 6 caracteres).", err=1))

    existing = USERS_STORE.get(username)
    pw_hash = _hash_password(password)
    if existing and existing["password_hash"] != pw_hash:
        return redirect(url_for("auth_hub", msg="Contraseña incorrecta para ese usuario.", err=1))

    if not existing:
        USERS_STORE[username] = {
            "username": username,
            "password_hash": pw_hash,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

    user_record = {
        "username": username,
        "provider": "C-PRE Cuenta",
        "connected_at": datetime.now(timezone.utc).isoformat(),
    }
    token = hashlib.sha256(f"{get_client_token()}:{username}:{user_record['connected_at']}".encode("utf-8")).hexdigest()[:24]
    APP_STATE.setdefault("active_sessions", {})[token] = user_record

    resp = make_response(redirect(url_for("auth_hub", msg=f"Sesión iniciada como @{username}.")))
    resp.set_cookie("cpre_session_id", token, max_age=60 * 60 * 24 * 7, httponly=True, samesite="Lax")
    return resp


@app.post("/auth/register")
def auth_register():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    username = _sanitize_username(request.form.get("reg_username", ""))
    password = request.form.get("reg_password", "")
    if len(username) < 3 or len(password) < 6:
        return redirect(url_for("auth_hub", msg="El usuario debe tener 3+ caracteres y la clave 6+.", err=1))
    if username in USERS_STORE:
        return redirect(url_for("auth_hub", msg="Ese nombre de usuario ya existe. Intenta iniciar sesión.", err=1))

    USERS_STORE[username] = {
        "username": username,
        "password_hash": _hash_password(password),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    user_record = {
        "username": username,
        "provider": "Registro C-PRE",
        "connected_at": datetime.now(timezone.utc).isoformat(),
    }
    token = hashlib.sha256(f"{get_client_token()}:reg:{username}:{user_record['connected_at']}".encode("utf-8")).hexdigest()[:24]
    APP_STATE.setdefault("active_sessions", {})[token] = user_record

    resp = make_response(redirect(url_for("auth_hub", msg=f"Cuenta @{username} creada y conectada.")))
    resp.set_cookie("cpre_session_id", token, max_age=60 * 60 * 24 * 7, httponly=True, samesite="Lax")
    return resp


@app.post("/auth/logout")
def auth_logout():
    token = request.cookies.get("cpre_session_id", "")
    APP_STATE.setdefault("active_sessions", {}).pop(token, None)
    resp = make_response(redirect(url_for("auth_hub", msg="Sesión cerrada.")))
    resp.delete_cookie("cpre_session_id")
    return resp

HOME_SHOWCASE_SLIDES = [
    {
        "tag": "ESTUDIO CREATIVO",
        "title": "Producción visual y sets de contenido",
        "caption": "Organiza iluminación, encuadres, paletas de color y piezas gráficas listas para publicar en tus redes.",
        "accent": "blue",
        "action_label": "Entrar al Estudio",
        "action_url": "/studio",
        "svg_scene": """
        <svg viewBox="0 0 340 145" style="width:100%; height:100%; display:block;">
          <defs>
            <linearGradient id="bgStudio3" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stop-color="#0B1120"/>
              <stop offset="100%" stop-color="#1E293B"/>
            </linearGradient>
            <radialGradient id="softLight3" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.95"/>
              <stop offset="60%" stop-color="#38BDF8" stop-opacity="0.35"/>
              <stop offset="100%" stop-color="#0F172A" stop-opacity="0"/>
            </radialGradient>
          </defs>
          <rect width="340" height="145" rx="14" fill="url(#bgStudio3)"/>
          <circle cx="255" cy="60" r="52" fill="url(#softLight3)"/>
          <circle cx="255" cy="60" r="22" fill="#FFFFFF" opacity="0.92"/>
          <line x1="255" y1="82" x2="255" y2="134" stroke="#94A3B8" stroke-width="3"/>
          <line x1="255" y1="115" x2="237" y2="138" stroke="#94A3B8" stroke-width="2.5"/>
          <line x1="255" y1="115" x2="273" y2="138" stroke="#94A3B8" stroke-width="2.5"/>
          <rect x="26" y="24" width="158" height="96" rx="12" fill="rgba(15, 23, 42, 0.7)" stroke="#38BDF8" stroke-width="1.8" stroke-dasharray="6 4"/>
          <text x="40" y="54" fill="#FFFFFF" font-size="13" font-weight="800">SET DE ESTUDIO</text>
          <text x="40" y="74" fill="#CBD5E1" font-size="10">Encuadre · Luz · Capas</text>
          <rect x="40" y="88" width="76" height="18" rx="6" fill="#0052CC"/>
          <text x="51" y="100" fill="#FFFFFF" font-size="9" font-weight="700">LISTO PARA CREAR</text>
        </svg>
        """,
    },
    {
        "tag": "MÉTRICAS Y MERCADO",
        "title": "Lectura de rendimiento y tendencias en vivo",
        "caption": "Analiza el crecimiento orgánico de tus campañas, compara retención por canal y detecta horarios pico.",
        "accent": "red",
        "action_label": "Ver Perfil y Datos",
        "action_url": "/profile",
        "svg_scene": """
        <svg viewBox="0 0 340 145" style="width:100%; height:100%; display:block;">
          <rect width="340" height="145" rx="14" fill="#090D16"/>
          <line x1="20" y1="115" x2="320" y2="115" stroke="#1E293B" stroke-width="1.5"/>
          <line x1="20" y1="82" x2="320" y2="82" stroke="#1E293B" stroke-width="1" stroke-dasharray="4 4"/>
          <line x1="20" y1="50" x2="320" y2="50" stroke="#1E293B" stroke-width="1" stroke-dasharray="4 4"/>
          <polyline points="22,106 76,88 126,94 178,56 232,64 286,28 318,34"
                    fill="none" stroke="#3B82F6" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
          <polyline points="22,114 82,102 138,108 192,82 250,74 318,52"
                    fill="none" stroke="#EF4444" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
          <circle cx="286" cy="28" r="5.5" fill="#FACC15"/>
          <text x="22" y="26" fill="#F8FAFC" font-size="12" font-weight="800">CRECIMIENTO EN VIVO</text>
          <text x="22" y="42" fill="#94A3B8" font-size="10">Alcance +42% · Retención · Conversión</text>
        </svg>
        """,
    },
    {
        "tag": "PROFE WEB IA",
        "title": "Estrategia, guiones y copys inteligentes",
        "caption": "Consulta con tu mentor virtual para estructurar videos cortos, llamados a la acción y embudos de venta.",
        "accent": "blue",
        "action_label": "Consultar a Profe Web",
        "action_url": "/profe-web",
        "svg_scene": """
        <svg viewBox="0 0 340 145" style="width:100%; height:100%; display:block;">
          <rect width="340" height="145" rx="14" fill="#0F172A"/>
          <rect x="24" y="22" width="195" height="36" rx="10" fill="#1E293B" stroke="#3B82F6" stroke-width="1.5"/>
          <text x="36" y="44" fill="#E2E8F0" font-size="10" font-weight="600">¿Cómo hago un gancho viral de 3s?</text>
          <rect x="85" y="68" width="230" height="54" rx="12" fill="#0052CC"/>
          <text x="98" y="89" fill="#FFFFFF" font-size="10.5" font-weight="800">PROFE WEB IA:</text>
          <text x="98" y="106" fill="#DBEAFE" font-size="9.5">Usa contraste visual + pregunta directa.</text>
          <circle cx="48" cy="95" r="18" fill="#EF4444"/>
          <text x="48" y="99" text-anchor="middle" fill="#FFFFFF" font-size="10" font-weight="800">IA</text>
        </svg>
        """,
    },
    {
        "tag": "RULETA CREATIVA",
        "title": "Desbloquea formatos y retos al instante",
        "caption": "Gira la ruleta de C-PRE Marketing cuando necesites inspiración rápida para tu próxima publicación.",
        "accent": "red",
        "action_label": "Girar Ruleta",
        "action_url": "/roulette",
        "svg_scene": """
        <svg viewBox="0 0 340 145" style="width:100%; height:100%; display:block;">
          <rect width="340" height="145" rx="14" fill="#111827"/>
          <circle cx="255" cy="72" r="46" fill="#1F2937" stroke="#FACC15" stroke-width="3"/>
          <path d="M255 26 L255 118 M209 72 L301 72" stroke="#4B5563" stroke-width="2"/>
          <circle cx="255" cy="72" r="12" fill="#D92D20" stroke="#FFFFFF" stroke-width="2"/>
          <polygon points="255,16 249,28 261,28" fill="#FACC15"/>
          <text x="26" y="54" fill="#FFFFFF" font-size="13" font-weight="800">RULETA DE RETOS</text>
          <text x="26" y="74" fill="#CBD5E1" font-size="10">Ganchos · Audios · Formatos</text>
          <text x="26" y="94" fill="#FACC15" font-size="10" font-weight="700">¡Gira y publica hoy!</text>
        </svg>
        """,
    },
    {
        "tag": "ECOSISTEMA SOCIAL",
        "title": "Conecta TikTok, Instagram, YouTube y Facebook",
        "caption": "Centraliza tus accesos y prepara lanzamientos sincronizados en todas tus plataformas favoritas.",
        "accent": "blue",
        "action_label": "Gestionar Cuentas",
        "action_url": "/auth",
        "svg_scene": """
        <svg viewBox="0 0 340 145" style="width:100%; height:100%; display:block;">
          <rect width="340" height="145" rx="14" fill="#0B0F19"/>
          <circle cx="170" cy="72" r="26" fill="#0052CC" stroke="#FFFFFF" stroke-width="2.2"/>
          <text x="170" y="76" text-anchor="middle" fill="#FFFFFF" font-size="10.5" font-weight="800">C-PRE</text>
          <circle cx="74" cy="38" r="15" fill="#1F2937" stroke="#FACC15" stroke-width="2"/>
          <circle cx="266" cy="38" r="15" fill="#1F2937" stroke="#3B82F6" stroke-width="2"/>
          <circle cx="74" cy="108" r="15" fill="#1F2937" stroke="#EF4444" stroke-width="2"/>
          <circle cx="266" cy="108" r="15" fill="#1F2937" stroke="#38BDF8" stroke-width="2"/>
          <line x1="89" y1="43" x2="145" y2="64" stroke="#64748B" stroke-width="1.8"/>
          <line x1="251" y1="43" x2="195" y2="64" stroke="#64748B" stroke-width="1.8"/>
          <line x1="89" y1="102" x2="145" y2="80" stroke="#64748B" stroke-width="1.8"/>
          <line x1="251" y1="102" x2="195" y2="80" stroke="#64748B" stroke-width="1.8"/>
        </svg>
        """,
    },
]

SEARCH_CATALOG = [
    {
        "title": "Estudio de Diseño Visual",
        "category": "Herramientas",
        "tags": ["estudio", "diseño", "banners", "fotos", "fondos"],
        "description": "Crea piezas visuales, banners promocionales y composiciones con fondos de estudio profesionales.",
        "url": "/studio",
    },
    {
        "title": "Profe Web IA — Estratega Digital",
        "category": "Estrategia",
        "tags": ["profe", "ia", "guiones", "copy", "marketing", "ventas"],
        "description": "Consulta estrategias de marketing, guiones para videos cortos, ideas de contenido y copys persuasivos.",
        "url": "/profe-web",
    },
    {
        "title": "Ruleta de Ideas y Retos Virales",
        "category": "Herramientas",
        "tags": ["ruleta", "retos", "ideas", "ganchos", "viral"],
        "description": "Gira la ruleta interactiva para desbloquear formatos de contenido, ganchos de 3 segundos y dinámicas.",
        "url": "/roulette",
    },
    {
        "title": "Conexión de Redes Sociales 3D",
        "category": "Cuentas",
        "tags": ["redes", "tiktok", "instagram", "facebook", "youtube", "github", "login"],
        "description": "Administra tus cuentas vinculadas de TikTok, Instagram, Facebook, YouTube, Chrome y GitHub.",
        "url": "/auth",
    },
    {
        "title": "Perfil, Métricas y Portafolio",
        "category": "Cuentas",
        "tags": ["perfil", "estadisticas", "metricas", "cuenta", "progreso"],
        "description": "Revisa tu actividad, proyectos guardados, nivel de creador y preferencias de marca personal.",
        "url": "/profile",
    },
    {
        "title": "Guía de Ganchos y Retención",
        "category": "Estrategia",
        "tags": ["retencion", "audiencia", "crecimiento", "algoritmo", "guia"],
        "description": "Aprende a estructurar los primeros segundos de tus publicaciones para maximizar el tiempo de visualización.",
        "url": "/profe-web",
    },
]

HOME_STYLES = """
<style>
  /* Tarjeta Flotante Welcome */
  .welcome-floating {
    position: relative;
    background: linear-gradient(135deg, rgba(255, 255, 255, 0.97) 0%, rgba(239, 246, 255, 0.95) 100%);
    backdrop-filter: blur(14px);
    border: 1.5px solid rgba(0, 82, 204, 0.25);
    border-radius: 22px;
    padding: 18px;
    box-shadow: 0 14px 34px rgba(0, 82, 204, 0.13);
    animation: floatWelcome 4.5s ease-in-out infinite alternate;
    transition: opacity 0.3s ease, transform 0.3s ease;
  }

  @keyframes floatWelcome {
    0% { transform: translateY(0px); }
    100% { transform: translateY(-5px); }
  }

  .welcome-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 8px;
  }

  .welcome-kicker {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 0.74rem;
    font-weight: 800;
    letter-spacing: 0.8px;
    text-transform: uppercase;
    color: var(--accent-blue);
  }

  .status-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #10B981;
    box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.2);
  }

  .welcome-actions-top {
    display: flex;
    align-items: center;
    gap: 6px;
  }

  .welcome-icon-btn {
    border: none;
    background: rgba(17, 24, 39, 0.06);
    color: var(--text-muted);
    width: 28px;
    height: 28px;
    border-radius: 50%;
    font-size: 0.85rem;
    font-weight: 800;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .welcome-cta-row {
    margin-top: 14px;
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
  }

  .btn-chip-blue {
    text-decoration: none;
    background: var(--accent-blue);
    color: #FFFFFF;
    padding: 9px 14px;
    border-radius: 11px;
    font-size: 0.82rem;
    font-weight: 700;
    box-shadow: 0 4px 12px rgba(0, 82, 204, 0.22);
  }

  .btn-chip-red {
    text-decoration: none;
    background: rgba(217, 45, 32, 0.1);
    color: var(--accent-red);
    border: 1px solid rgba(217, 45, 32, 0.22);
    padding: 9px 14px;
    border-radius: 11px;
    font-size: 0.82rem;
    font-weight: 700;
  }

  /* Barra de métricas rápidas */
  .metrics-strip {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 9px;
  }

  .metric-box {
    background: rgba(255, 255, 255, 0.94);
    border: 1px solid var(--border-soft);
    border-radius: 15px;
    padding: 11px 10px;
    text-align: center;
    box-shadow: 0 4px 14px rgba(17, 24, 39, 0.04);
  }

  .metric-val {
    font-size: 1.05rem;
    font-weight: 800;
    color: var(--text-main);
  }

  .metric-val.blue { color: var(--accent-blue); }
  .metric-val.red { color: var(--accent-red); }

  .metric-lbl {
    font-size: 0.7rem;
    font-weight: 600;
    color: var(--text-muted);
    margin-top: 2px;
  }

  /* Carrusel dinámico */
  .carousel-shell {
    position: relative;
    border-radius: 20px;
    overflow: hidden;
    background: #FFFFFF;
    border: 1px solid var(--border-soft);
    box-shadow: 0 10px 26px rgba(17, 24, 39, 0.07);
  }

  .slide-item {
    display: none;
    padding: 14px;
    animation: fadeSlide 0.55s ease-in-out;
  }

  .slide-item.active {
    display: block;
  }

  @keyframes fadeSlide {
    from { opacity: 0.25; transform: scale(0.99); }
    to { opacity: 1; transform: scale(1); }
  }

  .slide-visual {
    height: 145px;
    border-radius: 14px;
    overflow: hidden;
    margin-bottom: 12px;
  }

  .slide-footer-row {
    margin-top: 12px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
  }

  .slide-link {
    text-decoration: none;
    font-size: 0.82rem;
    font-weight: 800;
    color: var(--accent-blue);
  }

  .slide-nav-btns {
    display: flex;
    gap: 6px;
  }

  .nav-arrow-btn {
    width: 30px;
    height: 30px;
    border-radius: 9px;
    border: 1px solid var(--border-soft);
    background: #F9FAFB;
    color: var(--text-main);
    font-weight: 800;
    cursor: pointer;
  }

  .slide-dots {
    display: flex;
    justify-content: center;
    gap: 7px;
    padding: 0 14px 14px;
  }

  .dot-btn {
    width: 20px;
    height: 5px;
    border-radius: 999px;
    border: none;
    background: #D1D5DB;
    cursor: pointer;
    transition: background-color 0.25s ease, width 0.25s ease;
  }

  .dot-btn.active {
    background: var(--accent-blue);
    width: 34px;
  }

  /* Accesos rápidos */
  .quick-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 12px;
  }

  .quick-card {
    text-decoration: none;
    background: #FFFFFF;
    border: 1px solid var(--border-soft);
    border-radius: 17px;
    padding: 14px;
    display: flex;
    flex-direction: column;
    gap: 6px;
    box-shadow: 0 6px 18px rgba(17, 24, 39, 0.04);
    transition: transform 0.16s ease;
  }

  .quick-card:active {
    transform: scale(0.98);
  }

  .quick-card.blue-edge {
    border-top: 3px solid var(--accent-blue);
  }

  .quick-card.red-edge {
    border-top: 3px solid var(--accent-red);
  }

  .quick-title {
    font-size: 0.94rem;
    font-weight: 800;
    color: var(--text-main);
  }

  .quick-desc {
    font-size: 0.78rem;
    color: var(--text-muted);
    line-height: 1.38;
  }

  /* Chips de búsqueda */
  .filter-chips {
    display: flex;
    gap: 8px;
    overflow-x: auto;
    padding-bottom: 4px;
  }

  .filter-chip {
    text-decoration: none;
    padding: 6px 12px;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 700;
    background: #F3F4F6;
    color: var(--text-muted);
    white-space: nowrap;
  }

  .filter-chip.active {
    background: var(--accent-blue);
    color: #FFFFFF;
  }
</style>
"""

HOME_DASHBOARD_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>Inicio | C-PRE Marketing</title>
  """ + BASE_STYLES + HOME_STYLES + """
</head>
<body>
  <div class="spark yellow"></div>
  <div class="spark blue"></div>
  <div class="spark red"></div>

  <header class="top-header">
    <div class="brand-title">C-PRE <span>MARKETING</span></div>
    <form class="search-box" action="/search" method="get">
      <input type="search" name="q" placeholder="Buscar..." aria-label="Buscar">
    </form>
  </header>

  <main class="main-stage">
    <section id="welcomeFloatingBox" class="welcome-floating">
      <div class="welcome-top">
        <span class="welcome-kicker">
          <span class="status-dot"></span>
          WELCOME · {{ greeting_label }}
        </span>
        <div class="welcome-actions-top">
          <button type="button" class="welcome-icon-btn" onclick="toggleWelcomeBody()" title="Minimizar" aria-label="Minimizar">−</button>
          <button type="button" class="welcome-icon-btn" onclick="document.getElementById('welcomeFloatingBox').style.display='none'" title="Cerrar" aria-label="Cerrar">×</button>
        </div>
      </div>
      <h1>Hola, {{ display_name }}</h1>
      <div id="welcomeCollapsibleBody">
        <p>
          Sesión conectada vía <strong>{{ provider_name }}</strong>. Tienes listo tu entorno creativo
          para diseñar campañas, probar ganchos virales y consultar estrategias con IA.
        </p>
        <div class="welcome-cta-row">
          <a href="/studio" class="btn-chip-blue">Abrir Estudio</a>
          <a href="/profe-web" class="btn-chip-red">Consultar Profe Web</a>
        </div>
      </div>
    </section>

    <section class="metrics-strip" aria-label="Resumen de actividad">
      <div class="metric-box">
        <div class="metric-val blue">5</div>
        <div class="metric-lbl">Módulos Activos</div>
      </div>
      <div class="metric-box">
        <div class="metric-val red">100%</div>
        <div class="metric-lbl">Entorno Listo</div>
      </div>
      <div class="metric-box">
        <div class="metric-val">{{ provider_short }}</div>
        <div class="metric-lbl">Acceso Activo</div>
      </div>
    </section>

    <section class="carousel-shell" aria-label="Galería dinámica">
      {% for slide in slides %}
        <article class="slide-item {{ 'active' if loop.index0 == 0 else '' }}" data-slide="{{ loop.index0 }}">
          <div class="slide-visual">{{ slide.svg_scene | safe }}</div>
          <div class="badge-row">
            <span class="{{ 'pill-blue' if slide.accent == 'blue' else 'pill-red' }}">{{ slide.tag }}</span>
          </div>
          <h2>{{ slide.title }}</h2>
          <p>{{ slide.caption }}</p>
          <div class="slide-footer-row">
            <a href="{{ slide.action_url }}" class="slide-link">{{ slide.action_label }} →</a>
            <div class="slide-nav-btns">
              <button type="button" class="nav-arrow-btn" onclick="stepCpreSlide(-1)" aria-label="Anterior">‹</button>
              <button type="button" class="nav-arrow-btn" onclick="stepCpreSlide(1)" aria-label="Siguiente">›</button>
            </div>
          </div>
        </article>
      {% endfor %}
      <div class="slide-dots">
        {% for slide in slides %}
          <button type="button" class="dot-btn {{ 'active' if loop.index0 == 0 else '' }}" onclick="setCpreSlide({{ loop.index0 }})" aria-label="Diapositiva {{ loop.index }}"></button>
        {% endfor %}
      </div>
    </section>

    <section class="quick-grid">
      <a href="/roulette" class="quick-card red-edge">
        <span class="pill-red" style="width:fit-content;">DINÁMICA</span>
        <div class="quick-title">Ruleta Creativa</div>
        <div class="quick-desc">Obtén ideas de ganchos, formatos y retos de marketing al instante.</div>
      </a>
      <a href="/studio" class="quick-card blue-edge">
        <span class="pill-blue" style="width:fit-content;">DISEÑO</span>
        <div class="quick-title">Estudio Visual</div>
        <div class="quick-desc">Prepara composiciones, textos y fondos profesionales de estudio.</div>
      </a>
      <a href="/profe-web" class="quick-card blue-edge">
        <span class="pill-blue" style="width:fit-content;">IA ESTRATÉGICA</span>
        <div class="quick-title">Profe Web</div>
        <div class="quick-desc">Tu mentor para guiones, métricas y crecimiento orgánico.</div>
      </a>
      <a href="/auth" class="quick-card red-edge">
        <span class="pill-red" style="width:fit-content;">CUENTAS</span>
        <div class="quick-title">Redes Conectadas</div>
        <div class="quick-desc">Gestiona tus accesos de TikTok, Instagram, Facebook y YouTube.</div>
      </a>
    </section>
  </main>

  <nav class="bottom-dock">
    <a href="/home" class="dock-btn active"><span>Inicio</span></a>
    <a href="/roulette" class="dock-btn"><span>Ruleta</span></a>
    <a href="/studio" class="dock-btn"><span>Estudio</span></a>
    <a href="/profe-web" class="dock-btn"><span>Profe Web</span></a>
    <a href="/profile" class="dock-btn"><span>Perfil</span></a>
  </nav>

  <script>
    (function() {
      let currentIdx = 0;
      const slides = document.querySelectorAll(".slide-item");
      const dots = document.querySelectorAll(".dot-btn");

      window.setCpreSlide = function(idx) {
        if (!slides.length) return;
        const total = slides.length;
        currentIdx = ((idx % total) + total) % total;
        slides.forEach((el, i) => el.classList.toggle("active", i === currentIdx));
        dots.forEach((dot, i) => dot.classList.toggle("active", i === currentIdx));
      };

      window.stepCpreSlide = function(delta) {
        window.setCpreSlide(currentIdx + delta);
      };

      window.toggleWelcomeBody = function() {
        const bodyEl = document.getElementById("welcomeCollapsibleBody");
        if (!bodyEl) return;
        bodyEl.style.display = bodyEl.style.display === "none" ? "block" : "none";
      };

      setInterval(function() {
        window.stepCpreSlide(1);
      }, 4800);
    })();
  </script>
</body>
</html>
"""

SEARCH_RESULTS_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>Buscar | C-PRE Marketing</title>
  """ + BASE_STYLES + HOME_STYLES + """
</head>
<body>
  <div class="spark yellow"></div>
  <div class="spark blue"></div>
  <div class="spark red"></div>

  <header class="top-header">
    <div class="brand-title">C-PRE <span>MARKETING</span></div>
    <form class="search-box" action="/search" method="get">
      <input type="search" name="q" value="{{ query }}" placeholder="Buscar..." aria-label="Buscar">
    </form>
  </header>

  <main class="main-stage">
    <section class="floating-panel">
      <div class="badge-row">
        <span class="pill-blue">BUSCADOR GLOBAL</span>
        <span class="pill-red">{{ results|length }} RESULTADO(S)</span>
      </div>
      <h1>Resultados para "{{ query or 'Todo el catálogo' }}"</h1>
      <p style="margin-bottom:12px;">Filtra por categoría o busca palabras clave como Estudio, Ruleta, IA o TikTok.</p>

      <div class="filter-chips">
        {% for cat in categories %}
          <a href="/search?q={{ query }}&cat={{ cat }}"
             class="filter-chip {{ 'active' if active_cat == cat else '' }}">{{ cat }}</a>
        {% endfor %}
      </div>
    </section>

    {% for item in results %}
      <section class="floating-panel" style="padding:15px;">
        <div class="badge-row">
          <span class="pill-blue">{{ item.category }}</span>
          {% for tag in item.tags[:3] %}
            <span class="pill-red">#{{ tag }}</span>
          {% endfor %}
        </div>
        <h2>{{ item.title }}</h2>
        <p>{{ item.description }}</p>
        <a href="{{ item.url }}" style="display:inline-block; margin-top:10px; color:var(--accent-blue); font-weight:800; text-decoration:none; font-size:0.86rem;">
          Abrir {{ item.title }} →
        </a>
      </section>
    {% else %}
      <section class="floating-panel">
        <h2>Sin coincidencias exactas</h2>
        <p>Prueba buscando palabras clave como <strong>Estudio</strong>, <strong>Profe</strong>, <strong>Ruleta</strong> o <strong>Redes</strong>.</p>
        <div class="welcome-cta-row">
          <a href="/search?q=Estudio" class="btn-chip-blue">Buscar Estudio</a>
          <a href="/search?q=IA" class="btn-chip-red">Buscar IA</a>
        </div>
      </section>
    {% endfor %}
  </main>

  <nav class="bottom-dock">
    <a href="/home" class="dock-btn active"><span>Inicio</span></a>
    <a href="/roulette" class="dock-btn"><span>Ruleta</span></a>
    <a href="/studio" class="dock-btn"><span>Estudio</span></a>
    <a href="/profe-web" class="dock-btn"><span>Profe Web</span></a>
    <a href="/profile" class="dock-btn"><span>Perfil</span></a>
  </nav>
</body>
</html>
"""


def _dynamic_greeting() -> str:
    hour = datetime.now().hour
    if hour < 12:
        return "BUENOS DÍAS"
    if hour < 19:
        return "BUENAS TARDES"
    return "BUENAS NOCHES"


@app.get("/home")
def home_dashboard():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub", msg="Conecta una cuenta o inicia sesión para entrar al inicio."))
    provider_name = user.get("provider", "C-PRE")
    return render_template_string(
        HOME_DASHBOARD_TEMPLATE,
        display_name=f"@{user['username']}",
        greeting_label=_dynamic_greeting(),
        provider_name=provider_name,
        provider_short=provider_name.split()[0][:10],
        slides=HOME_SHOWCASE_SLIDES,
    )


@app.get("/search")
def global_search():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    query = (request.args.get("q") or "").strip()
    active_cat = (request.args.get("cat") or "Todos").strip()
    q_low = query.lower()
    categories = ["Todos", "Herramientas", "Estrategia", "Cuentas"]

    matched = []
    for item in SEARCH_CATALOG:
        cat_ok = active_cat == "Todos" or item["category"].lower() == active_cat.lower()
        if not cat_ok:
            continue
        if not q_low:
            matched.append(item)
            continue
        in_tags = any(q_low in t for t in item["tags"])
        if (
            q_low in item["title"].lower()
            or q_low in item["description"].lower()
            or q_low in item["category"].lower()
            or in_tags
        ):
            matched.append(item)

    return render_template_string(
        SEARCH_RESULTS_TEMPLATE,
        query=query,
        active_cat=active_cat,
        categories=categories,
        results=matched,
    )
from datetime import timedelta

NEWS_FEED_STATE = {
    "last_refresh": datetime.now(timezone.utc),
    "cycle_index": 0,
    "posts": [
        {
            "id": "post-101",
            "author": "@cpre_oficial",
            "badge": "OFICIAL",
            "category": "Algoritmo",
            "title": "Retención en los primeros 2.5 segundos: el nuevo estándar en video corto",
            "body": "Los clips que combinan un cambio de plano en el segundo 2 con texto de alto contraste están logrando hasta un 38% más de reproducción completa.",
            "likes": 42,
            "saves": 19,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "status": "approved",
        },
        {
            "id": "post-102",
            "author": "@cpre_radar",
            "badge": "TENDENCIA",
            "category": "Estrategia",
            "title": "Carruseles educativos con cierre de pregunta generan 3x más comentarios",
            "body": "En lugar de pedir que te sigan al final, cierra la última lámina con una pregunta dividida en dos opciones claras para activar el debate.",
            "likes": 31,
            "saves": 24,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "status": "approved",
        },
        {
            "id": "post-103",
            "author": "@cpre_lab",
            "badge": "DATOS",
            "category": "Conversión",
            "title": "Por qué los enlaces directos en biografía con llamada única convierten mejor",
            "body": "Reducir de 6 botones a 1 oferta principal incrementa los clics reales hacia WhatsApp o tienda en cuentas en crecimiento.",
            "likes": 27,
            "saves": 15,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "status": "approved",
        },
    ],
    "scheduled_rotations": [
        {
            "badge": "RADAR 3.5H",
            "category": "Audio y Ritmo",
            "title": "Cortes al ritmo del beat suben la tasa de repetición en Reels y TikTok",
            "body": "Sincronizar transiciones visuales con golpes de audio mantiene la atención incluso sin subtítulos largos.",
        },
        {
            "badge": "RADAR 3.5H",
            "category": "Marca Personal",
            "title": "El formato 'Proceso real vs Resultado final' lidera el alcance orgánico",
            "body": "Mostrar cómo armas tu idea desde cero genera más confianza que publicar únicamente el diseño terminado.",
        },
        {
            "badge": "RADAR 3.5H",
            "category": "Copywriting",
            "title": "Fórmula Problema + Error común + Solución en 15 segundos",
            "body": "Estructura tus guiones cortos atacando el error que todos cometen antes de dar tu recomendación clave.",
        },
    ],
}

BANNED_MODERATION_WORDS = {
    "estafa",
    "fraude",
    "spam",
    "hackear",
    "phishing",
    "odio",
    "insulto",
    "violencia",
    "pornografia",
    "xxx",
}

NEWS_STYLES = """
<style>
  .news-meta-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    flex-wrap: wrap;
    margin-top: 10px;
    padding-top: 10px;
    border-top: 1px solid var(--border-soft);
    font-size: 0.78rem;
    color: var(--text-muted);
  }

  .news-card {
    background: rgba(255, 255, 255, 0.96);
    border: 1px solid var(--border-soft);
    border-radius: 18px;
    padding: 16px;
    box-shadow: 0 8px 22px rgba(17, 24, 39, 0.05);
    animation: popIn 0.3s ease-out;
  }

  .news-card-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 8px;
  }

  .news-author {
    font-size: 0.8rem;
    font-weight: 800;
    color: var(--accent-blue);
  }

  .news-actions {
    margin-top: 12px;
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }

  .react-btn {
    border: 1px solid var(--border-soft);
    background: #F9FAFB;
    color: var(--text-main);
    border-radius: 10px;
    padding: 6px 11px;
    font-size: 0.78rem;
    font-weight: 700;
    cursor: pointer;
  }

  .react-btn.liked {
    border-color: var(--accent-red);
    background: rgba(217, 45, 32, 0.08);
    color: var(--accent-red);
  }

  .react-btn.saved {
    border-color: var(--accent-blue);
    background: rgba(0, 82, 204, 0.08);
    color: var(--accent-blue);
  }

  .textarea-field {
    width: 100%;
    min-height: 82px;
    padding: 11px 13px;
    border-radius: 12px;
    border: 1.5px solid var(--border-soft);
    background: #F9FAFB;
    font-size: 0.9rem;
    color: var(--text-main);
    resize: vertical;
    outline: none;
  }

  .textarea-field:focus {
    border-color: var(--accent-blue);
    background: #FFFFFF;
  }

  .select-field {
    width: 100%;
    padding: 10px 12px;
    border-radius: 12px;
    border: 1.5px solid var(--border-soft);
    background: #F9FAFB;
    font-size: 0.88rem;
    color: var(--text-main);
    outline: none;
  }
</style>
"""

NEWS_FEED_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>Noticias y Tendencias | C-PRE Marketing</title>
  """ + BASE_STYLES + AUTH_STYLES + HOME_STYLES + NEWS_STYLES + """
</head>
<body>
  <div class="spark yellow"></div>
  <div class="spark blue"></div>
  <div class="spark red"></div>

  <header class="top-header">
    <div class="brand-title">C-PRE <span>MARKETING</span></div>
    <form class="search-box" action="/search" method="get">
      <input type="search" name="q" placeholder="Buscar..." aria-label="Buscar">
    </form>
  </header>

  <main class="main-stage">
    <section class="floating-panel">
      <div class="badge-row">
        <span class="pill-blue">ETAPA 4 · FEED RADAR</span>
        <span class="pill-red">CICLO CADA 3.5 HORAS</span>
      </div>
      <h1>Noticias y Tendencias</h1>
      <p>
        Actualizaciones estratégicas de marketing digital y aportes verificados de la comunidad C-PRE.
      </p>
      <div class="news-meta-bar">
        <span>Próxima rotación automática en: <strong>{{ next_refresh_str }}</strong></span>
        <form action="/news/refresh" method="post" style="margin:0;">
          <button type="submit" class="react-btn saved">Sincronizar radar</button>
        </form>
      </div>
    </section>

    {% if flash_msg %}
      <div class="flash-banner {{ 'flash-err' if flash_error else 'flash-ok' }}">
        {{ flash_msg }}
      </div>
    {% endif %}

    <section class="floating-panel">
      <div class="badge-row">
        <span class="pill-blue">PUBLICAR APORTE</span>
        <span class="pill-red">MODERACIÓN ACTIVA</span>
      </div>
      <h2>Comparte un tip o caso de marketing</h2>
      <form class="form-stack" action="/news/publish" method="post" style="margin-top:10px;">
        <select class="select-field" name="category">
          <option value="Estrategia">Categoría: Estrategia</option>
          <option value="Algoritmo">Categoría: Algoritmo</option>
          <option value="Conversión">Categoría: Conversión</option>
          <option value="Diseño">Categoría: Diseño</option>
        </select>
        <input class="input-field" type="text" name="title" maxlength="110" placeholder="Título claro y directo de tu aporte" required>
        <textarea class="textarea-field" name="body" maxlength="420" placeholder="Explica tu idea, resultado o consejo práctico (sin enlaces sospechosos ni spam)..." required></textarea>
        <button type="submit" class="btn-primary" style="margin-top:4px;">Publicar en el feed</button>
      </form>
    </section>

    <div class="filter-chips">
      {% for cat in categories %}
        <a href="/news?cat={{ cat }}" class="filter-chip {{ 'active' if active_cat == cat else '' }}">{{ cat }}</a>
      {% endfor %}
    </div>

    {% for post in posts %}
      <article class="news-card">
        <div class="news-card-head">
          <span class="news-author">{{ post.author }}</span>
          <div class="badge-row" style="margin-bottom:0;">
            <span class="pill-blue">{{ post.category }}</span>
            <span class="pill-red">{{ post.badge }}</span>
          </div>
        </div>
        <h2>{{ post.title }}</h2>
        <p>{{ post.body }}</p>
        <div class="news-actions">
          <form action="/news/react/{{ post.id }}/like" method="post" style="margin:0;">
            <button type="submit" class="react-btn {{ 'liked' if post.user_liked else '' }}">
              ♥ Útil ({{ post.likes }})
            </button>
          </form>
          <form action="/news/react/{{ post.id }}/save" method="post" style="margin:0;">
            <button type="submit" class="react-btn {{ 'saved' if post.user_saved else '' }}">
              ★ Guardar ({{ post.saves }})
            </button>
          </form>
        </div>
      </article>
    {% else %}
      <section class="floating-panel">
        <h2>Sin publicaciones en esta categoría</h2>
        <p>Selecciona "Todos" o publica el primer aporte en esta sección.</p>
      </section>
    {% endfor %}
  </main>

  <nav class="bottom-dock">
    <a href="/home" class="dock-btn"><span>Inicio</span></a>
    <a href="/news" class="dock-btn active"><span>Noticias</span></a>
    <a href="/studio" class="dock-btn"><span>Estudio</span></a>
    <a href="/profe-web" class="dock-btn"><span>Profe Web</span></a>
    <a href="/profile" class="dock-btn"><span>Perfil</span></a>
  </nav>
</body>
</html>
"""


def _maybe_rotate_news_feed(force: bool = False):
    now = datetime.now(timezone.utc)
    interval = timedelta(hours=float(app.config.get("NEWS_REFRESH_HOURS", 3.5)))
    elapsed = now - NEWS_FEED_STATE["last_refresh"]
    if not force and elapsed < interval:
        remaining = interval - elapsed
        mins = max(1, int(remaining.total_seconds() // 60))
        hours_part = mins // 60
        mins_part = mins % 60
        return f"{hours_part}h {mins_part}m"

    rotations = NEWS_FEED_STATE["scheduled_rotations"]
    if rotations:
        idx = NEWS_FEED_STATE["cycle_index"] % len(rotations)
        item = rotations[idx]
        NEWS_FEED_STATE["cycle_index"] += 1
        new_id = f"radar-{int(now.timestamp())}-{idx}"
        NEWS_FEED_STATE["posts"].insert(
            0,
            {
                "id": new_id,
                "author": "@cpre_radar",
                "badge": item["badge"],
                "category": item["category"],
                "title": item["title"],
                "body": item["body"],
                "likes": 12,
                "saves": 8,
                "created_at": now.isoformat(),
                "status": "approved",
            },
        )
        NEWS_FEED_STATE["posts"] = NEWS_FEED_STATE["posts"][:25]

    NEWS_FEED_STATE["last_refresh"] = now
    return "3h 30m"


def _moderate_post_content(title: str, body: str) -> tuple[bool, str]:
    combined = f"{title} {body}".lower()
    if len(title.strip()) < 8 or len(body.strip()) < 18:
        return False, "El título o contenido es demasiado corto para aportar valor."
    if "http://" in combined or "https://" in combined or "www." in combined:
        return False, "Por seguridad de la comunidad no se permiten enlaces externos directos."
    for bad_word in BANNED_MODERATION_WORDS:
        if bad_word in combined:
            return False, f"Contenido bloqueado por moderación automática ({bad_word})."
    return True, "ok"


@app.get("/news")
def news_feed():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub", msg="Inicia sesión para ver y publicar en Noticias."))

    next_refresh_str = _maybe_rotate_news_feed(force=False)
    active_cat = (request.args.get("cat") or "Todos").strip()
    categories = ["Todos", "Algoritmo", "Estrategia", "Conversión", "Diseño"]
    user_key = user["username"]
    liked_set = APP_STATE.setdefault("user_likes", {}).setdefault(user_key, set())
    saved_set = APP_STATE.setdefault("user_saves", {}).setdefault(user_key, set())

    visible_posts = []
    for post in NEWS_FEED_STATE["posts"]:
        if post.get("status") != "approved":
            continue
        if active_cat != "Todos" and post["category"].lower() != active_cat.lower():
            continue
        enriched = dict(post)
        enriched["user_liked"] = post["id"] in liked_set
        enriched["user_saved"] = post["id"] in saved_set
        visible_posts.append(enriched)

    return render_template_string(
        NEWS_FEED_TEMPLATE,
        posts=visible_posts,
        categories=categories,
        active_cat=active_cat,
        next_refresh_str=next_refresh_str,
        flash_msg=request.args.get("msg", ""),
        flash_error=request.args.get("err", "0") == "1",
    )


@app.post("/news/refresh")
def news_feed_manual_refresh():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    if not get_active_session_user():
        return redirect(url_for("auth_hub"))
    _maybe_rotate_news_feed(force=True)
    return redirect(url_for("news_feed", msg="Radar actualizado con nuevas tendencias de marketing."))


@app.post("/news/publish")
def news_feed_publish():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    title = (request.form.get("title") or "").strip()
    body = (request.form.get("body") or "").strip()
    category = (request.form.get("category") or "Estrategia").strip()
    if category not in {"Algoritmo", "Estrategia", "Conversión", "Diseño"}:
        category = "Estrategia"

    allowed, reason = _moderate_post_content(title, body)
    if not allowed:
        return redirect(url_for("news_feed", msg=reason, err=1))

    new_post = {
        "id": f"usr-{int(datetime.now(timezone.utc).timestamp())}",
        "author": f"@{user['username']}",
        "badge": "COMUNIDAD",
        "category": category,
        "title": title,
        "body": body,
        "likes": 1,
        "saves": 0,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "approved",
    }
    NEWS_FEED_STATE["posts"].insert(0, new_post)
    return redirect(url_for("news_feed", msg="Tu publicación fue aprobada y ya aparece en el feed."))


@app.post("/news/react/<post_id>/<action>")
def news_feed_react(post_id: str, action: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    user_key = user["username"]
    target_post = next((p for p in NEWS_FEED_STATE["posts"] if p["id"] == post_id), None)
    if not target_post:
        return redirect(url_for("news_feed"))

    if action == "like":
        liked_set = APP_STATE.setdefault("user_likes", {}).setdefault(user_key, set())
        if post_id in liked_set:
            liked_set.remove(post_id)
            target_post["likes"] = max(0, target_post["likes"] - 1)
        else:
            liked_set.add(post_id)
            target_post["likes"] += 1
    elif action == "save":
        saved_set = APP_STATE.setdefault("user_saves", {}).setdefault(user_key, set())
        if post_id in saved_set:
            saved_set.remove(post_id)
            target_post["saves"] = max(0, target_post["saves"] - 1)
        else:
            saved_set.add(post_id)
            target_post["saves"] += 1

    return redirect(url_for("news_feed"))
STUDIO_SCENES = [
    {
        "id": "set-clean-white",
        "name": "Set Blanco Comercial",
        "category": "Producto y Marca",
        "mood": "Limpio · Alta claridad",
        "bg_css": "linear-gradient(135deg, #FFFFFF 0%, #EFF6FF 55%, #FEF2F2 100%)",
        "accent": "#0052CC",
        "tip": "Ideal para lanzamientos, anuncios limpios y portadas con alto contraste.",
    },
    {
        "id": "set-dark-studio",
        "name": "Cabina Oscura con Luz",
        "category": "Impacto y Contraste",
        "mood": "Dramático · Enfoque total",
        "bg_css": "linear-gradient(135deg, #090D16 0%, #111827 55%, #1E293B 100%)",
        "accent": "#EF4444",
        "tip": "Resalta titulares cortos, frases de impacto y piezas tipo portada de video.",
    },
    {
        "id": "set-tricolor-pulse",
        "name": "Pulso Tricolor Dinámico",
        "category": "Campaña Social",
        "mood": "Energético · Juvenil",
        "bg_css": "linear-gradient(135deg, #0F172A 0%, #0052CC 52%, #D92D20 100%)",
        "accent": "#FACC15",
        "tip": "Excelente para promos relámpago, retos de comunidad y llamados a la acción.",
    },
    {
        "id": "set-editorial-grid",
        "name": "Cuadrícula Editorial Pro",
        "category": "Carrusel y Guías",
        "mood": "Estructurado · Educativo",
        "bg_css": "linear-gradient(135deg, #F8FAFC 0%, #E2E8F0 65%, #DBEAFE 100%)",
        "accent": "#0052CC",
        "tip": "Perfecto para láminas educativas, comparativas y checklists guardables.",
    },
]

STUDIO_PRESETS = [
    {
        "id": "hook-3s",
        "label": "Gancho 3s",
        "headline": "Deja de hacer esto en tus videos",
        "subheadline": "Ajusta el primer corte y duplica la retención real",
        "cta": "VER EL TRUCO COMPLETO",
        "format": "Vertical 9:16",
    },
    {
        "id": "promo-drop",
        "label": "Lanzamiento",
        "headline": "Nueva etapa disponible hoy",
        "subheadline": "Estrategia, diseño y acción en un solo flujo",
        "cta": "EMPEZAR AHORA",
        "format": "Cuadrado 1:1",
    },
    {
        "id": "facto-pro",
        "label": "Dato Clave",
        "headline": "La constancia gana al impulso",
        "subheadline": "Un buen sistema vale más que una idea suelta",
        "cta": "GUARDAR PARA HOY",
        "format": "Historia 9:16",
    },
]

STUDIO_STYLES = """
<style>
  .studio-toolbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    flex-wrap: wrap;
    margin-top: 10px;
  }

  .studio-canvas-frame {
    position: relative;
    border-radius: 22px;
    min-height: 255px;
    padding: 18px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    overflow: hidden;
    border: 1.5px solid rgba(0, 82, 204, 0.2);
    box-shadow: 0 16px 36px rgba(17, 24, 39, 0.14);
    transition: background 0.35s ease;
  }

  .studio-floating-badge {
    align-self: flex-start;
    padding: 5px 11px;
    border-radius: 999px;
    font-size: 0.72rem;
    font-weight: 800;
    letter-spacing: 0.6px;
    text-transform: uppercase;
    background: rgba(255, 255, 255, 0.9);
    color: var(--text-main);
    box-shadow: 0 6px 16px rgba(0, 0, 0, 0.12);
    animation: floatStudioChip 3.6s ease-in-out infinite alternate;
  }

  @keyframes floatStudioChip {
    0% { transform: translateY(0px); }
    100% { transform: translateY(-4px); }
  }

  .studio-preview-headline {
    font-size: 1.45rem;
    font-weight: 900;
    line-height: 1.15;
    margin-top: 18px;
    max-width: 95%;
    transition: all 0.25s ease;
  }

  .studio-preview-sub {
    font-size: 0.92rem;
    line-height: 1.4;
    margin-top: 8px;
    max-width: 92%;
    opacity: 0.9;
  }

  .studio-preview-cta {
    margin-top: 16px;
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 9px 14px;
    border-radius: 11px;
    font-size: 0.8rem;
    font-weight: 800;
    letter-spacing: 0.4px;
    width: fit-content;
    box-shadow: 0 8px 20px rgba(0, 0, 0, 0.18);
  }

  .scene-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
    margin-top: 10px;
  }

  .scene-option-btn {
    border: 1.5px solid var(--border-soft);
    background: #FFFFFF;
    border-radius: 14px;
    padding: 10px;
    text-align: left;
    cursor: pointer;
    transition: border-color 0.2s ease, transform 0.15s ease;
  }

  .scene-option-btn.active {
    border-color: var(--accent-blue);
    box-shadow: 0 0 0 3px rgba(0, 82, 204, 0.12);
  }

  .scene-option-btn:active {
    transform: scale(0.98);
  }

  .scene-swatch {
    height: 36px;
    border-radius: 9px;
    margin-bottom: 7px;
    border: 1px solid rgba(17, 24, 39, 0.08);
  }

  .scene-opt-title {
    font-size: 0.82rem;
    font-weight: 800;
    color: var(--text-main);
  }

  .scene-opt-sub {
    font-size: 0.7rem;
    color: var(--text-muted);
    margin-top: 2px;
  }

  .preset-row {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    margin-top: 10px;
  }

  .preset-pill-btn {
    border: 1px solid var(--border-soft);
    background: #F9FAFB;
    color: var(--text-main);
    padding: 7px 12px;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 700;
    cursor: pointer;
  }

  .preset-pill-btn:active {
    background: rgba(0, 82, 204, 0.1);
    border-color: var(--accent-blue);
    color: var(--accent-blue);
  }

  .draft-item-card {
    background: #F9FAFB;
    border: 1px solid var(--border-soft);
    border-left: 4px solid var(--accent-blue);
    border-radius: 14px;
    padding: 12px;
    margin-top: 10px;
  }

  .draft-item-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 4px;
  }

  .draft-item-title {
    font-size: 0.92rem;
    font-weight: 800;
    color: var(--text-main);
  }
</style>
"""

STUDIO_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>Estudio de Diseño | C-PRE Marketing</title>
  """ + BASE_STYLES + AUTH_STYLES + HOME_STYLES + STUDIO_STYLES + """
</head>
<body>
  <div class="spark yellow"></div>
  <div class="spark blue"></div>
  <div class="spark red"></div>

  <header class="top-header">
    <div class="brand-title">C-PRE <span>MARKETING</span></div>
    <form class="search-box" action="/search" method="get">
      <input type="search" name="q" placeholder="Buscar..." aria-label="Buscar">
    </form>
  </header>

  <main class="main-stage">
    <section class="floating-panel">
      <div class="badge-row">
        <span class="pill-blue">ETAPA 5 · ESTUDIO</span>
        <span class="pill-red">DISEÑO Y COMPOSICIÓN</span>
      </div>
      <h1>Estudio Visual C-PRE</h1>
      <p>
        Adapta el fondo de estudio según el tipo de pieza, cambia textos en vivo y guarda tus borradores listos para publicar.
      </p>
      <div class="studio-toolbar">
        <button type="button" class="react-btn saved" onclick="cycleStudioScene()">↻ Cambiar escena</button>
        <button type="button" class="react-btn" onclick="toggleFloatingOverlays()">✦ Elementos flotantes</button>
        <span id="studioFormatBadge" class="pill-blue">Formato: {{ active_format }}</span>
      </div>
    </section>

    {% if flash_msg %}
      <div class="flash-banner {{ 'flash-err' if flash_error else 'flash-ok' }}">
        {{ flash_msg }}
      </div>
    {% endif %}

    <section class="floating-panel" style="padding:14px;">
      <div id="studioCanvasPreview" class="studio-canvas-frame" style="background: {{ active_scene.bg_css }};">
        <div style="display:flex; align-items:center; justify-content:space-between; gap:8px; flex-wrap:wrap;">
          <span id="studioFloatingBadge" class="studio-floating-badge">{{ active_scene.name }}</span>
          <span id="studioMoodPill" class="pill-red">{{ active_scene.mood }}</span>
        </div>

        <div>
          <div id="studioPreviewHeadline" class="studio-preview-headline" style="color: {{ '#FFFFFF' if active_scene.id in ['set-dark-studio', 'set-tricolor-pulse'] else '#111827' }};">
            {{ draft_headline }}
          </div>
          <div id="studioPreviewSub" class="studio-preview-sub" style="color: {{ '#E2E8F0' if active_scene.id in ['set-dark-studio', 'set-tricolor-pulse'] else '#374151' }};">
            {{ draft_subheadline }}
          </div>
          <div id="studioPreviewCta" class="studio-preview-cta" style="background: {{ active_scene.accent }}; color: {{ '#111827' if active_scene.accent == '#FACC15' else '#FFFFFF' }};">
            {{ draft_cta }}
          </div>
        </div>
      </div>
      <p id="studioSceneTip" style="margin-top:10px; font-size:0.8rem;">{{ active_scene.tip }}</p>
    </section>

    <section class="floating-panel">
      <h2>1. Elige el fondo del estudio</h2>
      <div class="scene-grid">
        {% for sc in scenes %}
          <button type="button"
                  class="scene-option-btn {{ 'active' if sc.id == active_scene.id else '' }}"
                  data-scene-id="{{ sc.id }}"
                  onclick="selectStudioScene('{{ sc.id }}')">
            <div class="scene-swatch" style="background: {{ sc.bg_css }};"></div>
            <div class="scene-opt-title">{{ sc.name }}</div>
            <div class="scene-opt-sub">{{ sc.category }}</div>
          </button>
        {% endfor %}
      </div>

      <h2 style="margin-top:16px;">2. Plantillas rápidas</h2>
      <div class="preset-row">
        {% for pr in presets %}
          <button type="button"
                  class="preset-pill-btn"
                  onclick="applyStudioPreset('{{ pr.headline|e }}', '{{ pr.subheadline|e }}', '{{ pr.cta|e }}', '{{ pr.format|e }}')">
            {{ pr.label }}
          </button>
        {% endfor %}
      </div>
    </section>

    <section class="floating-panel">
      <h2>3. Personaliza y guarda tu pieza</h2>
      <form class="form-stack" action="/studio/save" method="post" style="margin-top:10px;">
        <input id="inputSceneId" type="hidden" name="scene_id" value="{{ active_scene.id }}">
        <select id="inputFormat" class="select-field" name="format_label" onchange="syncStudioLive()">
          <option value="Vertical 9:16" {{ 'selected' if active_format == 'Vertical 9:16' else '' }}>Formato: Vertical 9:16 (TikTok / Reels / Shorts)</option>
          <option value="Cuadrado 1:1" {{ 'selected' if active_format == 'Cuadrado 1:1' else '' }}>Formato: Cuadrado 1:1 (Feed / Carrusel)</option>
          <option value="Horizontal 16:9" {{ 'selected' if active_format == 'Horizontal 16:9' else '' }}>Formato: Horizontal 16:9 (Portada / Banner)</option>
        </select>
        <input id="inputHeadline" class="input-field" type="text" name="headline" maxlength="90" value="{{ draft_headline }}" placeholder="Título principal de tu diseño" oninput="syncStudioLive()" required>
        <input id="inputSubheadline" class="input-field" type="text" name="subheadline" maxlength="140" value="{{ draft_subheadline }}" placeholder="Subtítulo o idea de apoyo" oninput="syncStudioLive()" required>
        <input id="inputCta" class="input-field" type="text" name="cta" maxlength="45" value="{{ draft_cta }}" placeholder="Texto del botón o llamado a la acción" oninput="syncStudioLive()" required>
        <button type="submit" class="btn-primary" style="margin-top:4px;">Guardar borrador en el estudio</button>
      </form>
    </section>

    <section class="floating-panel">
      <div class="badge-row">
        <span class="pill-blue">BORRADORES GUARDADOS</span>
        <span class="pill-red">{{ drafts|length }} PIEZA(S)</span>
      </div>
      <h2>Tus composiciones recientes</h2>

      {% for item in drafts %}
        <article class="draft-item-card">
          <div class="draft-item-head">
            <span class="draft-item-title">{{ item.headline }}</span>
            <span class="pill-blue">{{ item.format_label }}</span>
          </div>
          <p style="font-size:0.84rem;">{{ item.subheadline }}</p>
          <div class="news-meta-bar" style="margin-top:8px; padding-top:8px;">
            <span>Escena: <strong>{{ item.scene_name }}</strong> · CTA: <strong>{{ item.cta }}</strong></span>
            <form action="/studio/delete/{{ item.id }}" method="post" style="margin:0;">
              <button type="submit" class="react-btn liked" style="padding:4px 9px; font-size:0.72rem;">Eliminar</button>
            </form>
          </div>
        </article>
      {% else %}
        <p style="margin-top:8px;">Aún no has guardado borradores en esta sesión. Ajusta una escena y guarda tu primera pieza.</p>
      {% endfor %}
    </section>
  </main>

  <nav class="bottom-dock">
    <a href="/home" class="dock-btn"><span>Inicio</span></a>
    <a href="/news" class="dock-btn"><span>Noticias</span></a>
    <a href="/studio" class="dock-btn active"><span>Estudio</span></a>
    <a href="/profe-web" class="dock-btn"><span>Profe Web</span></a>
    <a href="/profile" class="dock-btn"><span>Perfil</span></a>
  </nav>

  <script>
    (function() {
      const SCENES_MAP = {
        {% for sc in scenes %}
        "{{ sc.id }}": {
          id: "{{ sc.id }}",
          name: "{{ sc.name }}",
          mood: "{{ sc.mood }}",
          bg_css: "{{ sc.bg_css }}",
          accent: "{{ sc.accent }}",
          tip: "{{ sc.tip }}",
          dark: {{ 'true' if sc.id in ['set-dark-studio', 'set-tricolor-pulse'] else 'false' }}
        }{{ ',' if not loop.last else '' }}
        {% endfor %}
      };
      const SCENE_ORDER = Object.keys(SCENES_MAP);
      let overlaysVisible = true;

      window.selectStudioScene = function(sceneId) {
        const sc = SCENES_MAP[sceneId];
        if (!sc) return;
        document.getElementById("inputSceneId").value = sc.id;
        const frame = document.getElementById("studioCanvasPreview");
        frame.style.background = sc.bg_css;

        const headlineEl = document.getElementById("studioPreviewHeadline");
        const subEl = document.getElementById("studioPreviewSub");
        const ctaEl = document.getElementById("studioPreviewCta");
        const badgeEl = document.getElementById("studioFloatingBadge");
        const moodEl = document.getElementById("studioMoodPill");
        const tipEl = document.getElementById("studioSceneTip");

        headlineEl.style.color = sc.dark ? "#FFFFFF" : "#111827";
        subEl.style.color = sc.dark ? "#E2E8F0" : "#374151";
        ctaEl.style.background = sc.accent;
        ctaEl.style.color = sc.accent === "#FACC15" ? "#111827" : "#FFFFFF";
        badgeEl.textContent = sc.name;
        moodEl.textContent = sc.mood;
        tipEl.textContent = sc.tip;

        document.querySelectorAll(".scene-option-btn").forEach(btn => {
          btn.classList.toggle("active", btn.getAttribute("data-scene-id") === sc.id);
        });
      };

      window.cycleStudioScene = function() {
        const currentId = document.getElementById("inputSceneId").value;
        const idx = SCENE_ORDER.indexOf(currentId);
        const nextId = SCENE_ORDER[(idx + 1) % SCENE_ORDER.length];
        window.selectStudioScene(nextId);
      };

      window.applyStudioPreset = function(headline, subheadline, cta, formatLabel) {
        document.getElementById("inputHeadline").value = headline;
        document.getElementById("inputSubheadline").value = subheadline;
        document.getElementById("inputCta").value = cta;
        const fmtSelect = document.getElementById("inputFormat");
        for (let i = 0; i < fmtSelect.options.length; i++) {
          if (fmtSelect.options[i].value === formatLabel) {
            fmtSelect.selectedIndex = i;
            break;
          }
        }
        window.syncStudioLive();
      };

      window.syncStudioLive = function() {
        const hVal = document.getElementById("inputHeadline").value.trim() || "Tu título principal";
        const sVal = document.getElementById("inputSubheadline").value.trim() || "Tu subtítulo estratégico";
        const cVal = document.getElementById("inputCta").value.trim() || "ACCIÓN";
        const fVal = document.getElementById("inputFormat").value;

        document.getElementById("studioPreviewHeadline").textContent = hVal;
        document.getElementById("studioPreviewSub").textContent = sVal;
        document.getElementById("studioPreviewCta").textContent = cVal;
        document.getElementById("studioFormatBadge").textContent = "Formato: " + fVal;
      };

      window.toggleFloatingOverlays = function() {
        overlaysVisible = !overlaysVisible;
        const badgeEl = document.getElementById("studioFloatingBadge");
        const moodEl = document.getElementById("studioMoodPill");
        const ctaEl = document.getElementById("studioPreviewCta");
        const displayVal = overlaysVisible ? "" : "none";
        if (badgeEl) badgeEl.style.display = displayVal;
        if (moodEl) moodEl.style.display = displayVal;
        if (ctaEl) ctaEl.style.display = overlaysVisible ? "inline-flex" : "none";
      };
    })();
  </script>
</body>
</html>
"""


def _get_scene_by_id(scene_id: str) -> dict:
    for item in STUDIO_SCENES:
        if item["id"] == scene_id:
            return item
    return STUDIO_SCENES[0]


@app.get("/studio")
def studio_workspace():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub", msg="Inicia sesión para entrar al Estudio de Diseño."))

    user_key = user["username"]
    user_drafts = APP_STATE.setdefault("studio_drafts", {}).setdefault(user_key, [])
    active_scene = _get_scene_by_id(request.args.get("scene", STUDIO_SCENES[0]["id"]))
    first_preset = STUDIO_PRESETS[0]

    return render_template_string(
        STUDIO_TEMPLATE,
        scenes=STUDIO_SCENES,
        presets=STUDIO_PRESETS,
        active_scene=active_scene,
        active_format=first_preset["format"],
        draft_headline=first_preset["headline"],
        draft_subheadline=first_preset["subheadline"],
        draft_cta=first_preset["cta"],
        drafts=user_drafts,
        flash_msg=request.args.get("msg", ""),
        flash_error=request.args.get("err", "0") == "1",
    )


@app.post("/studio/save")
def studio_save_draft():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    scene = _get_scene_by_id((request.form.get("scene_id") or "").strip())
    headline = (request.form.get("headline") or "").strip()
    subheadline = (request.form.get("subheadline") or "").strip()
    cta = (request.form.get("cta") or "").strip()
    format_label = (request.form.get("format_label") or "Vertical 9:16").strip()

    if format_label not in {"Vertical 9:16", "Cuadrado 1:1", "Horizontal 16:9"}:
        format_label = "Vertical 9:16"

    if len(headline) < 3 or len(subheadline) < 4:
        return redirect(url_for("studio_workspace", scene=scene["id"], msg="Completa un título y subtítulo válidos antes de guardar.", err=1))

    draft_item = {
        "id": f"draft-{int(datetime.now(timezone.utc).timestamp() * 1000)}",
        "scene_id": scene["id"],
        "scene_name": scene["name"],
        "format_label": format_label,
        "headline": headline[:90],
        "subheadline": subheadline[:140],
        "cta": (cta or "VER MÁS")[:45],
        "saved_at": datetime.now(timezone.utc).isoformat(),
    }
    user_drafts = APP_STATE.setdefault("studio_drafts", {}).setdefault(user["username"], [])
    user_drafts.insert(0, draft_item)
    APP_STATE["studio_drafts"][user["username"]] = user_drafts[:20]

    return redirect(url_for("studio_workspace", scene=scene["id"], msg="Borrador guardado en tu Estudio Visual."))


@app.post("/studio/delete/<draft_id>")
def studio_delete_draft(draft_id: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    user_drafts = APP_STATE.setdefault("studio_drafts", {}).setdefault(user["username"], [])
    APP_STATE["studio_drafts"][user["username"]] = [d for d in user_drafts if d["id"] != draft_id]
    return redirect(url_for("studio_workspace", msg="Borrador eliminado."))
import random

ROULETTE_SEGMENTS = [
    {
        "id": "hook-3s",
        "label": "Gancho 3s",
        "category": "Retención",
        "color": "#0052CC",
        "title": "El error que mata tu alcance en el segundo 2",
        "prompt_idea": "Abre con un corte visual rápido y pregunta directa sobre lo que la audiencia hace mal al empezar.",
        "action_route": "/studio",
    },
    {
        "id": "before-after",
        "label": "Antes / Después",
        "category": "Prueba Visual",
        "color": "#D92D20",
        "title": "Proceso en bruto vs. pieza pulida",
        "prompt_idea": "Muestra cómo pasas de un borrador básico a una composición clara con jerarquía de texto.",
        "action_route": "/studio",
    },
    {
        "id": "fact-check",
        "label": "Dato Clave",
        "category": "Autoridad",
        "color": "#111827",
        "title": "1 regla de oro que nadie aplica en su feed",
        "prompt_idea": "Entrega un consejo concreto en menos de 20 segundos y cierra con una pregunta de dos opciones.",
        "action_route": "/news",
    },
    {
        "id": "challenge-24h",
        "label": "Reto 24h",
        "category": "Comunidad",
        "color": "#2563EB",
        "title": "Prueba este formato hoy y compara resultados",
        "prompt_idea": "Publica una pieza con llamado a comentar una palabra clave y mide cuántas personas responden.",
        "action_route": "/profe-web",
    },
    {
        "id": "myth-breaker",
        "label": "Rompe Mitos",
        "category": "Debate",
        "color": "#EF4444",
        "title": "Por qué publicar todos los días no siempre ayuda",
        "prompt_idea": "Compara cantidad sin foco frente a piezas bien pensadas con mensaje claro y gancho fuerte.",
        "action_route": "/profe-web",
    },
    {
        "id": "quick-checklist",
        "label": "Checklist Pro",
        "category": "Valor Guardable",
        "color": "#0F172A",
        "title": "3 pasos antes de darle a publicar",
        "prompt_idea": "Resume en 3 puntos rápidos cómo revisar título, legibilidad y cierre de tu publicación.",
        "action_route": "/studio",
    },
]

ROULETTE_STYLES = """
<style>
  .roulette-stage-card {
    background: linear-gradient(155deg, #0B1120 0%, #111827 55%, #1E293B 100%);
    color: #FFFFFF;
    border-radius: 22px;
    padding: 18px;
    box-shadow: 0 16px 36px rgba(17, 24, 39, 0.22);
    border: 1px solid rgba(255, 255, 255, 0.12);
    position: relative;
    overflow: hidden;
  }

  .roulette-stage-card h1,
  .roulette-stage-card h2 {
    color: #FFFFFF;
  }

  .roulette-stage-card p {
    color: #CBD5E1;
  }

  .wheel-wrapper {
    position: relative;
    width: 236px;
    height: 236px;
    margin: 18px auto 14px;
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .wheel-pointer {
    position: absolute;
    top: -10px;
    left: 50%;
    transform: translateX(-50%);
    width: 0;
    height: 0;
    border-left: 12px solid transparent;
    border-right: 12px solid transparent;
    border-top: 22px solid #FACC15;
    filter: drop-shadow(0 4px 8px rgba(0, 0, 0, 0.45));
    z-index: 5;
  }

  .wheel-disc {
    width: 224px;
    height: 224px;
    border-radius: 50%;
    background: conic-gradient(
      #0052CC 0deg 60deg,
      #D92D20 60deg 120deg,
      #111827 120deg 180deg,
      #2563EB 180deg 240deg,
      #EF4444 240deg 300deg,
      #0F172A 300deg 360deg
    );
    border: 5px solid #FFFFFF;
    box-shadow: 0 12px 28px rgba(0, 0, 0, 0.45), inset 0 0 18px rgba(255, 255, 255, 0.2);
    position: relative;
    transition: transform 3.2s cubic-bezier(0.14, 0.88, 0.22, 1);
  }

  .wheel-hub {
    position: absolute;
    width: 56px;
    height: 56px;
    border-radius: 50%;
    background: #FFFFFF;
    color: var(--text-main);
    border: 4px solid #FACC15;
    font-size: 0.72rem;
    font-weight: 900;
    letter-spacing: 0.4px;
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 6px 16px rgba(0, 0, 0, 0.35);
    z-index: 4;
    cursor: pointer;
  }

  .wheel-slice-tag {
    position: absolute;
    top: 50%;
    left: 50%;
    transform-origin: 0 0;
    font-size: 0.65rem;
    font-weight: 800;
    color: #FFFFFF;
    text-shadow: 0 1px 3px rgba(0, 0, 0, 0.7);
    pointer-events: none;
    white-space: nowrap;
  }

  .spin-result-box {
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(255, 255, 255, 0.16);
    border-radius: 16px;
    padding: 14px;
    margin-top: 12px;
  }

  .spin-history-item {
    background: #F9FAFB;
    border: 1px solid var(--border-soft);
    border-left: 4px solid var(--accent-red);
    border-radius: 14px;
    padding: 12px;
    margin-top: 10px;
  }
</style>
"""

ROULETTE_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>Ruleta Creativa | C-PRE Marketing</title>
  """ + BASE_STYLES + AUTH_STYLES + HOME_STYLES + ROULETTE_STYLES + """
</head>
<body>
  <div class="spark yellow"></div>
  <div class="spark blue"></div>
  <div class="spark red"></div>

  <header class="top-header">
    <div class="brand-title">C-PRE <span>MARKETING</span></div>
    <form class="search-box" action="/search" method="get">
      <input type="search" name="q" placeholder="Buscar..." aria-label="Buscar">
    </form>
  </header>

  <main class="main-stage">
    <section class="roulette-stage-card">
      <div class="badge-row">
        <span class="pill-blue">ETAPA 6 · RULETA</span>
        <span class="pill-red">GENERADOR DE RETOS</span>
      </div>
      <h1>Ruleta Creativa C-PRE</h1>
      <p>Gira para desbloquear un ángulo de contenido, un gancho o un reto práctico para publicar hoy.</p>

      <div class="wheel-wrapper">
        <div class="wheel-pointer"></div>
        <div id="cpreWheelDisc" class="wheel-disc" style="transform: rotate({{ initial_deg }}deg);">
          {% for seg in segments %}
            {% set angle = loop.index0 * 60 + 30 %}
            <span class="wheel-slice-tag" style="transform: rotate({{ angle - 90 }}deg) translate(46px, -6px);">
              {{ seg.label }}
            </span>
          {% endfor %}
        </div>
        <button type="button" class="wheel-hub" onclick="triggerRouletteSpin()">GIRAR</button>
      </div>

      <form id="rouletteSpinForm" action="/roulette/spin" method="post">
        <input id="inputSpinDeg" type="hidden" name="spin_deg" value="{{ initial_deg }}">
        <input id="inputSegmentId" type="hidden" name="segment_id" value="{{ latest_spin.id }}">
        <button type="submit" class="btn-primary" style="margin-top:8px;">Girar ruleta y guardar reto</button>
      </form>

      <div id="rouletteLiveResult" class="spin-result-box">
        <div class="badge-row" style="margin-bottom:6px;">
          <span id="resCategoryBadge" class="pill-blue">{{ latest_spin.category }}</span>
          <span id="resLabelBadge" class="pill-red">{{ latest_spin.label }}</span>
        </div>
        <h2 id="resTitleText">{{ latest_spin.title }}</h2>
        <p id="resIdeaText" style="margin-top:4px; font-size:0.86rem;">{{ latest_spin.prompt_idea }}</p>
        <div style="margin-top:10px;">
          <a id="resActionLink" href="{{ latest_spin.action_route }}" style="color:#FACC15; font-weight:800; text-decoration:none; font-size:0.84rem;">
            Llevar esta idea al módulo →
          </a>
        </div>
      </div>
    </section>

    <section class="floating-panel">
      <div class="badge-row">
        <span class="pill-blue">HISTORIAL DE GIROS</span>
        <span class="pill-red">{{ history|length }} REGISTRO(S)</span>
      </div>
      <h2>Últimos retos obtenidos</h2>
      {% for item in history %}
        <article class="spin-history-item">
          <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:4px;">
            <strong style="font-size:0.9rem; color:var(--text-main);">{{ item.label }} · {{ item.category }}</strong>
            <span class="pill-blue">{{ item.spun_at_short }}</span>
          </div>
          <p style="font-size:0.84rem; color:var(--text-main); font-weight:600;">{{ item.title }}</p>
          <p style="font-size:0.8rem; margin-top:3px;">{{ item.prompt_idea }}</p>
        </article>
      {% else %}
        <p style="margin-top:8px;">Todavía no has guardado giros en esta sesión. ¡Gira la ruleta arriba!</p>
      {% endfor %}
    </section>
  </main>

  <nav class="bottom-dock">
    <a href="/home" class="dock-btn"><span>Inicio</span></a>
    <a href="/roulette" class="dock-btn active"><span>Ruleta</span></a>
    <a href="/studio" class="dock-btn"><span>Estudio</span></a>
    <a href="/profe-web" class="dock-btn"><span>Profe Web</span></a>
    <a href="/profile" class="dock-btn"><span>Perfil</span></a>
  </nav>

  <script>
    (function() {
      const SEGMENTS = [
        {% for seg in segments %}
        {
          id: "{{ seg.id }}",
          label: "{{ seg.label }}",
          category: "{{ seg.category }}",
          title: "{{ seg.title|e }}",
          prompt_idea: "{{ seg.prompt_idea|e }}",
          action_route: "{{ seg.action_route }}"
        }{{ ',' if not loop.last else '' }}
        {% endfor %}
      ];
      let currentDeg = {{ initial_deg }};
      let isSpinning = false;

      window.triggerRouletteSpin = function() {
        if (isSpinning || !SEGMENTS.length) return;
        isSpinning = true;

        const sliceSize = 360 / SEGMENTS.length;
        const chosenIdx = Math.floor(Math.random() * SEGMENTS.length);
        const chosen = SEGMENTS[chosenIdx];
        const extraTurns = 5 * 360;
        const targetSliceCenter = chosenIdx * sliceSize + sliceSize / 2;
        const normalizedCurrent = ((currentDeg % 360) + 360) % 360;
        const deltaToCenter = ((360 - targetSliceCenter - normalizedCurrent) % 360 + 360) % 360;
        currentDeg = currentDeg + extraTurns + deltaToCenter;

        const wheel = document.getElementById("cpreWheelDisc");
        if (wheel) {
          wheel.style.transform = "rotate(" + currentDeg + "deg)";
        }

        document.getElementById("inputSpinDeg").value = currentDeg;
        document.getElementById("inputSegmentId").value = chosen.id;

        setTimeout(function() {
          document.getElementById("resCategoryBadge").textContent = chosen.category;
          document.getElementById("resLabelBadge").textContent = chosen.label;
          document.getElementById("resTitleText").textContent = chosen.title;
          document.getElementById("resIdeaText").textContent = chosen.prompt_idea;
          document.getElementById("resActionLink").href = chosen.action_route;
          isSpinning = false;
        }, 3200);
      };
    })();
  </script>
</body>
</html>
"""


def _get_segment_by_id(seg_id: str) -> dict:
    for item in ROULETTE_SEGMENTS:
        if item["id"] == seg_id:
            return item
    return random.choice(ROULETTE_SEGMENTS)


@app.get("/roulette")
def roulette_hub():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub", msg="Inicia sesión para girar la Ruleta Creativa."))

    user_history = APP_STATE.setdefault("roulette_history", {}).setdefault(user["username"], [])
    latest = user_history[0] if user_history else ROULETTE_SEGMENTS[0]
    initial_deg = int(latest.get("spin_deg", 0))

    return render_template_string(
        ROULETTE_TEMPLATE,
        segments=ROULETTE_SEGMENTS,
        latest_spin=latest,
        initial_deg=initial_deg,
        history=user_history[:12],
    )


@app.post("/roulette/spin")
def roulette_save_spin():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    seg_id = (request.form.get("segment_id") or "").strip()
    try:
        spin_deg = int(request.form.get("spin_deg") or "0")
    except ValueError:
        spin_deg = 0

    chosen = _get_segment_by_id(seg_id)
    now_dt = datetime.now(timezone.utc)
    record = {
        "id": chosen["id"],
        "label": chosen["label"],
        "category": chosen["category"],
        "title": chosen["title"],
        "prompt_idea": chosen["prompt_idea"],
        "action_route": chosen["action_route"],
        "spin_deg": spin_deg,
        "spun_at_short": now_dt.strftime("%H:%M"),
        "spun_at_iso": now_dt.isoformat(),
    }

    user_history = APP_STATE.setdefault("roulette_history", {}).setdefault(user["username"], [])
    user_history.insert(0, record)
    APP_STATE["roulette_history"][user["username"]] = user_history[:25]

    return redirect(url_for("roulette_hub"))
import json
import urllib.error
import urllib.request

PROFE_WEB_MODES = [
    {
        "id": "hooks-viral",
        "label": "Ganchos y Retención",
        "badge": "VIRALIDAD",
        "placeholder": "Ej. Dame 3 ideas de apertura para un video corto sobre cómo mejorar la presentación de un producto...",
        "starter_prompt": "Dame 3 ganchos directos para abrir un video de 20 segundos y mantener la atención desde el segundo uno.",
    },
    {
        "id": "copy-sales",
        "label": "Copy y Conversión",
        "badge": "VENTAS",
        "placeholder": "Ej. Redacta un texto corto para promocionar un servicio o propuesta sin sonar forzado...",
        "starter_prompt": "Ayúdame a redactar un copy claro y persuasivo para invitar a las personas a probar una propuesta nueva.",
    },
    {
        "id": "content-plan",
        "label": "Plan de Contenido",
        "badge": "ESTRATEGIA",
        "placeholder": "Ej. Organiza una secuencia de 4 publicaciones para esta semana combinando valor, prueba y acción...",
        "starter_prompt": "Armemos un mini plan de 4 piezas de contenido para esta semana con enfoque práctico y variado.",
    },
    {
        "id": "creative-review",
        "label": "Revisión Creativa",
        "badge": "PULIDO",
        "placeholder": "Ej. Revisa este borrador de idea o título y dime cómo hacerlo más claro y llamativo...",
        "starter_prompt": "Revisa cómo puedo hacer más claro, corto y contundente el mensaje central de mi próxima publicación.",
    },
]

PROFE_WEB_STYLES = """
<style>
  .profe-hero-card {
    background: linear-gradient(145deg, #090D16 0%, #0F172A 55%, #172554 100%);
    color: #FFFFFF;
    border-radius: 22px;
    padding: 18px;
    border: 1px solid rgba(56, 189, 248, 0.25);
    box-shadow: 0 16px 36px rgba(15, 23, 42, 0.24);
  }

  .profe-hero-card h1,
  .profe-hero-card h2 {
    color: #FFFFFF;
  }

  .profe-hero-card p {
    color: #CBD5E1;
  }

  .profe-status-strip {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    flex-wrap: wrap;
    margin-top: 12px;
    padding-top: 10px;
    border-top: 1px solid rgba(255, 255, 255, 0.14);
    font-size: 0.78rem;
    color: #E2E8F0;
  }

  .mode-tabs-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
    margin-top: 10px;
  }

  .mode-tab-btn {
    border: 1.5px solid var(--border-soft);
    background: #F9FAFB;
    color: var(--text-main);
    border-radius: 13px;
    padding: 9px 11px;
    text-align: left;
    font-size: 0.8rem;
    font-weight: 800;
    cursor: pointer;
    transition: all 0.18s ease;
  }

  .mode-tab-btn.active {
    border-color: var(--accent-blue);
    background: rgba(0, 82, 204, 0.09);
    color: var(--accent-blue);
  }

  .chat-thread-box {
    display: flex;
    flex-direction: column;
    gap: 12px;
    margin-top: 10px;
  }

  .msg-bubble-user {
    align-self: flex-end;
    max-width: 88%;
    background: var(--accent-blue);
    color: #FFFFFF;
    border-radius: 16px 16px 4px 16px;
    padding: 12px 14px;
    font-size: 0.88rem;
    line-height: 1.45;
    box-shadow: 0 6px 16px rgba(0, 82, 204, 0.2);
  }

  .msg-bubble-ai {
    align-self: flex-start;
    max-width: 94%;
    background: #F8FAFC;
    color: var(--text-main);
    border: 1px solid var(--border-soft);
    border-left: 4px solid var(--accent-red);
    border-radius: 16px 16px 16px 4px;
    padding: 13px 15px;
    font-size: 0.88rem;
    line-height: 1.5;
    white-space: pre-line;
    box-shadow: 0 6px 16px rgba(17, 24, 39, 0.05);
  }

  .msg-meta-line {
    font-size: 0.7rem;
    font-weight: 700;
    opacity: 0.78;
    margin-bottom: 4px;
    display: flex;
    justify-content: space-between;
    gap: 8px;
  }
</style>
"""

PROFE_WEB_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>Profe Web IA | C-PRE Marketing</title>
  """ + BASE_STYLES + AUTH_STYLES + HOME_STYLES + PROFE_WEB_STYLES + """
</head>
<body>
  <div class="spark yellow"></div>
  <div class="spark blue"></div>
  <div class="spark red"></div>

  <header class="top-header">
    <div class="brand-title">C-PRE <span>MARKETING</span></div>
    <form class="search-box" action="/search" method="get">
      <input type="search" name="q" placeholder="Buscar..." aria-label="Buscar">
    </form>
  </header>

  <main class="main-stage">
    <section class="profe-hero-card">
      <div class="badge-row">
        <span class="pill-blue">ETAPA 7 · PROFE WEB</span>
        <span class="pill-red">MENTOR ESTRATÉGICO</span>
      </div>
      <h1>Profe Web C-PRE</h1>
      <p>
        Tu asistente para ganchos, copys, planes de contenido y revisión rápida de ideas de marketing.
      </p>
      <div class="profe-status-strip">
        <span>Motor: <strong>{{ engine_label }}</strong></span>
        <form action="/profe-web/clear" method="post" style="margin:0;">
          <button type="submit" class="react-btn" style="padding:4px 10px; font-size:0.74rem;">Limpiar chat</button>
        </form>
      </div>
    </section>

    {% if flash_msg %}
      <div class="flash-banner {{ 'flash-err' if flash_error else 'flash-ok' }}">
        {{ flash_msg }}
      </div>
    {% endif %}

    <section class="floating-panel">
      <h2>1. Elige el enfoque de la consulta</h2>
      <div class="mode-tabs-grid">
        {% for m in modes %}
          <button type="button"
                  class="mode-tab-btn {{ 'active' if m.id == active_mode.id else '' }}"
                  data-mode-id="{{ m.id }}"
                  onclick="selectProfeMode('{{ m.id }}')">
            {{ m.label }}
          </button>
        {% endfor %}
      </div>

      <div class="preset-row">
        {% for m in modes %}
          <button type="button"
                  class="preset-pill-btn"
                  onclick="fillStarterPrompt('{{ m.id }}', '{{ m.starter_prompt|e }}')">
            Ejemplo: {{ m.badge }}
          </button>
        {% endfor %}
      </div>

      <form class="form-stack" action="/profe-web/ask" method="post" style="margin-top:12px;">
        <input id="inputProfeMode" type="hidden" name="mode_id" value="{{ active_mode.id }}">
        <textarea id="inputProfePrompt"
                  class="textarea-field"
                  name="prompt"
                  maxlength="900"
                  placeholder="{{ active_mode.placeholder }}"
                  required></textarea>
        <button type="submit" class="btn-primary" style="margin-top:4px;">Consultar a Profe Web</button>
      </form>
    </section>

    <section class="floating-panel">
      <div class="badge-row">
        <span class="pill-blue">CONVERSACIÓN ACTIVA</span>
        <span class="pill-red">{{ messages|length }} MENSAJE(S)</span>
      </div>
      <h2>Bitácora de estrategia</h2>

      <div class="chat-thread-box">
        {% for msg in messages %}
          {% if msg.role == 'user' %}
            <div class="msg-bubble-user">
              <div class="msg-meta-line">
                <span>Tú · {{ msg.mode_label }}</span>
                <span>{{ msg.time_short }}</span>
              </div>
              <div>{{ msg.content }}</div>
            </div>
          {% else %}
            <div class="msg-bubble-ai">
              <div class="msg-meta-line">
                <span>Profe Web · {{ msg.source_tag }}</span>
                <span>{{ msg.time_short }}</span>
              </div>
              <div>{{ msg.content }}</div>
            </div>
          {% endif %}
        {% else %}
          <p style="margin-top:6px;">
            Escribe una pregunta o usa uno de los ejemplos de arriba para iniciar tu sesión con Profe Web.
          </p>
        {% endfor %}
      </div>
    </section>
  </main>

  <nav class="bottom-dock">
    <a href="/home" class="dock-btn"><span>Inicio</span></a>
    <a href="/news" class="dock-btn"><span>Noticias</span></a>
    <a href="/studio" class="dock-btn"><span>Estudio</span></a>
    <a href="/profe-web" class="dock-btn active"><span>Profe Web</span></a>
    <a href="/profile" class="dock-btn"><span>Perfil</span></a>
  </nav>

  <script>
    (function() {
      const MODE_META = {
        {% for m in modes %}
        "{{ m.id }}": {
          label: "{{ m.label|e }}",
          placeholder: "{{ m.placeholder|e }}"
        }{{ ',' if not loop.last else '' }}
        {% endfor %}
      };

      window.selectProfeMode = function(modeId) {
        const info = MODE_META[modeId];
        if (!info) return;
        document.getElementById("inputProfeMode").value = modeId;
        const promptEl = document.getElementById("inputProfePrompt");
        if (promptEl) {
          promptEl.placeholder = info.placeholder;
        }
        document.querySelectorAll(".mode-tab-btn").forEach(btn => {
          btn.classList.toggle("active", btn.getAttribute("data-mode-id") === modeId);
        });
      };

      window.fillStarterPrompt = function(modeId, sampleText) {
        window.selectProfeMode(modeId);
        const promptEl = document.getElementById("inputProfePrompt");
        if (promptEl) {
          promptEl.value = sampleText;
          promptEl.focus();
        }
      };
    })();
  </script>
</body>
</html>
"""


def _get_profe_mode(mode_id: str) -> dict:
    for item in PROFE_WEB_MODES:
        if item["id"] == mode_id:
            return item
    return PROFE_WEB_MODES[0]


def _local_mentor_fallback(mode_id: str, prompt_text: str) -> tuple[str, str]:
    clean_topic = " ".join(prompt_text.strip().split())
    short_topic = clean_topic[:95] + ("..." if len(clean_topic) > 95 else "")

    if mode_id == "hooks-viral":
        reply = (
            f"Enfoque para '{short_topic}':\n"
            "1. Gancho directo: 'Si tu pieza no atrapa en 2 segundos, el resto del mensaje se pierde.'\n"
            "2. Contraste visual: muestra primero el resultado final o el error común y luego explica el porqué.\n"
            "3. Cierre activo: haz una pregunta corta que obligue a elegir entre dos opciones en comentarios."
        )
    elif mode_id == "copy-sales":
        reply = (
            f"Estructura recomendada para '{short_topic}':\n"
            "• Apertura: nombra el problema real que quieres resolver hoy.\n"
            "• Promesa clara: explica qué beneficio concreto obtiene quien actúa.\n"
            "• Llamado a la acción: usa una sola instrucción simple y directa sin rodeos."
        )
    elif mode_id == "content-plan":
        reply = (
            f"Secuencia sugerida para '{short_topic}':\n"
            "• Pieza 1 (Atracción): gancho rápido o mito frecuente del nicho.\n"
            "• Pieza 2 (Autoridad): paso a paso práctico o demostración corta.\n"
            "• Pieza 3 (Prueba): antes/después, caso real o lección aprendida.\n"
            "• Pieza 4 (Conversión): invitación clara a comentar, guardar o escribir."
        )
    else:
        reply = (
            f"Revisión rápida sobre '{short_topic}':\n"
            "• Claridad: deja una sola idea principal por pantalla o párrafo.\n"
            "• Ritmo: acorta las frases largas y destaca la palabra clave en negrita o contraste.\n"
            "• Cierre: termina con un siguiente paso concreto para el lector o espectador."
        )
    return reply, "Guía Local C-PRE"


def _call_gemini_profe_web(mode_label: str, prompt_text: str) -> tuple[str, str]:
    api_key = (app.config.get("GOOGLE_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()
    if not api_key:
        return _local_mentor_fallback(
            next((m["id"] for m in PROFE_WEB_MODES if m["label"] == mode_label), "creative-review"),
            prompt_text,
        )

    endpoint = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.5-flash:generateContent?key={api_key}"
    )
    payload = {
        "systemInstruction": {
            "parts": [
                {
                    "text": (
                        "Eres Profe Web, un mentor práctico, claro y directo de marketing digital, "
                        "creación de contenido, guiones y estrategia comercial dentro de C-PRE Marketing. "
                        "Responde en español, con estructura limpia y accionable, sin relleno innecesario."
                    )
                }
            ]
        },
        "contents": [
            {
                "role": "user",
                "parts": [{"text": f"[Modo: {mode_label}]\n{prompt_text}"}],
            }
        ],
    }

    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=18) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        candidates = data.get("candidates") or []
        parts = (((candidates[0] or {}).get("content") or {}).get("parts")) or []
        text_out = "".join(str(p.get("text", "")) for p in parts if isinstance(p, dict)).strip()
        if text_out:
            return text_out, "Gemini API"
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError, KeyError, IndexError):
        pass

    return _local_mentor_fallback(
        next((m["id"] for m in PROFE_WEB_MODES if m["label"] == mode_label), "creative-review"),
        prompt_text,
    )


@app.get("/profe-web")
def profe_web_hub():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub", msg="Inicia sesión para hablar con Profe Web."))

    has_key = bool((app.config.get("GOOGLE_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip())
    engine_label = "Gemini Conectado" if has_key else "Guía Local (Listo para API)"
    active_mode = _get_profe_mode(request.args.get("mode", PROFE_WEB_MODES[0]["id"]))
    messages = APP_STATE.setdefault("profe_web_chats", {}).setdefault(user["username"], [])

    return render_template_string(
        PROFE_WEB_TEMPLATE,
        modes=PROFE_WEB_MODES,
        active_mode=active_mode,
        messages=messages[-24:],
        engine_label=engine_label,
        flash_msg=request.args.get("msg", ""),
        flash_error=request.args.get("err", "0") == "1",
    )


@app.post("/profe-web/ask")
def profe_web_ask():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    mode_obj = _get_profe_mode((request.form.get("mode_id") or "").strip())
    prompt_text = (request.form.get("prompt") or "").strip()
    if len(prompt_text) < 3:
        return redirect(url_for("profe_web_hub", mode=mode_obj["id"], msg="Escribe una consulta un poco más clara.", err=1))

    now_dt = datetime.now(timezone.utc)
    time_short = now_dt.strftime("%H:%M")
    user_key = user["username"]
    chat_list = APP_STATE.setdefault("profe_web_chats", {}).setdefault(user_key, [])

    chat_list.append(
        {
            "role": "user",
            "mode_label": mode_obj["label"],
            "content": prompt_text[:900],
            "time_short": time_short,
        }
    )

    ai_reply, source_tag = _call_gemini_profe_web(mode_obj["label"], prompt_text[:900])
    chat_list.append(
        {
            "role": "assistant",
            "source_tag": source_tag,
            "content": ai_reply,
            "time_short": time_short,
        }
    )
    APP_STATE["profe_web_chats"][user_key] = chat_list[-40:]

    return redirect(url_for("profe_web_hub", mode=mode_obj["id"]))


@app.post("/profe-web/clear")
def profe_web_clear():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    APP_STATE.setdefault("profe_web_chats", {})[user["username"]] = []
    return redirect(url_for("profe_web_hub", msg="Historial de Profe Web limpiado."))
CAMPAIGN_OBJECTIVES = [
    {
        "id": "reach-growth",
        "label": "Alcance y Descubrimiento",
        "color": "#0052CC",
        "kpi_label": "Impresiones / Vistas",
        "default_target": 5000,
    },
    {
        "id": "engagement-boost",
        "label": "Interacción y Comunidad",
        "color": "#D92D20",
        "kpi_label": "Guardados / Comentarios",
        "default_target": 450,
    },
    {
        "id": "lead-conversion",
        "label": "Conversión y Clics",
        "color": "#0F172A",
        "kpi_label": "Clics / Leads",
        "default_target": 180,
    },
    {
        "id": "brand-launch",
        "label": "Lanzamiento de Pieza",
        "color": "#2563EB",
        "kpi_label": "Reproducciones Completas",
        "default_target": 2500,
    },
]

CAMPAIGN_CHANNELS = [
    "TikTok",
    "Instagram",
    "YouTube",
    "Facebook",
    "Multiplataforma",
]

CAMPAIGN_STYLES = """
<style>
  .campaign-hero {
    background: linear-gradient(145deg, #090D16 0%, #111827 58%, #1E293B 100%);
    color: #FFFFFF;
    border-radius: 22px;
    padding: 18px;
    border: 1px solid rgba(255, 255, 255, 0.12);
    box-shadow: 0 16px 36px rgba(17, 24, 39, 0.22);
  }

  .campaign-hero h1,
  .campaign-hero h2 {
    color: #FFFFFF;
  }

  .campaign-hero p {
    color: #CBD5E1;
  }

  .campaign-card {
    background: rgba(255, 255, 255, 0.97);
    border: 1px solid var(--border-soft);
    border-radius: 18px;
    padding: 15px;
    box-shadow: 0 8px 22px rgba(17, 24, 39, 0.06);
    animation: popIn 0.28s ease-out;
  }

  .campaign-card-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    flex-wrap: wrap;
    margin-bottom: 6px;
  }

  .campaign-title-txt {
    font-size: 1rem;
    font-weight: 800;
    color: var(--text-main);
  }

  .status-badge {
    font-size: 0.72rem;
    font-weight: 800;
    padding: 4px 10px;
    border-radius: 999px;
    text-transform: uppercase;
  }

  .status-active {
    background: rgba(0, 82, 204, 0.12);
    color: var(--accent-blue);
  }

  .status-paused {
    background: rgba(250, 204, 21, 0.22);
    color: #854D0E;
  }

  .status-completed {
    background: rgba(16, 185, 129, 0.15);
    color: #065F46;
  }

  .progress-track {
    width: 100%;
    height: 9px;
    border-radius: 999px;
    background: #E5E7EB;
    overflow: hidden;
    margin-top: 10px;
  }

  .progress-fill {
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, var(--accent-blue) 0%, var(--accent-red) 100%);
    transition: width 0.35s ease;
  }

  .campaign-stats-line {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-top: 7px;
    font-size: 0.78rem;
    font-weight: 700;
    color: var(--text-muted);
  }

  .inline-step-form {
    display: flex;
    gap: 8px;
    align-items: center;
    margin-top: 12px;
    flex-wrap: wrap;
  }

  .inline-step-form input[type="number"] {
    width: 105px;
    padding: 7px 10px;
    border-radius: 10px;
    border: 1.5px solid var(--border-soft);
    font-size: 0.84rem;
    font-weight: 700;
    background: #F9FAFB;
    color: var(--text-main);
  }
</style>
"""

CAMPAIGNS_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>Gestor de Campañas | C-PRE Marketing</title>
  """ + BASE_STYLES + AUTH_STYLES + HOME_STYLES + NEWS_STYLES + CAMPAIGN_STYLES + """
</head>
<body>
  <div class="spark yellow"></div>
  <div class="spark blue"></div>
  <div class="spark red"></div>

  <header class="top-header">
    <div class="brand-title">C-PRE <span>MARKETING</span></div>
    <form class="search-box" action="/search" method="get">
      <input type="search" name="q" placeholder="Buscar..." aria-label="Buscar">
    </form>
  </header>

  <main class="main-stage">
    <section class="campaign-hero">
      <div class="badge-row">
        <span class="pill-blue">ETAPA 8 · CAMPAÑAS</span>
        <span class="pill-red">PLANIFICACIÓN Y METAS</span>
      </div>
      <h1>Gestor de Campañas</h1>
      <p>
        Organiza tus lanzamientos por canal, define metas medibles y registra el avance real de cada pieza.
      </p>
      <div class="profe-status-strip">
        <span>Activas: <strong>{{ active_count }}</strong></span>
        <span>Completadas: <strong>{{ completed_count }}</strong></span>
        <span>Total: <strong>{{ campaigns|length }}</strong></span>
      </div>
    </section>

    {% if flash_msg %}
      <div class="flash-banner {{ 'flash-err' if flash_error else 'flash-ok' }}">
        {{ flash_msg }}
      </div>
    {% endif %}

    <section class="floating-panel">
      <h2>Nueva campaña</h2>
      <form class="form-stack" action="/campaigns/create" method="post" style="margin-top:10px;">
        <input class="input-field" type="text" name="name" maxlength="95" placeholder="Nombre de la campaña (ej. Drop Fin de Semana)" required>

        <select class="select-field" name="channel">
          {% for ch in channels %}
            <option value="{{ ch }}">Canal: {{ ch }}</option>
          {% endfor %}
        </select>

        <select id="selectCampaignObj" class="select-field" name="objective_id" onchange="syncCampaignDefaultGoal()">
          {% for obj in objectives %}
            <option value="{{ obj.id }}" data-goal="{{ obj.default_target }}">
              Objetivo: {{ obj.label }} ({{ obj.kpi_label }})
            </option>
          {% endfor %}
        </select>

        <input id="inputGoalValue" class="input-field" type="number" name="goal_value" min="10" max="10000000" value="5000" placeholder="Meta numérica (ej. 5000)" required>

        <textarea class="textarea-field" name="brief" maxlength="360" placeholder="Mensaje central, ángulo de gancho o nota clave de ejecución..." required></textarea>

        <button type="submit" class="btn-primary" style="margin-top:4px;">Crear campaña</button>
      </form>
    </section>

    <div class="filter-chips">
      {% for st in status_filters %}
        <a href="/campaigns?status={{ st }}" class="filter-chip {{ 'active' if active_status == st else '' }}">{{ st }}</a>
      {% endfor %}
    </div>

    {% for c in campaigns %}
      <article class="campaign-card">
        <div class="campaign-card-top">
          <span class="campaign-title-txt">{{ c.name }}</span>
          <span class="status-badge status-{{ c.status }}">{{ c.status_label }}</span>
        </div>

        <div class="badge-row">
          <span class="pill-blue">{{ c.channel }}</span>
          <span class="pill-red">{{ c.objective_label }}</span>
        </div>

        <p style="font-size:0.85rem;">{{ c.brief }}</p>

        <div class="progress-track">
          <div class="progress-fill" style="width: {{ c.progress_pct }}%;"></div>
        </div>

        <div class="campaign-stats-line">
          <span>{{ c.current_value }} / {{ c.goal_value }} · {{ c.kpi_label }}</span>
          <span>{{ c.progress_pct }}%</span>
        </div>

        <form class="inline-step-form" action="/campaigns/progress/{{ c.id }}" method="post">
          <input type="number" name="delta_value" min="1" max="1000000" value="250" aria-label="Sumar avance">
          <button type="submit" class="react-btn saved">+ Sumar avance</button>
        </form>

        <div class="news-actions">
          <form action="/campaigns/status/{{ c.id }}" method="post" style="margin:0;">
            <button type="submit" class="react-btn">
              {{ 'Reanudar' if c.status == 'paused' else 'Pausar' }}
            </button>
          </form>
          <form action="/campaigns/complete/{{ c.id }}" method="post" style="margin:0;">
            <button type="submit" class="react-btn liked">Marcar meta</button>
          </form>
          <form action="/campaigns/delete/{{ c.id }}" method="post" style="margin:0;">
            <button type="submit" class="react-btn">Eliminar</button>
          </form>
        </div>
      </article>
    {% else %}
      <section class="floating-panel">
        <h2>Sin campañas en este filtro</h2>
        <p>Crea tu primera campaña arriba o cambia el filtro de estado para revisar tus registros.</p>
      </section>
    {% endfor %}
  </main>

  <nav class="bottom-dock">
    <a href="/home" class="dock-btn"><span>Inicio</span></a>
    <a href="/news" class="dock-btn"><span>Noticias</span></a>
    <a href="/studio" class="dock-btn"><span>Estudio</span></a>
    <a href="/profe-web" class="dock-btn"><span>Profe Web</span></a>
    <a href="/profile" class="dock-btn active"><span>Perfil</span></a>
  </nav>

  <script>
    (function() {
      window.syncCampaignDefaultGoal = function() {
        const sel = document.getElementById("selectCampaignObj");
        const goalInp = document.getElementById("inputGoalValue");
        if (!sel || !goalInp) return;
        const opt = sel.options[sel.selectedIndex];
        const suggested = opt ? opt.getAttribute("data-goal") : null;
        if (suggested) {
          goalInp.value = suggested;
        }
      };
    })();
  </script>
</body>
</html>
"""


def _get_campaign_objective(obj_id: str) -> dict:
    for item in CAMPAIGN_OBJECTIVES:
        if item["id"] == obj_id:
            return item
    return CAMPAIGN_OBJECTIVES[0]


def _seed_user_campaigns(username: str) -> list:
    store = APP_STATE.setdefault("user_campaigns", {})
    if username not in store:
        now_iso = datetime.now(timezone.utc).isoformat()
        store[username] = [
            {
                "id": "camp-init-1",
                "name": "Ganchos Cortos Semana 1",
                "channel": "TikTok",
                "objective_id": "reach-growth",
                "objective_label": "Alcance y Descubrimiento",
                "kpi_label": "Impresiones / Vistas",
                "goal_value": 5000,
                "current_value": 1850,
                "brief": "Probar 3 aperturas distintas con corte rápido y texto limpio en pantalla.",
                "status": "active",
                "created_at": now_iso,
            },
            {
                "id": "camp-init-2",
                "name": "Carrusel de Valor y Guardados",
                "channel": "Instagram",
                "objective_id": "engagement-boost",
                "objective_label": "Interacción y Comunidad",
                "kpi_label": "Guardados / Comentarios",
                "goal_value": 450,
                "current_value": 210,
                "brief": "Publicar secuencia educativa con cierre de pregunta para impulsar guardados.",
                "status": "active",
                "created_at": now_iso,
            },
        ]
    return store[username]


def _enrich_campaign(c: dict) -> dict:
    item = dict(c)
    goal = max(1, int(item.get("goal_value", 1)))
    curr = max(0, int(item.get("current_value", 0)))
    pct = min(100, int(round((curr / goal) * 100)))
    item["progress_pct"] = pct
    status_val = item.get("status", "active")
    status_map = {
        "active": "Activa",
        "paused": "Pausada",
        "completed": "Completada",
    }
    item["status_label"] = status_map.get(status_val, "Activa")
    return item


@app.get("/campaigns")
def campaigns_hub():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub", msg="Inicia sesión para gestionar tus campañas."))

    raw_list = _seed_user_campaigns(user["username"])
    active_status = (request.args.get("status") or "Todas").strip()
    status_filters = ["Todas", "Activas", "Pausadas", "Completadas"]

    status_key_map = {
        "Activas": "active",
        "Pausadas": "paused",
        "Completadas": "completed",
    }

    enriched_all = [_enrich_campaign(c) for c in raw_list]
    if active_status in status_key_map:
        target_st = status_key_map[active_status]
        filtered = [c for c in enriched_all if c["status"] == target_st]
    else:
        filtered = enriched_all

    active_count = sum(1 for c in enriched_all if c["status"] == "active")
    completed_count = sum(1 for c in enriched_all if c["status"] == "completed")

    return render_template_string(
        CAMPAIGNS_TEMPLATE,
        campaigns=filtered,
        channels=CAMPAIGN_CHANNELS,
        objectives=CAMPAIGN_OBJECTIVES,
        status_filters=status_filters,
        active_status=active_status,
        active_count=active_count,
        completed_count=completed_count,
        flash_msg=request.args.get("msg", ""),
        flash_error=request.args.get("err", "0") == "1",
    )


@app.post("/campaigns/create")
def campaigns_create():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    name = (request.form.get("name") or "").strip()
    channel = (request.form.get("channel") or "Multiplataforma").strip()
    if channel not in CAMPAIGN_CHANNELS:
        channel = "Multiplataforma"

    obj = _get_campaign_objective((request.form.get("objective_id") or "").strip())
    brief = (request.form.get("brief") or "").strip()
    try:
        goal_value = int(request.form.get("goal_value") or obj["default_target"])
    except ValueError:
        goal_value = obj["default_target"]

    goal_value = max(10, min(10000000, goal_value))
    if len(name) < 3 or len(brief) < 6:
        return redirect(url_for("campaigns_hub", msg="Escribe un nombre y una nota breve válida para la campaña.", err=1))

    camp_list = _seed_user_campaigns(user["username"])
    new_camp = {
        "id": f"camp-{int(datetime.now(timezone.utc).timestamp() * 1000)}",
        "name": name[:95],
        "channel": channel,
        "objective_id": obj["id"],
        "objective_label": obj["label"],
        "kpi_label": obj["kpi_label"],
        "goal_value": goal_value,
        "current_value": 0,
        "brief": brief[:360],
        "status": "active",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    camp_list.insert(0, new_camp)
    APP_STATE["user_campaigns"][user["username"]] = camp_list[:30]

    return redirect(url_for("campaigns_hub", msg="Campaña creada y lista para seguir su avance."))


@app.post("/campaigns/progress/<camp_id>")
def campaigns_add_progress(camp_id: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    try:
        delta = int(request.form.get("delta_value") or "0")
    except ValueError:
        delta = 0

    if delta <= 0:
        return redirect(url_for("campaigns_hub", msg="Ingresa un valor de avance mayor que cero.", err=1))

    camp_list = _seed_user_campaigns(user["username"])
    for c in camp_list:
        if c["id"] == camp_id:
            c["current_value"] = int(c.get("current_value", 0)) + delta
            if c["current_value"] >= int(c.get("goal_value", 1)):
                c["status"] = "completed"
            elif c.get("status") == "paused":
                c["status"] = "active"
            break

    return redirect(url_for("campaigns_hub", msg="Avance registrado en la campaña."))


@app.post("/campaigns/status/<camp_id>")
def campaigns_toggle_status(camp_id: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    camp_list = _seed_user_campaigns(user["username"])
    for c in camp_list:
        if c["id"] == camp_id:
            c["status"] = "active" if c.get("status") == "paused" else "paused"
            break

    return redirect(url_for("campaigns_hub", msg="Estado de la campaña actualizado."))


@app.post("/campaigns/complete/<camp_id>")
def campaigns_mark_completed(camp_id: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    camp_list = _seed_user_campaigns(user["username"])
    for c in camp_list:
        if c["id"] == camp_id:
            c["status"] = "completed"
            c["current_value"] = max(int(c.get("current_value", 0)), int(c.get("goal_value", 1)))
            break

    return redirect(url_for("campaigns_hub", msg="Campaña marcada como completada."))


@app.post("/campaigns/delete/<camp_id>")
def campaigns_delete(camp_id: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    camp_list = _seed_user_campaigns(user["username"])
    APP_STATE["user_campaigns"][user["username"]] = [c for c in camp_list if c["id"] != camp_id]
    return redirect(url_for("campaigns_hub", msg="Campaña eliminada."))
HOOK_TEMPLATES_LIBRARY = [
    {
        "id": "tpl-contraste-2s",
        "title": "El corte que salva tus primeros 2 segundos",
        "category": "Retención",
        "format_tag": "Video Corto 9:16",
        "hook_line": "Si tu video empieza lento, nadie llega a ver tu mejor idea.",
        "body_script": "Muestra primero el resultado o el cambio visual en el segundo cero. Luego explica en dos frases cortas cómo se hace y cierra con una pregunta directa.",
        "cta_line": "Guarda este patrón y pruébalo en tu próxima pieza.",
    },
    {
        "id": "tpl-error-comun",
        "title": "Error frecuente que frena el crecimiento orgánico",
        "category": "Estrategia",
        "format_tag": "Carrusel / Reel",
        "hook_line": "Casi todos cometen este fallo al publicar sin revisar el cierre.",
        "body_script": "Señala el error exacto de forma directa, muestra la alternativa limpia y explica por qué aumenta la interacción real de la audiencia.",
        "cta_line": "Comenta cuál de las dos opciones usarías tú.",
    },
    {
        "id": "tpl-paso-rapido",
        "title": "Fórmula rápida de 3 pasos accionables",
        "category": "Valor Práctico",
        "format_tag": "Guía Exprés",
        "hook_line": "Tres pasos claros para ordenar una idea y convertirla en contenido.",
        "body_script": "Paso 1: define un solo foco. Paso 2: arma un título concreto. Paso 3: deja un llamado a la acción simple sin distracciones.",
        "cta_line": "Aplica estos 3 pasos antes de publicar hoy.",
    },
    {
        "id": "tpl-prueba-real",
        "title": "Antes y después de ajustar el mensaje",
        "category": "Conversión",
        "format_tag": "Comparativa",
        "hook_line": "Mira la diferencia cuando cambias un texto vago por una promesa clara.",
        "body_script": "Compara una versión genérica con una versión directa y enfocada en el beneficio real para quien lee o mira.",
        "cta_line": "Envía esta plantilla a alguien que esté armando su marca.",
    },
    {
        "id": "tpl-debate-sano",
        "title": "Pregunta polarizante con dos posturas claras",
        "category": "Comunidad",
        "format_tag": "Interacción",
        "hook_line": "¿Prefieres constancia diaria con piezas rápidas o menos piezas pero más pulidas?",
        "body_script": "Explica brevemente el punto fuerte de cada postura sin descalificar ninguna y deja que la comunidad vote en comentarios.",
        "cta_line": "Escribe A o B en los comentarios y dinos por qué.",
    },
    {
        "id": "tpl-checklist-cierre",
        "title": "Revisión exprés antes de darle publicar",
        "category": "Calidad",
        "format_tag": "Checklist",
        "hook_line": "Revisa estos 3 puntos antes de subir tu próxima publicación.",
        "body_script": "1. ¿Se entiende la idea en 3 segundos? 2. ¿El texto tiene buen contraste? 3. ¿El cierre invita a una acción clara?",
        "cta_line": "Marca esta plantilla como favorita para consultarla rápido.",
    },
]

TEMPLATE_STYLES = """
<style>
  .templates-hero {
    background: linear-gradient(145deg, #090D16 0%, #111827 55%, #1E3A8A 100%);
    color: #FFFFFF;
    border-radius: 22px;
    padding: 18px;
    border: 1px solid rgba(255, 255, 255, 0.14);
    box-shadow: 0 16px 36px rgba(15, 23, 42, 0.24);
  }

  .templates-hero h1,
  .templates-hero h2 {
    color: #FFFFFF;
  }

  .templates-hero p {
    color: #CBD5E1;
  }

  .template-card {
    background: rgba(255, 255, 255, 0.97);
    border: 1px solid var(--border-soft);
    border-radius: 18px;
    padding: 15px;
    box-shadow: 0 8px 22px rgba(17, 24, 39, 0.06);
    animation: popIn 0.28s ease-out;
  }

  .template-hook-box {
    background: #F0F6FF;
    border-left: 4px solid var(--accent-blue);
    border-radius: 12px;
    padding: 10px 12px;
    margin-top: 8px;
    font-size: 0.88rem;
    font-weight: 800;
    color: var(--text-main);
  }

  .template-script-txt {
    margin-top: 8px;
    font-size: 0.84rem;
    color: var(--text-muted);
    line-height: 1.45;
  }

  .template-cta-line {
    margin-top: 8px;
    font-size: 0.8rem;
    font-weight: 700;
    color: var(--accent-red);
  }
</style>
"""

TEMPLATES_HUB_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>Plantillas y Ganchos | C-PRE Marketing</title>
  """ + BASE_STYLES + AUTH_STYLES + HOME_STYLES + NEWS_STYLES + CAMPAIGN_STYLES + TEMPLATE_STYLES + """
</head>
<body>
  <div class="spark yellow"></div>
  <div class="spark blue"></div>
  <div class="spark red"></div>

  <header class="top-header">
    <div class="brand-title">C-PRE <span>MARKETING</span></div>
    <form class="search-box" action="/search" method="get">
      <input type="search" name="q" placeholder="Buscar..." aria-label="Buscar">
    </form>
  </header>

  <main class="main-stage">
    <section class="templates-hero">
      <div class="badge-row">
        <span class="pill-blue">ETAPA 9 · PLANTILLAS</span>
        <span class="pill-red">GANCHOS Y GUIONES</span>
      </div>
      <h1>Plantillas y Ganchos</h1>
      <p>
        Usa estructuras probadas de apertura, desarrollo y cierre, o crea tus propias plantillas reutilizables.
      </p>
      <div class="profe-status-strip">
        <span>Base: <strong>{{ base_count }}</strong></span>
        <span>Personalizadas: <strong>{{ custom_count }}</strong></span>
        <span>Favoritas: <strong>{{ fav_count }}</strong></span>
      </div>
    </section>

    {% if flash_msg %}
      <div class="flash-banner {{ 'flash-err' if flash_error else 'flash-ok' }}">
        {{ flash_msg }}
      </div>
    {% endif %}

    <section class="floating-panel">
      <h2>Crear plantilla personalizada</h2>
      <form class="form-stack" action="/templates/create" method="post" style="margin-top:10px;">
        <input class="input-field" type="text" name="title" maxlength="95" placeholder="Nombre de la plantilla (ej. Gancho de Caso Real)" required>

        <select class="select-field" name="category">
          <option value="Retención">Categoría: Retención</option>
          <option value="Estrategia">Categoría: Estrategia</option>
          <option value="Valor Práctico">Categoría: Valor Práctico</option>
          <option value="Conversión">Categoría: Conversión</option>
          <option value="Comunidad">Categoría: Comunidad</option>
          <option value="Calidad">Categoría: Calidad</option>
        </select>

        <input class="input-field" type="text" name="format_tag" maxlength="40" value="Video Corto 9:16" placeholder="Formato (ej. Video Corto 9:16, Carrusel)" required>

        <input class="input-field" type="text" name="hook_line" maxlength="160" placeholder="Frase de apertura o gancho principal" required>

        <textarea class="textarea-field" name="body_script" maxlength="420" placeholder="Desarrollo del guion o estructura del mensaje..." required></textarea>

        <input class="input-field" type="text" name="cta_line" maxlength="120" placeholder="Cierre o llamado a la acción" required>

        <button type="submit" class="btn-primary" style="margin-top:4px;">Guardar plantilla</button>
      </form>
    </section>

    <div class="filter-chips">
      {% for cat in categories %}
        <a href="/templates?cat={{ cat }}" class="filter-chip {{ 'active' if active_cat == cat else '' }}">{{ cat }}</a>
      {% endfor %}
    </div>

    {% for tpl in templates %}
      <article class="template-card">
        <div class="campaign-card-top">
          <span class="campaign-title-txt">{{ tpl.title }}</span>
          <span class="pill-blue">{{ tpl.format_tag }}</span>
        </div>

        <div class="badge-row">
          <span class="pill-red">{{ tpl.category }}</span>
          <span class="pill-blue">{{ 'PERSONALIZADA' if tpl.is_custom else 'BASE C-PRE' }}</span>
        </div>

        <div class="template-hook-box">“{{ tpl.hook_line }}”</div>
        <div class="template-script-txt">{{ tpl.body_script }}</div>
        <div class="template-cta-line">CTA: {{ tpl.cta_line }}</div>

        <div class="news-actions">
          <form action="/templates/favorite/{{ tpl.id }}" method="post" style="margin:0;">
            <button type="submit" class="react-btn {{ 'saved' if tpl.is_favorite else '' }}">
              {{ '★ Favorita' if tpl.is_favorite else '☆ Marcar favorita' }}
            </button>
          </form>

          <form action="/templates/use/{{ tpl.id }}" method="post" style="margin:0;">
            <button type="submit" class="react-btn liked">Usar en Estudio</button>
          </form>

          {% if tpl.is_custom %}
            <form action="/templates/delete/{{ tpl.id }}" method="post" style="margin:0;">
              <button type="submit" class="react-btn">Eliminar</button>
            </form>
          {% endif %}
        </div>
      </article>
    {% else %}
      <section class="floating-panel">
        <h2>Sin plantillas en este filtro</h2>
        <p>Elige otra categoría o crea una plantilla personalizada arriba.</p>
      </section>
    {% endfor %}
  </main>

  <nav class="bottom-dock">
    <a href="/home" class="dock-btn"><span>Inicio</span></a>
    <a href="/news" class="dock-btn"><span>Noticias</span></a>
    <a href="/studio" class="dock-btn"><span>Estudio</span></a>
    <a href="/profe-web" class="dock-btn"><span>Profe Web</span></a>
    <a href="/profile" class="dock-btn active"><span>Perfil</span></a>
  </nav>
</body>
</html>
"""


def _get_all_templates_for_user(username: str) -> list:
    custom_map = APP_STATE.setdefault("custom_templates", {})
    user_custom = custom_map.setdefault(username, [])
    fav_set = APP_STATE.setdefault("favorite_templates", {}).setdefault(username, set())

    merged = []
    for item in user_custom:
        copy_item = dict(item)
        copy_item["is_custom"] = True
        copy_item["is_favorite"] = copy_item["id"] in fav_set
        merged.append(copy_item)

    for item in HOOK_TEMPLATES_LIBRARY:
        copy_item = dict(item)
        copy_item["is_custom"] = False
        copy_item["is_favorite"] = copy_item["id"] in fav_set
        merged.append(copy_item)

    return merged


@app.get("/templates")
def templates_hub():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub", msg="Inicia sesión para explorar las plantillas y ganchos."))

    username = user["username"]
    all_tpls = _get_all_templates_for_user(username)
    active_cat = (request.args.get("cat") or "Todas").strip()
    categories = [
        "Todas",
        "Favoritas",
        "Retención",
        "Estrategia",
        "Valor Práctico",
        "Conversión",
        "Comunidad",
        "Calidad",
    ]

    if active_cat == "Favoritas":
        filtered = [t for t in all_tpls if t["is_favorite"]]
    elif active_cat != "Todas":
        filtered = [t for t in all_tpls if t["category"].lower() == active_cat.lower()]
    else:
        filtered = all_tpls

    custom_count = sum(1 for t in all_tpls if t["is_custom"])
    fav_count = sum(1 for t in all_tpls if t["is_favorite"])

    return render_template_string(
        TEMPLATES_HUB_TEMPLATE,
        templates=filtered,
        categories=categories,
        active_cat=active_cat,
        base_count=len(HOOK_TEMPLATES_LIBRARY),
        custom_count=custom_count,
        fav_count=fav_count,
        flash_msg=request.args.get("msg", ""),
        flash_error=request.args.get("err", "0") == "1",
    )


@app.post("/templates/create")
def templates_create():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    title = (request.form.get("title") or "").strip()
    category = (request.form.get("category") or "Estrategia").strip()
    format_tag = (request.form.get("format_tag") or "Video Corto 9:16").strip()
    hook_line = (request.form.get("hook_line") or "").strip()
    body_script = (request.form.get("body_script") or "").strip()
    cta_line = (request.form.get("cta_line") or "").strip()

    if len(title) < 3 or len(hook_line) < 6 or len(body_script) < 10:
        return redirect(url_for("templates_hub", msg="Completa un título, gancho y desarrollo válido.", err=1))

    new_tpl = {
        "id": f"tpl-{int(datetime.now(timezone.utc).timestamp() * 1000)}",
        "title": title[:95],
        "category": category[:30],
        "format_tag": (format_tag or "Video Corto 9:16")[:40],
        "hook_line": hook_line[:160],
        "body_script": body_script[:420],
        "cta_line": (cta_line or "Comparte y guarda para luego")[:120],
    }
    user_custom = APP_STATE.setdefault("custom_templates", {}).setdefault(user["username"], [])
    user_custom.insert(0, new_tpl)
    APP_STATE["custom_templates"][user["username"]] = user_custom[:25]

    return redirect(url_for("templates_hub", msg="Plantilla guardada en tu biblioteca."))


@app.post("/templates/favorite/<tpl_id>")
def templates_toggle_favorite(tpl_id: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    fav_set = APP_STATE.setdefault("favorite_templates", {}).setdefault(user["username"], set())
    if tpl_id in fav_set:
        fav_set.remove(tpl_id)
        msg = "Plantilla quitada de favoritas."
    else:
        fav_set.add(tpl_id)
        msg = "Plantilla marcada como favorita."

    return redirect(url_for("templates_hub", msg=msg))


@app.post("/templates/use/<tpl_id>")
def templates_use_in_studio(tpl_id: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    all_tpls = _get_all_templates_for_user(user["username"])
    chosen = next((t for t in all_tpls if t["id"] == tpl_id), None)
    if not chosen:
        return redirect(url_for("templates_hub", msg="Plantilla no encontrada.", err=1))

    draft_item = {
        "id": f"draft-tpl-{int(datetime.now(timezone.utc).timestamp() * 1000)}",
        "scene_id": STUDIO_SCENES[0]["id"],
        "scene_name": STUDIO_SCENES[0]["name"],
        "format_label": "Vertical 9:16",
        "headline": chosen["hook_line"][:90],
        "subheadline": chosen["body_script"][:140],
        "cta": chosen["cta_line"][:45],
        "saved_at": datetime.now(timezone.utc).isoformat(),
    }
    user_drafts = APP_STATE.setdefault("studio_drafts", {}).setdefault(user["username"], [])
    user_drafts.insert(0, draft_item)
    APP_STATE["studio_drafts"][user["username"]] = user_drafts[:20]

    return redirect(url_for("studio_workspace", msg="Plantilla cargada como borrador en el Estudio Visual."))


@app.post("/templates/delete/<tpl_id>")
def templates_delete_custom(tpl_id: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    user_custom = APP_STATE.setdefault("custom_templates", {}).setdefault(user["username"], [])
    APP_STATE["custom_templates"][user["username"]] = [t for t in user_custom if t["id"] != tpl_id]
    fav_set = APP_STATE.setdefault("favorite_templates", {}).setdefault(user["username"], set())
    fav_set.discard(tpl_id)

    return redirect(url_for("templates_hub", msg="Plantilla personalizada eliminada."))
CALENDAR_DAYS = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]

CALENDAR_SLOTS = [
    "Mañana · 09:00",
    "Mediodía · 12:30",
    "Tarde · 16:00",
    "Pico Noche · 20:00",
]

CALENDAR_STYLES = """
<style>
  .calendar-hero {
    background: linear-gradient(145deg, #090D16 0%, #111827 56%, #0052CC 100%);
    color: #FFFFFF;
    border-radius: 22px;
    padding: 18px;
    border: 1px solid rgba(255, 255, 255, 0.14);
    box-shadow: 0 16px 36px rgba(0, 82, 204, 0.22);
  }

  .calendar-hero h1,
  .calendar-hero h2 {
    color: #FFFFFF;
  }

  .calendar-hero p {
    color: #E2E8F0;
  }

  .week-strip-grid {
    display: grid;
    grid-template-columns: repeat(7, minmax(0, 1fr));
    gap: 6px;
    margin-top: 10px;
  }

  .day-tab-link {
    text-decoration: none;
    text-align: center;
    padding: 9px 4px;
    border-radius: 12px;
    background: #F3F4F6;
    color: var(--text-main);
    font-size: 0.78rem;
    font-weight: 800;
    border: 1.5px solid transparent;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 3px;
  }

  .day-tab-link.active {
    background: rgba(0, 82, 204, 0.12);
    border-color: var(--accent-blue);
    color: var(--accent-blue);
  }

  .day-count-dot {
    font-size: 0.65rem;
    padding: 1px 6px;
    border-radius: 999px;
    background: #FFFFFF;
    color: var(--text-muted);
  }

  .day-tab-link.active .day-count-dot {
    background: var(--accent-blue);
    color: #FFFFFF;
  }

  .schedule-card {
    background: rgba(255, 255, 255, 0.97);
    border: 1px solid var(--border-soft);
    border-radius: 18px;
    padding: 15px;
    box-shadow: 0 8px 22px rgba(17, 24, 39, 0.06);
    animation: popIn 0.28s ease-out;
  }

  .schedule-card.done {
    border-left: 4px solid #10B981;
    opacity: 0.92;
  }

  .schedule-card.pending {
    border-left: 4px solid var(--accent-red);
  }

  .schedule-time-pill {
    font-size: 0.74rem;
    font-weight: 800;
    color: var(--accent-blue);
    background: rgba(0, 82, 204, 0.1);
    padding: 4px 10px;
    border-radius: 999px;
  }
</style>
"""

CALENDAR_HUB_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>Calendario Editorial | C-PRE Marketing</title>
  """ + BASE_STYLES + AUTH_STYLES + HOME_STYLES + NEWS_STYLES + CAMPAIGN_STYLES + CALENDAR_STYLES + """
</head>
<body>
  <div class="spark yellow"></div>
  <div class="spark blue"></div>
  <div class="spark red"></div>

  <header class="top-header">
    <div class="brand-title">C-PRE <span>MARKETING</span></div>
    <form class="search-box" action="/search" method="get">
      <input type="search" name="q" placeholder="Buscar..." aria-label="Buscar">
    </form>
  </header>

  <main class="main-stage">
    <section class="calendar-hero">
      <div class="badge-row">
        <span class="pill-blue">ETAPA 10 · CALENDARIO</span>
        <span class="pill-red">PLAN SEMANAL</span>
      </div>
      <h1>Calendario Editorial</h1>
      <p>
        Programa tus piezas por día, franja horaria y canal para mantener ritmo constante sin improvisar.
      </p>
      <div class="profe-status-strip">
        <span>Programadas: <strong>{{ total_scheduled }}</strong></span>
        <span>Publicadas: <strong>{{ done_count }}</strong></span>
        <span>Día: <strong>{{ selected_day }}</strong></span>
      </div>
    </section>

    {% if flash_msg %}
      <div class="flash-banner {{ 'flash-err' if flash_error else 'flash-ok' }}">
        {{ flash_msg }}
      </div>
    {% endif %}

    <section class="floating-panel">
      <h2>Programar publicación</h2>
      <form class="form-stack" action="/calendar/add" method="post" style="margin-top:10px;">
        <select class="select-field" name="day_name">
          {% for d in days %}
            <option value="{{ d }}" {{ 'selected' if d == selected_day else '' }}>Día: {{ d }}</option>
          {% endfor %}
        </select>

        <select class="select-field" name="time_slot">
          {% for sl in slots %}
            <option value="{{ sl }}">Franja: {{ sl }}</option>
          {% endfor %}
        </select>

        <select class="select-field" name="channel">
          {% for ch in channels %}
            <option value="{{ ch }}">Canal: {{ ch }}</option>
          {% endfor %}
        </select>

        <input class="input-field" type="text" name="piece_title" maxlength="95" placeholder="Título o tema de la pieza (ej. Gancho 3s sobre edición)" required>

        <textarea class="textarea-field" name="notes" maxlength="280" placeholder="Nota de apoyo: audio, encuadre, gancho o enlace..." required></textarea>

        <button type="submit" class="btn-primary" style="margin-top:4px;">Añadir al calendario</button>
      </form>
    </section>

    <section class="floating-panel" style="padding:14px;">
      <div class="campaign-card-top">
        <h2 style="margin:0;">Vista por día de la semana</h2>
        <a href="/calendar?day=Todos" style="font-size:0.78rem; font-weight:800; color:var(--accent-blue); text-decoration:none;">
          Ver semana completa
        </a>
      </div>

      <div class="week-strip-grid">
        {% for item in day_tabs %}
          <a href="/calendar?day={{ item.day }}"
             class="day-tab-link {{ 'active' if selected_day == item.day else '' }}">
            <span>{{ item.day }}</span>
            <span class="day-count-dot">{{ item.count }}</span>
          </a>
        {% endfor %}
      </div>
    </section>

    {% for entry in entries %}
      <article class="schedule-card {{ 'done' if entry.is_done else 'pending' }}">
        <div class="campaign-card-top">
          <span class="schedule-time-pill">{{ entry.day_name }} · {{ entry.time_slot }}</span>
          <span class="status-badge {{ 'status-completed' if entry.is_done else 'status-active' }}">
            {{ 'Publicada' if entry.is_done else 'Pendiente' }}
          </span>
        </div>

        <div class="badge-row">
          <span class="pill-blue">{{ entry.channel }}</span>
        </div>

        <h2 style="margin-top:4px;">{{ entry.piece_title }}</h2>
        <p style="font-size:0.84rem;">{{ entry.notes }}</p>

        <div class="news-actions">
          <form action="/calendar/toggle/{{ entry.id }}" method="post" style="margin:0;">
            <button type="submit" class="react-btn saved">
              {{ 'Marcar pendiente' if entry.is_done else '✓ Marcar publicada' }}
            </button>
          </form>
          <form action="/calendar/delete/{{ entry.id }}" method="post" style="margin:0;">
            <button type="submit" class="react-btn liked">Eliminar</button>
          </form>
        </div>
      </article>
    {% else %}
      <section class="floating-panel">
        <h2>Sin piezas programadas en "{{ selected_day }}"</h2>
        <p>Agrega una publicación arriba o cambia a otro día de la semana para revisar tu agenda.</p>
      </section>
    {% endfor %}
  </main>

  <nav class="bottom-dock">
    <a href="/home" class="dock-btn"><span>Inicio</span></a>
    <a href="/news" class="dock-btn"><span>Noticias</span></a>
    <a href="/studio" class="dock-btn"><span>Estudio</span></a>
    <a href="/profe-web" class="dock-btn"><span>Profe Web</span></a>
    <a href="/profile" class="dock-btn active"><span>Perfil</span></a>
  </nav>
</body>
</html>
"""


def _seed_user_calendar(username: str) -> list:
    store = APP_STATE.setdefault("editorial_calendar", {})
    if username not in store:
        now_iso = datetime.now(timezone.utc).isoformat()
        store[username] = [
            {
                "id": "cal-init-1",
                "day_name": "Lun",
                "time_slot": "Mañana · 09:00",
                "channel": "TikTok",
                "piece_title": "Gancho rápido de apertura en 2 segundos",
                "notes": "Mostrar corte visual directo y cerrar con pregunta corta.",
                "is_done": False,
                "created_at": now_iso,
            },
            {
                "id": "cal-init-2",
                "day_name": "Mié",
                "time_slot": "Tarde · 16:00",
                "channel": "Instagram",
                "piece_title": "Carrusel de errores comunes y cómo corregirlos",
                "notes": "Usar escena editorial clara y CTA enfocado en guardar.",
                "is_done": True,
                "created_at": now_iso,
            },
            {
                "id": "cal-init-3",
                "day_name": "Vie",
                "time_slot": "Pico Noche · 20:00",
                "channel": "YouTube",
                "piece_title": "Resumen semanal de estrategia y pruebas",
                "notes": "Destacar lo que mejor funcionó y qué ajustar la próxima semana.",
                "is_done": False,
                "created_at": now_iso,
            },
        ]
    return store[username]


@app.get("/calendar")
def calendar_hub():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub", msg="Inicia sesión para ver tu Calendario Editorial."))

    entries_all = _seed_user_calendar(user["username"])
    selected_day = (request.args.get("day") or "Todos").strip()
    valid_days_set = set(CALENDAR_DAYS) | {"Todos"}
    if selected_day not in valid_days_set:
        selected_day = "Todos"

    day_tabs = []
    for d in CALENDAR_DAYS:
        day_tabs.append(
            {
                "day": d,
                "count": sum(1 for item in entries_all if item["day_name"] == d),
            }
        )

    if selected_day == "Todos":
        filtered = entries_all
    else:
        filtered = [item for item in entries_all if item["day_name"] == selected_day]

    done_count = sum(1 for item in entries_all if item.get("is_done"))

    return render_template_string(
        CALENDAR_HUB_TEMPLATE,
        days=CALENDAR_DAYS,
        slots=CALENDAR_SLOTS,
        channels=CAMPAIGN_CHANNELS,
        day_tabs=day_tabs,
        selected_day=selected_day,
        entries=filtered,
        total_scheduled=len(entries_all),
        done_count=done_count,
        flash_msg=request.args.get("msg", ""),
        flash_error=request.args.get("err", "0") == "1",
    )


@app.post("/calendar/add")
def calendar_add_entry():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    day_name = (request.form.get("day_name") or "Lun").strip()
    if day_name not in CALENDAR_DAYS:
        day_name = "Lun"

    time_slot = (request.form.get("time_slot") or CALENDAR_SLOTS[0]).strip()
    if time_slot not in CALENDAR_SLOTS:
        time_slot = CALENDAR_SLOTS[0]

    channel = (request.form.get("channel") or "Multiplataforma").strip()
    if channel not in CAMPAIGN_CHANNELS:
        channel = "Multiplataforma"

    piece_title = (request.form.get("piece_title") or "").strip()
    notes = (request.form.get("notes") or "").strip()

    if len(piece_title) < 3 or len(notes) < 4:
        return redirect(
            url_for(
                "calendar_hub",
                day=day_name,
                msg="Escribe un título y una nota breve para programar la pieza.",
                err=1,
            )
        )

    entries_list = _seed_user_calendar(user["username"])
    new_entry = {
        "id": f"cal-{int(datetime.now(timezone.utc).timestamp() * 1000)}",
        "day_name": day_name,
        "time_slot": time_slot,
        "channel": channel,
        "piece_title": piece_title[:95],
        "notes": notes[:280],
        "is_done": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    entries_list.insert(0, new_entry)
    APP_STATE["editorial_calendar"][user["username"]] = entries_list[:50]

    return redirect(url_for("calendar_hub", day=day_name, msg="Publicación añadida al calendario."))


@app.post("/calendar/toggle/<entry_id>")
def calendar_toggle_entry(entry_id: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    entries_list = _seed_user_calendar(user["username"])
    for item in entries_list:
        if item["id"] == entry_id:
            item["is_done"] = not bool(item.get("is_done"))
            break

    return redirect(url_for("calendar_hub", msg="Estado de publicación actualizado."))


@app.post("/calendar/delete/<entry_id>")
def calendar_delete_entry(entry_id: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    entries_list = _seed_user_calendar(user["username"])
    APP_STATE["editorial_calendar"][user["username"]] = [
        item for item in entries_list if item["id"] != entry_id
    ]
    return redirect(url_for("calendar_hub", msg="Entrada eliminada del calendario."))
ANALYTICS_STYLES = """
<style>
  .analytics-hero {
    background: linear-gradient(145deg, #090D16 0%, #111827 55%, #1E293B 100%);
    color: #FFFFFF;
    border-radius: 22px;
    padding: 18px;
    border: 1px solid rgba(56, 189, 248, 0.22);
    box-shadow: 0 16px 36px rgba(15, 23, 42, 0.24);
  }

  .analytics-hero h1,
  .analytics-hero h2 {
    color: #FFFFFF;
  }

  .analytics-hero p {
    color: #CBD5E1;
  }

  .kpi-grid-2x2 {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
    margin-top: 12px;
  }

  .kpi-stat-card {
    background: rgba(255, 255, 255, 0.97);
    border: 1px solid var(--border-soft);
    border-radius: 16px;
    padding: 13px;
    box-shadow: 0 6px 18px rgba(17, 24, 39, 0.05);
  }

  .kpi-stat-label {
    font-size: 0.72rem;
    font-weight: 800;
    text-transform: uppercase;
    color: var(--text-muted);
    letter-spacing: 0.4px;
  }

  .kpi-stat-number {
    font-size: 1.35rem;
    font-weight: 900;
    color: var(--text-main);
    margin-top: 4px;
  }

  .kpi-stat-sub {
    font-size: 0.74rem;
    font-weight: 700;
    color: var(--accent-blue);
    margin-top: 3px;
  }

  .channel-bar-row {
    margin-top: 12px;
  }

  .channel-bar-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    font-size: 0.82rem;
    font-weight: 800;
    color: var(--text-main);
    margin-bottom: 5px;
  }

  .channel-track {
    width: 100%;
    height: 10px;
    border-radius: 999px;
    background: #E5E7EB;
    overflow: hidden;
  }

  .channel-fill-blue {
    height: 100%;
    border-radius: 999px;
    background: var(--accent-blue);
    transition: width 0.35s ease;
  }

  .channel-fill-red {
    height: 100%;
    border-radius: 999px;
    background: var(--accent-red);
    transition: width 0.35s ease;
  }

  .insight-item-box {
    background: #F8FAFC;
    border: 1px solid var(--border-soft);
    border-left: 4px solid var(--accent-blue);
    border-radius: 14px;
    padding: 12px;
    margin-top: 10px;
  }
</style>
"""

ANALYTICS_HUB_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>Analítica y Métricas | C-PRE Marketing</title>
  """ + BASE_STYLES + AUTH_STYLES + HOME_STYLES + NEWS_STYLES + CAMPAIGN_STYLES + ANALYTICS_STYLES + """
</head>
<body>
  <div class="spark yellow"></div>
  <div class="spark blue"></div>
  <div class="spark red"></div>

  <header class="top-header">
    <div class="brand-title">C-PRE <span>MARKETING</span></div>
    <form class="search-box" action="/search" method="get">
      <input type="search" name="q" placeholder="Buscar..." aria-label="Buscar">
    </form>
  </header>

  <main class="main-stage">
    <section class="analytics-hero">
      <div class="badge-row">
        <span class="pill-blue">ETAPA 11 · ANALÍTICA</span>
        <span class="pill-red">RENDIMIENTO REAL</span>
      </div>
      <h1>Analítica y Métricas</h1>
      <p>
        Resumen consolidado de tus campañas, piezas programadas, borradores del estudio y actividad creativa.
      </p>
      <div class="profe-status-strip">
        <span>Usuario: <strong>@{{ username }}</strong></span>
        <span>Score Creativo: <strong>{{ creative_score }} / 100</strong></span>
        <span>Ventana: <strong>{{ period_label }}</strong></span>
      </div>
    </section>

    {% if flash_msg %}
      <div class="flash-banner {{ 'flash-err' if flash_error else 'flash-ok' }}">
        {{ flash_msg }}
      </div>
    {% endif %}

    <div class="filter-chips">
      {% for p in periods %}
        <a href="/analytics?period={{ p }}" class="filter-chip {{ 'active' if period_label == p else '' }}">{{ p }}</a>
      {% endfor %}
    </div>

    <section class="kpi-grid-2x2">
      <div class="kpi-stat-card">
        <div class="kpi-stat-label">Avance en Campañas</div>
        <div class="kpi-stat-number">{{ total_campaign_progress }}</div>
        <div class="kpi-stat-sub">{{ active_campaigns }} activa(s) · {{ completed_campaigns }} meta(s)</div>
      </div>

      <div class="kpi-stat-card">
        <div class="kpi-stat-label">Agenda Editorial</div>
        <div class="kpi-stat-number">{{ published_calendar }}/{{ total_calendar }}</div>
        <div class="kpi-stat-sub">Piezas marcadas como publicadas</div>
      </div>

      <div class="kpi-stat-card">
        <div class="kpi-stat-label">Borradores Estudio</div>
        <div class="kpi-stat-number">{{ total_drafts }}</div>
        <div class="kpi-stat-sub">{{ total_templates }} plantilla(s) · {{ fav_templates }} fav</div>
      </div>

      <div class="kpi-stat-card">
        <div class="kpi-stat-label">Giros y Consultas</div>
        <div class="kpi-stat-number">{{ total_spins + total_ai_msgs }}</div>
        <div class="kpi-stat-sub">{{ total_spins }} giro(s) · {{ total_ai_msgs }} mensaje(s) IA</div>
      </div>
    </section>

    <section class="floating-panel">
      <h2>Distribución por canal de campaña</h2>
      <p>Comparativa de avance acumulado según el canal asignado en tus campañas.</p>

      {% for row in channel_breakdown %}
        <div class="channel-bar-row">
          <div class="channel-bar-head">
            <span>{{ row.channel }}</span>
            <span>{{ row.value }} ({{ row.share_pct }}%)</span>
          </div>
          <div class="channel-track">
            <div class="{{ 'channel-fill-blue' if loop.index0 % 2 == 0 else 'channel-fill-red' }}"
                 style="width: {{ row.share_pct }}%;"></div>
          </div>
        </div>
      {% else %}
        <p style="margin-top:8px;">Aún no hay datos de canales registrados.</p>
      {% endfor %}
    </section>

    <section class="floating-panel">
      <div class="badge-row">
        <span class="pill-blue">LECTURA RÁPIDA</span>
        <span class="pill-red">ACCIONES RECOMENDADAS</span>
      </div>
      <h2>Diagnóstico operativo de tu cuenta</h2>

      {% for tip in insights %}
        <div class="insight-item-box">
          <strong style="font-size:0.88rem; color:var(--text-main); display:block;">{{ tip.title }}</strong>
          <span style="font-size:0.82rem; color:var(--text-muted); display:block; margin-top:3px;">{{ tip.detail }}</span>
          <a href="{{ tip.url }}" style="display:inline-block; margin-top:6px; font-size:0.78rem; font-weight:800; color:var(--accent-blue); text-decoration:none;">
            {{ tip.cta }} →
          </a>
        </div>
      {% endfor %}

      <div class="welcome-cta-row">
        <a href="/campaigns" class="btn-chip-blue">Gestionar Campañas</a>
        <a href="/calendar" class="btn-chip-red">Abrir Calendario</a>
      </div>
    </section>
  </main>

  <nav class="bottom-dock">
    <a href="/home" class="dock-btn"><span>Inicio</span></a>
    <a href="/news" class="dock-btn"><span>Noticias</span></a>
    <a href="/studio" class="dock-btn"><span>Estudio</span></a>
    <a href="/profe-web" class="dock-btn"><span>Profe Web</span></a>
    <a href="/profile" class="dock-btn active"><span>Perfil</span></a>
  </nav>
</body>
</html>
"""


def _build_analytics_snapshot(username: str, period_label: str) -> dict:
    multiplier = 1.0
    if period_label == "30 Días":
        multiplier = 1.35
    elif period_label == "Todo":
        multiplier = 1.65

    raw_campaigns = _seed_user_campaigns(username) if "_seed_user_campaigns" in globals() else []
    raw_calendar = _seed_user_calendar(username) if "_seed_user_calendar" in globals() else []
    raw_drafts = APP_STATE.setdefault("studio_drafts", {}).setdefault(username, [])
    raw_spins = APP_STATE.setdefault("roulette_history", {}).setdefault(username, [])
    raw_chats = APP_STATE.setdefault("profe_web_chats", {}).setdefault(username, [])
    fav_set = APP_STATE.setdefault("favorite_templates", {}).setdefault(username, set())
    custom_tpls = APP_STATE.setdefault("custom_templates", {}).setdefault(username, [])

    base_progress = sum(int(c.get("current_value", 0)) for c in raw_campaigns)
    scaled_progress = int(round(base_progress * multiplier))
    active_c = sum(1 for c in raw_campaigns if c.get("status") == "active")
    completed_c = sum(1 for c in raw_campaigns if c.get("status") == "completed")

    done_cal = sum(1 for item in raw_calendar if item.get("is_done"))
    total_cal = len(raw_calendar)

    channel_totals = {}
    for c in raw_campaigns:
        ch = c.get("channel", "Multiplataforma")
        val = int(round(int(c.get("current_value", 0)) * multiplier))
        channel_totals[ch] = channel_totals.get(ch, 0) + max(val, 50)

    grand_total = sum(channel_totals.values()) or 1
    breakdown = []
    for ch, val in sorted(channel_totals.items(), key=lambda kv: kv[1], reverse=True):
        pct = min(100, int(round((val / grand_total) * 100)))
        breakdown.append({"channel": ch, "value": val, "share_pct": pct})

    score_raw = (
        25
        + min(25, len(raw_campaigns) * 8)
        + min(20, len(raw_drafts) * 5)
        + min(15, done_cal * 7)
        + min(15, (len(raw_spins) + len(raw_chats)) * 3)
    )
    creative_score = min(100, score_raw)

    insights = [
        {
            "title": "Ritmo de publicación en agenda",
            "detail": f"Tienes {done_cal} de {total_cal} piezas marcadas como publicadas en tu calendario semanal.",
            "url": "/calendar",
            "cta": "Revisar calendario",
        },
        {
            "title": "Pipeline creativo en Estudio y Plantillas",
            "detail": f"Acumulas {len(raw_drafts)} borrador(es) en estudio y {len(fav_set)} plantilla(s) favorita(s).",
            "url": "/studio",
            "cta": "Ir al Estudio Visual",
        },
        {
            "title": "Experimentación con Ruleta y Profe Web",
            "detail": f"Has registrado {len(raw_spins)} giro(s) en la ruleta y {len(raw_chats)} mensaje(s) de estrategia.",
            "url": "/profe-web",
            "cta": "Consultar Profe Web",
        },
    ]

    return {
        "total_campaign_progress": scaled_progress,
        "active_campaigns": active_c,
        "completed_campaigns": completed_c,
        "published_calendar": done_cal,
        "total_calendar": total_cal,
        "total_drafts": len(raw_drafts),
        "total_templates": len(HOOK_TEMPLATES_LIBRARY) + len(custom_tpls) if "HOOK_TEMPLATES_LIBRARY" in globals() else len(custom_tpls),
        "fav_templates": len(fav_set),
        "total_spins": len(raw_spins),
        "total_ai_msgs": len(raw_chats),
        "channel_breakdown": breakdown,
        "creative_score": creative_score,
        "insights": insights,
    }


@app.get("/analytics")
def analytics_hub():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub", msg="Inicia sesión para consultar tu Analítica."))

    periods = ["7 Días", "30 Días", "Todo"]
    period_label = (request.args.get("period") or "7 Días").strip()
    if period_label not in periods:
        period_label = "7 Días"

    snap = _build_analytics_snapshot(user["username"], period_label)

    return render_template_string(
        ANALYTICS_HUB_TEMPLATE,
        username=user["username"],
        periods=periods,
        period_label=period_label,
        flash_msg=request.args.get("msg", ""),
        flash_error=request.args.get("err", "0") == "1",
        **snap,
    )
PROFILE_STYLES = """
<style>
  .profile-hero {
    background: linear-gradient(150deg, #090D16 0%, #111827 55%, #1E293B 100%);
    color: #FFFFFF;
    border-radius: 22px;
    padding: 18px;
    border: 1px solid rgba(255, 255, 255, 0.14);
    box-shadow: 0 16px 36px rgba(15, 23, 42, 0.24);
  }

  .profile-hero h1,
  .profile-hero h2 {
    color: #FFFFFF;
  }

  .profile-hero p {
    color: #CBD5E1;
  }

  .profile-identity-row {
    display: flex;
    align-items: center;
    gap: 14px;
    margin-top: 8px;
  }

  .profile-avatar-badge {
    width: 60px;
    height: 60px;
    border-radius: 18px;
    background: linear-gradient(135deg, var(--accent-blue) 0%, var(--accent-red) 100%);
    color: #FFFFFF;
    font-size: 1.35rem;
    font-weight: 900;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    box-shadow: 0 8px 20px rgba(0, 0, 0, 0.35);
    border: 2px solid rgba(255, 255, 255, 0.28);
  }

  .profile-handle-txt {
    font-size: 1.2rem;
    font-weight: 900;
    color: #FFFFFF;
    line-height: 1.15;
  }

  .profile-role-txt {
    font-size: 0.84rem;
    color: #93C5FD;
    font-weight: 700;
    margin-top: 3px;
  }

  .profile-bio-box {
    margin-top: 12px;
    padding: 11px 13px;
    border-radius: 14px;
    background: rgba(255, 255, 255, 0.07);
    border: 1px solid rgba(255, 255, 255, 0.12);
    font-size: 0.85rem;
    color: #E2E8F0;
    line-height: 1.42;
  }

  .module-nav-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
    margin-top: 10px;
  }

  .module-jump-btn {
    text-decoration: none;
    background: #F8FAFC;
    border: 1px solid var(--border-soft);
    border-radius: 14px;
    padding: 12px;
    display: flex;
    flex-direction: column;
    gap: 3px;
    color: var(--text-main);
  }

  .module-jump-title {
    font-size: 0.88rem;
    font-weight: 800;
    color: var(--text-main);
  }

  .module-jump-meta {
    font-size: 0.74rem;
    font-weight: 600;
    color: var(--text-muted);
  }

  .portfolio-card {
    background: #F9FAFB;
    border: 1px solid var(--border-soft);
    border-left: 4px solid var(--accent-blue);
    border-radius: 14px;
    padding: 12px;
    margin-top: 10px;
  }
</style>
"""

PROFILE_HUB_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>Perfil y Portafolio | C-PRE Marketing</title>
  """ + BASE_STYLES + AUTH_STYLES + HOME_STYLES + NEWS_STYLES + CAMPAIGN_STYLES + PROFILE_STYLES + """
</head>
<body>
  <div class="spark yellow"></div>
  <div class="spark blue"></div>
  <div class="spark red"></div>

  <header class="top-header">
    <div class="brand-title">C-PRE <span>MARKETING</span></div>
    <form class="search-box" action="/search" method="get">
      <input type="search" name="q" placeholder="Buscar..." aria-label="Buscar">
    </form>
  </header>

  <main class="main-stage">
    <section class="profile-hero">
      <div class="badge-row">
        <span class="pill-blue">ETAPA 12 · PERFIL</span>
        <span class="pill-red">{{ profile.provider }}</span>
      </div>

      <div class="profile-identity-row">
        <div class="profile-avatar-badge">{{ profile.initials }}</div>
        <div>
          <div class="profile-handle-txt">@{{ profile.username }}</div>
          <div class="profile-role-txt">{{ profile.brand_role }} · {{ profile.niche }}</div>
        </div>
      </div>

      <div class="profile-bio-box">{{ profile.bio }}</div>

      <div class="profe-status-strip">
        <span>Campañas: <strong>{{ counts.campaigns }}</strong></span>
        <span>Borradores: <strong>{{ counts.drafts }}</strong></span>
        <span>Agenda: <strong>{{ counts.calendar }}</strong></span>
      </div>
    </section>

    {% if flash_msg %}
      <div class="flash-banner {{ 'flash-err' if flash_error else 'flash-ok' }}">
        {{ flash_msg }}
      </div>
    {% endif %}

    <section class="floating-panel">
      <h2>Módulos de trabajo</h2>
      <div class="module-nav-grid">
        <a href="/campaigns" class="module-jump-btn">
          <span class="module-jump-title">Campañas</span>
          <span class="module-jump-meta">{{ counts.campaigns }} registrada(s)</span>
        </a>
        <a href="/templates" class="module-jump-btn">
          <span class="module-jump-title">Plantillas</span>
          <span class="module-jump-meta">{{ counts.templates }} disponible(s)</span>
        </a>
        <a href="/calendar" class="module-jump-btn">
          <span class="module-jump-title">Calendario</span>
          <span class="module-jump-meta">{{ counts.calendar }} pieza(s)</span>
        </a>
        <a href="/analytics" class="module-jump-btn">
          <span class="module-jump-title">Analítica</span>
          <span class="module-jump-meta">Score {{ counts.score }}/100</span>
        </a>
      </div>
    </section>

    <section class="floating-panel">
      <h2>Editar perfil de creador</h2>
      <form class="form-stack" action="/profile/update" method="post" style="margin-top:10px;">
        <input class="input-field" type="text" name="brand_role" maxlength="60" value="{{ profile.brand_role }}" placeholder="Rol o título (ej. Creador Digital / Estratega)" required>
        <input class="input-field" type="text" name="niche" maxlength="60" value="{{ profile.niche }}" placeholder="Enfoque o nicho (ej. Contenido y Crecimiento)" required>
        <textarea class="textarea-field" name="bio" maxlength="260" placeholder="Descripción breve de tu proyecto o enfoque..." required>{{ profile.bio }}</textarea>
        <button type="submit" class="btn-primary" style="margin-top:4px;">Guardar cambios del perfil</button>
      </form>
    </section>

    <section class="floating-panel">
      <div class="badge-row">
        <span class="pill-blue">PORTAFOLIO RÁPIDO</span>
        <span class="pill-red">{{ portfolio_items|length }} PIEZA(S)</span>
      </div>
      <h2>Destacados guardados</h2>

      <form class="form-stack" action="/profile/portfolio/add" method="post" style="margin-top:10px;">
        <input class="input-field" type="text" name="item_title" maxlength="85" placeholder="Título del proyecto o pieza destacada" required>
        <input class="input-field" type="text" name="item_summary" maxlength="180" placeholder="Resultado, formato o nota breve del proyecto" required>
        <button type="submit" class="btn-secondary-blue">Añadir al portafolio</button>
      </form>

      {% for item in portfolio_items %}
        <article class="portfolio-card">
          <div class="draft-item-head">
            <span class="draft-item-title">{{ item.title }}</span>
            <form action="/profile/portfolio/delete/{{ item.id }}" method="post" style="margin:0;">
              <button type="submit" class="react-btn liked" style="padding:4px 9px; font-size:0.72rem;">Quitar</button>
            </form>
          </div>
          <p style="font-size:0.83rem;">{{ item.summary }}</p>
        </article>
      {% else %}
        <p style="margin-top:10px;">Agrega aquí tus piezas o campañas destacadas para tenerlas a mano.</p>
      {% endfor %}

      <div class="welcome-cta-row">
        <a href="/auth" class="btn-chip-blue">Cambiar / Conectar Cuenta</a>
      </div>
    </section>
  </main>

  <nav class="bottom-dock">
    <a href="/home" class="dock-btn"><span>Inicio</span></a>
    <a href="/news" class="dock-btn"><span>Noticias</span></a>
    <a href="/studio" class="dock-btn"><span>Estudio</span></a>
    <a href="/profe-web" class="dock-btn"><span>Profe Web</span></a>
    <a href="/profile" class="dock-btn active"><span>Perfil</span></a>
  </nav>
</body>
</html>
"""


def _get_or_init_profile(user_obj: dict) -> dict:
    username = user_obj["username"]
    store = APP_STATE.setdefault("creator_profiles", {})
    if username not in store:
        clean_init = (username[:2] or "CP").upper()
        store[username] = {
            "username": username,
            "provider": user_obj.get("provider", "C-PRE"),
            "initials": clean_init,
            "brand_role": "Creador & Estratega",
            "niche": "Marketing & Contenido",
            "bio": "Construyendo piezas visuales, ganchos directos y campañas consistentes en C-PRE Marketing.",
            "portfolio": [
                {
                    "id": "port-init-1",
                    "title": "Serie de Ganchos Cortos",
                    "summary": "Secuencia de aperturas rápidas enfocada en retención inicial.",
                }
            ],
        }
    else:
        store[username]["provider"] = user_obj.get("provider", store[username].get("provider", "C-PRE"))
    return store[username]


@app.get("/profile")
def profile_hub():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub", msg="Inicia sesión para ver tu perfil."))

    username = user["username"]
    prof = _get_or_init_profile(user)
    snap = _build_analytics_snapshot(username, "7 Días") if "_build_analytics_snapshot" in globals() else {}

    counts = {
        "campaigns": len(APP_STATE.get("user_campaigns", {}).get(username, [])),
        "drafts": len(APP_STATE.get("studio_drafts", {}).get(username, [])),
        "calendar": len(APP_STATE.get("editorial_calendar", {}).get(username, [])),
        "templates": snap.get("total_templates", len(HOOK_TEMPLATES_LIBRARY) if "HOOK_TEMPLATES_LIBRARY" in globals() else 0),
        "score": snap.get("creative_score", 25),
    }

    return render_template_string(
        PROFILE_HUB_TEMPLATE,
        profile=prof,
        counts=counts,
        portfolio_items=prof.get("portfolio", []),
        flash_msg=request.args.get("msg", ""),
        flash_error=request.args.get("err", "0") == "1",
    )


@app.post("/profile/update")
def profile_update():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    brand_role = (request.form.get("brand_role") or "").strip()
    niche = (request.form.get("niche") or "").strip()
    bio = (request.form.get("bio") or "").strip()

    if len(brand_role) < 2 or len(niche) < 2 or len(bio) < 8:
        return redirect(url_for("profile_hub", msg="Completa tu rol, nicho y biografía con suficiente detalle.", err=1))

    prof = _get_or_init_profile(user)
    prof["brand_role"] = brand_role[:60]
    prof["niche"] = niche[:60]
    prof["bio"] = bio[:260]

    return redirect(url_for("profile_hub", msg="Perfil actualizado correctamente."))


@app.post("/profile/portfolio/add")
def profile_portfolio_add():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    title = (request.form.get("item_title") or "").strip()
    summary = (request.form.get("item_summary") or "").strip()
    if len(title) < 3 or len(summary) < 5:
        return redirect(url_for("profile_hub", msg="Escribe un título y resumen breve para el portafolio.", err=1))

    prof = _get_or_init_profile(user)
    items = prof.setdefault("portfolio", [])
    items.insert(
        0,
        {
            "id": f"port-{int(datetime.now(timezone.utc).timestamp() * 1000)}",
            "title": title[:85],
            "summary": summary[:180],
        },
    )
    prof["portfolio"] = items[:20]

    return redirect(url_for("profile_hub", msg="Elemento añadido a tu portafolio."))


@app.post("/profile/portfolio/delete/<item_id>")
def profile_portfolio_delete(item_id: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    prof = _get_or_init_profile(user)
    prof["portfolio"] = [x for x in prof.get("portfolio", []) if x["id"] != item_id]
    return redirect(url_for("profile_hub", msg="Elemento quitado del portafolio."))
import io
from flask import Response

EXPORT_STYLES = """
<style>
  .export-hero {
    background: linear-gradient(150deg, #090D16 0%, #111827 56%, #0052CC 100%);
    color: #FFFFFF;
    border-radius: 22px;
    padding: 18px;
    border: 1px solid rgba(255, 255, 255, 0.14);
    box-shadow: 0 16px 36px rgba(0, 82, 204, 0.24);
  }

  .export-hero h1,
  .export-hero h2 {
    color: #FFFFFF;
  }

  .export-hero p {
    color: #E2E8F0;
  }

  .backup-grid-2 {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
    margin-top: 12px;
  }

  .backup-stat-tile {
    background: #F8FAFC;
    border: 1px solid var(--border-soft);
    border-radius: 15px;
    padding: 12px;
  }

  .backup-stat-k {
    font-size: 0.72rem;
    font-weight: 800;
    text-transform: uppercase;
    color: var(--text-muted);
  }

  .backup-stat-v {
    font-size: 1.25rem;
    font-weight: 900;
    color: var(--text-main);
    margin-top: 3px;
  }

  .backup-stat-s {
    font-size: 0.74rem;
    color: var(--accent-blue);
    font-weight: 700;
    margin-top: 2px;
  }

  .json-preview-box {
    background: #0B1120;
    color: #E2E8F0;
    border-radius: 15px;
    padding: 13px;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 0.76rem;
    line-height: 1.48;
    max-height: 230px;
    overflow: auto;
    white-space: pre-wrap;
    word-break: break-word;
    border: 1px solid rgba(56, 189, 248, 0.24);
    margin-top: 10px;
  }

  .snapshot-card {
    background: #F9FAFB;
    border: 1px solid var(--border-soft);
    border-left: 4px solid var(--accent-blue);
    border-radius: 15px;
    padding: 13px;
    margin-top: 10px;
  }

  .snapshot-card-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    flex-wrap: wrap;
    margin-bottom: 5px;
  }

  .snapshot-title {
    font-size: 0.92rem;
    font-weight: 800;
    color: var(--text-main);
  }

  .download-bar-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
    margin-top: 12px;
  }

  .download-action-link {
    text-decoration: none;
    text-align: center;
    padding: 11px 12px;
    border-radius: 13px;
    font-size: 0.82rem;
    font-weight: 800;
    display: block;
  }

  .dl-blue {
    background: var(--accent-blue);
    color: #FFFFFF;
    box-shadow: 0 6px 16px rgba(0, 82, 204, 0.22);
  }

  .dl-red {
    background: rgba(217, 45, 32, 0.1);
    color: var(--accent-red);
    border: 1px solid rgba(217, 45, 32, 0.25);
  }
</style>
"""

EXPORT_HUB_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>Exportación y Respaldo | C-PRE Marketing</title>
  """ + BASE_STYLES + AUTH_STYLES + HOME_STYLES + NEWS_STYLES + CAMPAIGN_STYLES + EXPORT_STYLES + """
</head>
<body>
  <div class="spark yellow"></div>
  <div class="spark blue"></div>
  <div class="spark red"></div>

  <header class="top-header">
    <div class="brand-title">C-PRE <span>MARKETING</span></div>
    <form class="search-box" action="/search" method="get">
      <input type="search" name="q" placeholder="Buscar..." aria-label="Buscar">
    </form>
  </header>

  <main class="main-stage">
    <section class="export-hero">
      <div class="badge-row">
        <span class="pill-blue">ETAPA 14 · RESPALDO</span>
        <span class="pill-red">PORTABILIDAD TOTAL</span>
      </div>
      <h1>Exportación y Respaldo</h1>
      <p>
        Descarga tus campañas, borradores, calendario, plantillas y preferencias en JSON o reporte TXT, o crea puntos de restauración internos.
      </p>
      <div class="profe-status-strip">
        <span>Cuenta: <strong>@{{ username }}</strong></span>
        <span>Snapshots: <strong>{{ snapshots|length }}</strong></span>
        <span>Peso JSON: <strong>{{ payload_kb }} KB</strong></span>
      </div>
    </section>

    {% if flash_msg %}
      <div class="flash-banner {{ 'flash-err' if flash_error else 'flash-ok' }}">
        {{ flash_msg }}
      </div>
    {% endif %}

    <section class="floating-panel">
      <h2>Inventario listo para exportar</h2>
      <div class="backup-grid-2">
        <div class="backup-stat-tile">
          <div class="backup-stat-k">Campañas</div>
          <div class="backup-stat-v">{{ summary.campaigns }}</div>
          <div class="backup-stat-s">Metas y progreso</div>
        </div>
        <div class="backup-stat-tile">
          <div class="backup-stat-k">Estudio Visual</div>
          <div class="backup-stat-v">{{ summary.drafts }}</div>
          <div class="backup-stat-s">Piezas guardadas</div>
        </div>
        <div class="backup-stat-tile">
          <div class="backup-stat-k">Agenda Editorial</div>
          <div class="backup-stat-v">{{ summary.calendar }}</div>
          <div class="backup-stat-s">Bloques semanales</div>
        </div>
        <div class="backup-stat-tile">
          <div class="backup-stat-k">Plantillas & Chat</div>
          <div class="backup-stat-v">{{ summary.custom_templates + summary.ai_messages }}</div>
          <div class="backup-stat-s">Guiones e historial</div>
        </div>
      </div>

      <div class="download-bar-grid">
        <a href="/export/download/json" class="download-action-link dl-blue">Descargar JSON Completo</a>
        <a href="/export/download/txt" class="download-action-link dl-red">Descargar Resumen TXT</a>
      </div>
    </section>

    <section class="floating-panel">
      <div class="badge-row">
        <span class="pill-blue">PUNTOS DE RESTAURACIÓN</span>
        <span class="pill-red">SNAPSHOTS INTERNOS</span>
      </div>
      <h2>Guardar copia de seguridad rápida</h2>
      <form class="form-stack" action="/export/snapshot/create" method="post" style="margin-top:10px;">
        <input class="input-field" type="text" name="snapshot_label" maxlength="80" placeholder="Etiqueta del respaldo (ej. Antes de campaña semanal)" required>
        <button type="submit" class="btn-primary">Crear punto de restauración</button>
      </form>

      {% for snap in snapshots %}
        <article class="snapshot-card">
          <div class="snapshot-card-head">
            <span class="snapshot-title">{{ snap.label }}</span>
            <span class="pill-blue">{{ snap.created_short }}</span>
          </div>
          <p style="font-size:0.8rem;">
            Incluye {{ snap.counts_line }}
          </p>
          <div class="news-actions">
            <form action="/export/snapshot/restore/{{ snap.id }}" method="post" style="margin:0;">
              <button type="submit" class="react-btn saved">Restaurar este estado</button>
            </form>
            <form action="/export/snapshot/delete/{{ snap.id }}" method="post" style="margin:0;">
              <button type="submit" class="react-btn liked">Eliminar</button>
            </form>
          </div>
        </article>
      {% else %}
        <p style="margin-top:10px;">Aún no has creado puntos de restauración manuales en esta sesión.</p>
      {% endfor %}
    </section>

    <section class="floating-panel">
      <div class="badge-row">
        <span class="pill-blue">IMPORTAR RESPALDO</span>
        <span class="pill-red">JSON VALIDADO</span>
      </div>
      <h2>Restaurar desde código JSON</h2>
      <p>Pega aquí el contenido de un archivo JSON exportado previamente desde C-PRE Marketing para recuperar tus datos.</p>
      <form class="form-stack" action="/export/import" method="post" style="margin-top:10px;">
        <textarea class="textarea-field" name="raw_json" placeholder='{"app": "C-PRE Marketing", "data": ...}' required></textarea>
        <button type="submit" class="btn-secondary-blue">Importar y fusionar respaldo</button>
      </form>
    </section>

    <section class="floating-panel">
      <div class="campaign-card-top">
        <h2 style="margin:0;">Vista previa del paquete JSON</h2>
        <button type="button" class="react-btn saved" onclick="copyBackupJson()">Copiar JSON</button>
      </div>
      <pre id="backupJsonPreview" class="json-preview-box">{{ preview_json }}</pre>
    </section>
  </main>

  <nav class="bottom-dock">
    <a href="/home" class="dock-btn"><span>Inicio</span></a>
    <a href="/news" class="dock-btn"><span>Noticias</span></a>
    <a href="/studio" class="dock-btn"><span>Estudio</span></a>
    <a href="/profe-web" class="dock-btn"><span>Profe Web</span></a>
    <a href="/profile" class="dock-btn active"><span>Perfil</span></a>
  </nav>

  <script>
    (function() {
      window.copyBackupJson = function() {
        const box = document.getElementById("backupJsonPreview");
        if (!box) return;
        const txt = box.textContent || "";
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(txt).catch(function() {});
        }
      };
    })();
  </script>
</body>
</html>
"""


def _collect_user_workspace_bundle(user_obj: dict) -> dict:
    username = user_obj["username"]
    campaigns = list(APP_STATE.get("user_campaigns", {}).get(username, []))
    drafts = list(APP_STATE.get("studio_drafts", {}).get(username, []))
    calendar_items = list(APP_STATE.get("editorial_calendar", {}).get(username, []))
    custom_templates = list(APP_STATE.get("custom_templates", {}).get(username, []))
    favorite_templates = sorted(list(APP_STATE.get("favorite_templates", {}).get(username, set())))
    roulette_history = list(APP_STATE.get("roulette_history", {}).get(username, []))
    profe_chats = list(APP_STATE.get("profe_web_chats", {}).get(username, []))
    profile_data = dict(APP_STATE.get("creator_profiles", {}).get(username, {}))
    settings_data = dict(APP_STATE.get("user_settings", {}).get(username, {}))

    return {
        "app": "C-PRE Marketing",
        "schema_version": "1.0",
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "account": {
            "username": username,
            "provider": user_obj.get("provider", "C-PRE"),
        },
        "data": {
            "profile": profile_data,
            "settings": settings_data,
            "campaigns": campaigns,
            "studio_drafts": drafts,
            "editorial_calendar": calendar_items,
            "custom_templates": custom_templates,
            "favorite_templates": favorite_templates,
            "roulette_history": roulette_history,
            "profe_web_chats": profe_chats,
        },
    }


def _apply_workspace_bundle(user_obj: dict, bundle: dict) -> None:
    username = user_obj["username"]
    data = bundle.get("data") if isinstance(bundle.get("data"), dict) else {}

    if isinstance(data.get("campaigns"), list):
        APP_STATE.setdefault("user_campaigns", {})[username] = data["campaigns"][:30]
    if isinstance(data.get("studio_drafts"), list):
        APP_STATE.setdefault("studio_drafts", {})[username] = data["studio_drafts"][:25]
    if isinstance(data.get("editorial_calendar"), list):
        APP_STATE.setdefault("editorial_calendar", {})[username] = data["editorial_calendar"][:50]
    if isinstance(data.get("custom_templates"), list):
        APP_STATE.setdefault("custom_templates", {})[username] = data["custom_templates"][:25]
    if isinstance(data.get("favorite_templates"), list):
        APP_STATE.setdefault("favorite_templates", {})[username] = set(str(x) for x in data["favorite_templates"])
    if isinstance(data.get("roulette_history"), list):
        APP_STATE.setdefault("roulette_history", {})[username] = data["roulette_history"][:25]
    if isinstance(data.get("profe_web_chats"), list):
        APP_STATE.setdefault("profe_web_chats", {})[username] = data["profe_web_chats"][:40]
    if isinstance(data.get("profile"), dict) and data["profile"]:
        prof_copy = dict(data["profile"])
        prof_copy["username"] = username
        APP_STATE.setdefault("creator_profiles", {})[username] = prof_copy
    if isinstance(data.get("settings"), dict) and data["settings"]:
        APP_STATE.setdefault("user_settings", {})[username] = dict(data["settings"])


def _build_plain_text_report(bundle: dict) -> str:
    acc = bundle.get("account", {})
    data = bundle.get("data", {})
    lines = [
        "====================================================",
        "REPORTE DE RESPALDO - C-PRE MARKETING",
        "====================================================",
        f"Usuario: @{acc.get('username', 'creador')}",
        f"Proveedor: {acc.get('provider', 'C-PRE')}",
        f"Fecha UTC: {bundle.get('exported_at', '')}",
        "",
        "--- RESUMEN GENERAL ---",
        f"* Campañas registradas: {len(data.get('campaigns', []))}",
        f"* Borradores en Estudio: {len(data.get('studio_drafts', []))}",
        f"* Piezas en Calendario: {len(data.get('editorial_calendar', []))}",
        f"* Plantillas personalizadas: {len(data.get('custom_templates', []))}",
        f"* Giros de Ruleta: {len(data.get('roulette_history', []))}",
        f"* Mensajes Profe Web: {len(data.get('profe_web_chats', []))}",
        "",
        "--- CAMPAÑAS ---",
    ]
    for c in data.get("campaigns", []):
        lines.append(
            f"- [{c.get('status', 'active').upper()}] {c.get('name', '')} "
            f"({c.get('channel', '')}): {c.get('current_value', 0)}/{c.get('goal_value', 0)}"
        )

    lines.append("")
    lines.append("--- BORRADORES DE ESTUDIO ---")
    for d in data.get("studio_drafts", []):
        lines.append(
            f"- {d.get('headline', '')} | {d.get('format_label', '')} | Escena: {d.get('scene_name', '')}"
        )

    lines.append("")
    lines.append("--- CALENDARIO EDITORIAL ---")
    for e in data.get("editorial_calendar", []):
        state_txt = "PUBLICADA" if e.get("is_done") else "PENDIENTE"
        lines.append(
            f"- [{state_txt}] {e.get('day_name', '')} {e.get('time_slot', '')} "
            f"({e.get('channel', '')}): {e.get('piece_title', '')}"
        )

    return "\n".join(lines)


@app.get("/export")
def export_hub():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub", msg="Inicia sesión para exportar o respaldar tus datos."))

    username = user["username"]
    bundle = _collect_user_workspace_bundle(user)
    json_str = json.dumps(bundle, ensure_ascii=False, indent=2)
    payload_kb = round(max(0.2, len(json_str.encode("utf-8")) / 1024.0), 1)
    data = bundle["data"]

    summary = {
        "campaigns": len(data["campaigns"]),
        "drafts": len(data["studio_drafts"]),
        "calendar": len(data["editorial_calendar"]),
        "custom_templates": len(data["custom_templates"]),
        "ai_messages": len(data["profe_web_chats"]),
    }

    snapshots = APP_STATE.setdefault("workspace_snapshots", {}).setdefault(username, [])

    return render_template_string(
        EXPORT_HUB_TEMPLATE,
        username=username,
        summary=summary,
        snapshots=snapshots,
        payload_kb=payload_kb,
        preview_json=json_str[:4500],
        flash_msg=request.args.get("msg", ""),
        flash_error=request.args.get("err", "0") == "1",
    )



EXPORT_FAQ_ITEMS = [
    {
        "code": "PKG-01",
        "title": "Paquete JSON vs. Reporte TXT",
        "detail": "El archivo JSON conserva toda la estructura de campañas, borradores, agenda, plantillas y ajustes para reimportar; el TXT es un resumen legible para lectura o revisión rápida.",
    },
    {
        "code": "PKG-02",
        "title": "Puntos de restauración internos",
        "detail": "Los snapshots guardan el estado exacto de tu espacio de trabajo en memoria durante la sesión para volver atrás si haces cambios o pruebas.",
    },
    {
        "code": "PKG-03",
        "title": "Importación segura de respaldos",
        "detail": "Al pegar un JSON, se valida que tenga el esquema de C-PRE Marketing y los tipos correctos antes de aplicar los datos a tu cuenta activa.",
    },
]

EXPORT_STYLES = """
<style>
  .export-hero {
    background: linear-gradient(150deg, #090D16 0%, #111827 56%, #0052CC 100%);
    color: #FFFFFF;
    border-radius: 22px;
    padding: 18px;
    border: 1px solid rgba(255, 255, 255, 0.14);
    box-shadow: 0 16px 36px rgba(0, 82, 204, 0.24);
  }

  .export-hero h1,
  .export-hero h2 {
    color: #FFFFFF;
  }

  .export-hero p {
    color: #E2E8F0;
  }

  .backup-grid-2 {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
    margin-top: 12px;
  }

  .backup-stat-tile {
    background: #F8FAFC;
    border: 1px solid var(--border-soft);
    border-radius: 15px;
    padding: 12px;
  }

  .backup-stat-k {
    font-size: 0.72rem;
    font-weight: 800;
    text-transform: uppercase;
    color: var(--text-muted);
  }

  .backup-stat-v {
    font-size: 1.25rem;
    font-weight: 900;
    color: var(--text-main);
    margin-top: 3px;
  }

  .backup-stat-s {
    font-size: 0.74rem;
    color: var(--accent-blue);
    font-weight: 700;
    margin-top: 2px;
  }

  .module-check-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin-top: 10px;
  }

  .module-check-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 10px 12px;
    border-radius: 13px;
    background: #F8FAFC;
    border: 1px solid var(--border-soft);
    font-size: 0.84rem;
  }

  .module-check-name {
    font-weight: 800;
    color: var(--text-main);
  }

  .module-check-meta {
    font-size: 0.76rem;
    font-weight: 700;
    color: var(--text-muted);
  }

  .json-preview-box {
    background: #0B1120;
    color: #E2E8F0;
    border-radius: 15px;
    padding: 13px;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 0.76rem;
    line-height: 1.48;
    max-height: 245px;
    overflow: auto;
    white-space: pre-wrap;
    word-break: break-word;
    border: 1px solid rgba(56, 189, 248, 0.24);
    margin-top: 10px;
  }

  .snapshot-card {
    background: #F9FAFB;
    border: 1px solid var(--border-soft);
    border-left: 4px solid var(--accent-blue);
    border-radius: 15px;
    padding: 13px;
    margin-top: 10px;
  }

  .snapshot-card-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    flex-wrap: wrap;
    margin-bottom: 5px;
  }

  .snapshot-title {
    font-size: 0.92rem;
    font-weight: 800;
    color: var(--text-main);
  }

  .download-bar-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
    margin-top: 12px;
  }

  .download-action-link {
    text-decoration: none;
    text-align: center;
    padding: 11px 12px;
    border-radius: 13px;
    font-size: 0.82rem;
    font-weight: 800;
    display: block;
  }

  .dl-blue {
    background: var(--accent-blue);
    color: #FFFFFF;
    box-shadow: 0 6px 16px rgba(0, 82, 204, 0.22);
  }

  .dl-red {
    background: rgba(217, 45, 32, 0.1);
    color: var(--accent-red);
    border: 1px solid rgba(217, 45, 32, 0.25);
  }

  .export-note-card {
    background: #F0F6FF;
    border: 1px solid rgba(0, 82, 204, 0.18);
    border-left: 4px solid var(--accent-blue);
    border-radius: 14px;
    padding: 12px;
    margin-top: 10px;
  }
</style>
"""

EXPORT_HUB_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>Exportación y Respaldo | C-PRE Marketing</title>
  """ + BASE_STYLES + AUTH_STYLES + HOME_STYLES + NEWS_STYLES + CAMPAIGN_STYLES + EXPORT_STYLES + """
</head>
<body>
  <div class="spark yellow"></div>
  <div class="spark blue"></div>
  <div class="spark red"></div>

  <header class="top-header">
    <div class="brand-title">C-PRE <span>MARKETING</span></div>
    <form class="search-box" action="/search" method="get">
      <input type="search" name="q" placeholder="Buscar..." aria-label="Buscar">
    </form>
  </header>

  <main class="main-stage">
    <section class="export-hero">
      <div class="badge-row">
        <span class="pill-blue">ETAPA 14 · RESPALDO</span>
        <span class="pill-red">PORTABILIDAD TOTAL</span>
      </div>
      <h1>Exportación y Respaldo</h1>
      <p>
        Descarga tus campañas, borradores, calendario, plantillas, historial y preferencias en JSON o reporte TXT, o crea puntos de restauración internos.
      </p>
      <div class="profe-status-strip">
        <span>Cuenta: <strong>@{{ username }}</strong></span>
        <span>Snapshots: <strong>{{ snapshots|length }}</strong></span>
        <span>Peso JSON: <strong>{{ payload_kb }} KB</strong></span>
      </div>
    </section>

    {% if flash_msg %}
      <div class="flash-banner {{ 'flash-err' if flash_error else 'flash-ok' }}">
        {{ flash_msg }}
      </div>
    {% endif %}

    <section class="floating-panel">
      <h2>Inventario listo para exportar</h2>
      <div class="backup-grid-2">
        <div class="backup-stat-tile">
          <div class="backup-stat-k">Campañas</div>
          <div class="backup-stat-v">{{ summary.campaigns }}</div>
          <div class="backup-stat-s">Metas y progreso</div>
        </div>
        <div class="backup-stat-tile">
          <div class="backup-stat-k">Estudio Visual</div>
          <div class="backup-stat-v">{{ summary.drafts }}</div>
          <div class="backup-stat-s">Piezas guardadas</div>
        </div>
        <div class="backup-stat-tile">
          <div class="backup-stat-k">Agenda Editorial</div>
          <div class="backup-stat-v">{{ summary.calendar }}</div>
          <div class="backup-stat-s">Bloques semanales</div>
        </div>
        <div class="backup-stat-tile">
          <div class="backup-stat-k">Plantillas & Chat</div>
          <div class="backup-stat-v">{{ summary.custom_templates + summary.ai_messages }}</div>
          <div class="backup-stat-s">Guiones e historial</div>
        </div>
      </div>

      <div class="module-check-list">
        {% for row in module_rows %}
          <div class="module-check-row">
            <span class="module-check-name">{{ row.label }}</span>
            <span class="module-check-meta">{{ row.count }} elemento(s)</span>
          </div>
        {% endfor %}
      </div>

      <div class="download-bar-grid">
        <a href="/export/download/json" class="download-action-link dl-blue">Descargar JSON Completo</a>
        <a href="/export/download/txt" class="download-action-link dl-red">Descargar Resumen TXT</a>
      </div>
    </section>

    <section class="floating-panel">
      <div class="badge-row">
        <span class="pill-blue">PUNTOS DE RESTAURACIÓN</span>
        <span class="pill-red">SNAPSHOTS INTERNOS</span>
      </div>
      <h2>Guardar copia de seguridad rápida</h2>
      <form class="form-stack" action="/export/snapshot/create" method="post" style="margin-top:10px;">
        <input class="input-field" type="text" name="snapshot_label" maxlength="80" placeholder="Etiqueta del respaldo (ej. Antes de campaña semanal)" required>
        <button type="submit" class="btn-primary">Crear punto de restauración</button>
      </form>

      {% for snap in snapshots %}
        <article class="snapshot-card">
          <div class="snapshot-card-head">
            <span class="snapshot-title">{{ snap.label }}</span>
            <span class="pill-blue">{{ snap.created_short }}</span>
          </div>
          <p style="font-size:0.8rem;">
            Incluye {{ snap.counts_line }}
          </p>
          <div class="news-actions">
            <form action="/export/snapshot/restore/{{ snap.id }}" method="post" style="margin:0;">
              <button type="submit" class="react-btn saved">Restaurar este estado</button>
            </form>
            <form action="/export/snapshot/delete/{{ snap.id }}" method="post" style="margin:0;">
              <button type="submit" class="react-btn liked">Eliminar</button>
            </form>
          </div>
        </article>
      {% else %}
        <p style="margin-top:10px;">Aún no has creado puntos de restauración manuales en esta sesión.</p>
      {% endfor %}
    </section>

    <section class="floating-panel">
      <div class="badge-row">
        <span class="pill-blue">IMPORTAR RESPALDO</span>
        <span class="pill-red">JSON VALIDADO</span>
      </div>
      <h2>Restaurar desde código JSON</h2>
      <p>Pega aquí el contenido de un archivo JSON exportado previamente desde C-PRE Marketing o carga una plantilla de ejemplo para probar la validación.</p>
      <form class="form-stack" action="/export/import" method="post" style="margin-top:10px;">
        <textarea id="importJsonTextarea" class="textarea-field" name="raw_json" placeholder='{"app": "C-PRE Marketing", "data": ...}' required></textarea>
        <div class="news-actions" style="margin-top:2px;">
          <button type="button" class="react-btn" onclick="loadSampleBackupJson()">Cargar ejemplo JSON</button>
          <button type="button" class="react-btn" onclick="clearImportJson()">Limpiar campo</button>
        </div>
        <button type="submit" class="btn-secondary-blue" style="margin-top:4px;">Importar y restaurar respaldo</button>
      </form>
    </section>

    <section class="floating-panel">
      <div class="campaign-card-top">
        <h2 style="margin:0;">Vista previa del paquete JSON</h2>
        <div style="display:flex; gap:6px;">
          <button type="button" class="react-btn saved" onclick="copyBackupJson()">Copiar JSON</button>
          <button type="button" class="react-btn" onclick="togglePreviewWrap()">Ajuste línea</button>
        </div>
      </div>
      <pre id="backupJsonPreview" class="json-preview-box">{{ preview_json }}</pre>
      <span id="copyStatusHint" style="display:block; margin-top:6px; font-size:0.75rem; font-weight:700; color:var(--accent-blue);"></span>
    </section>

    <section class="floating-panel">
      <h2>Criterios de respaldo y portabilidad</h2>
      {% for faq in faq_items %}
        <div class="export-note-card">
          <div style="display:flex; align-items:center; justify-content:space-between; gap:8px;">
            <strong style="font-size:0.88rem; color:var(--text-main);">{{ faq.title }}</strong>
            <span class="pill-blue">{{ faq.code }}</span>
          </div>
          <p style="font-size:0.81rem; margin-top:4px;">{{ faq.detail }}</p>
        </div>
      {% endfor %}
    </section>
  </main>

  <nav class="bottom-dock">
    <a href="/home" class="dock-btn"><span>Inicio</span></a>
    <a href="/news" class="dock-btn"><span>Noticias</span></a>
    <a href="/studio" class="dock-btn"><span>Estudio</span></a>
    <a href="/profe-web" class="dock-btn"><span>Profe Web</span></a>
    <a href="/profile" class="dock-btn active"><span>Perfil</span></a>
  </nav>

  <script>
    (function() {
      window.copyBackupJson = function() {
        const box = document.getElementById("backupJsonPreview");
        const hint = document.getElementById("copyStatusHint");
        if (!box) return;
        const txt = box.textContent || "";
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(txt).then(function() {
            if (hint) hint.textContent = "JSON copiado al portapapeles.";
          }).catch(function() {
            if (hint) hint.textContent = "Selecciona el bloque y copia manualmente.";
          });
        } else if (hint) {
          hint.textContent = "Selecciona el bloque y copia manualmente.";
        }
      };

      window.togglePreviewWrap = function() {
        const box = document.getElementById("backupJsonPreview");
        if (!box) return;
        const isNowrap = box.style.whiteSpace === "pre";
        box.style.whiteSpace = isNowrap ? "pre-wrap" : "pre";
      };

      window.loadSampleBackupJson = function() {
        const area = document.getElementById("importJsonTextarea");
        if (!area) return;
        const sample = {
          app: "C-PRE Marketing",
          schema_version: "1.0",
          data: {
            campaigns: [
              {
                id: "camp-sample-1",
                name: "Prueba de Gancho Directo",
                channel: "TikTok",
                objective_id: "reach-growth",
                objective_label: "Alcance y Descubrimiento",
                kpi_label: "Impresiones / Vistas",
                goal_value: 3000,
                current_value: 750,
                brief: "Validar apertura de 2 segundos con título de alto contraste.",
                status: "active",
                created_at: new Date().toISOString()
              }
            ]
          }
        };
        area.value = JSON.stringify(sample, null, 2);
      };

      window.clearImportJson = function() {
        const area = document.getElementById("importJsonTextarea");
        if (area) area.value = "";
      };
    })();
  </script>
</body>
</html>
"""


def _collect_user_workspace_bundle(user_obj: dict) -> dict:
    username = user_obj["username"]
    campaigns = list(APP_STATE.get("user_campaigns", {}).get(username, []))
    drafts = list(APP_STATE.get("studio_drafts", {}).get(username, []))
    calendar_items = list(APP_STATE.get("editorial_calendar", {}).get(username, []))
    custom_templates = list(APP_STATE.get("custom_templates", {}).get(username, []))
    favorite_templates = sorted(list(APP_STATE.get("favorite_templates", {}).get(username, set())))
    roulette_history = list(APP_STATE.get("roulette_history", {}).get(username, []))
    profe_chats = list(APP_STATE.get("profe_web_chats", {}).get(username, []))
    portfolio_items = list(APP_STATE.get("creator_profiles", {}).get(username, {}).get("portfolio", []))
    profile_data = dict(APP_STATE.get("creator_profiles", {}).get(username, {}))
    settings_data = dict(APP_STATE.get("user_settings", {}).get(username, {}))

    return {
        "app": "C-PRE Marketing",
        "schema_version": "1.0",
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "account": {
            "username": username,
            "provider": user_obj.get("provider", "C-PRE"),
        },
        "data": {
            "profile": profile_data,
            "portfolio": portfolio_items,
            "settings": settings_data,
            "campaigns": campaigns,
            "studio_drafts": drafts,
            "editorial_calendar": calendar_items,
            "custom_templates": custom_templates,
            "favorite_templates": favorite_templates,
            "roulette_history": roulette_history,
            "profe_web_chats": profe_chats,
        },
    }


def _apply_workspace_bundle(user_obj: dict, bundle: dict) -> None:
    username = user_obj["username"]
    data = bundle.get("data") if isinstance(bundle.get("data"), dict) else {}

    if isinstance(data.get("campaigns"), list):
        APP_STATE.setdefault("user_campaigns", {})[username] = data["campaigns"][:30]
    if isinstance(data.get("studio_drafts"), list):
        APP_STATE.setdefault("studio_drafts", {})[username] = data["studio_drafts"][:25]
    if isinstance(data.get("editorial_calendar"), list):
        APP_STATE.setdefault("editorial_calendar", {})[username] = data["editorial_calendar"][:50]
    if isinstance(data.get("custom_templates"), list):
        APP_STATE.setdefault("custom_templates", {})[username] = data["custom_templates"][:25]
    if isinstance(data.get("favorite_templates"), list):
        APP_STATE.setdefault("favorite_templates", {})[username] = set(str(x) for x in data["favorite_templates"])
    if isinstance(data.get("roulette_history"), list):
        APP_STATE.setdefault("roulette_history", {})[username] = data["roulette_history"][:25]
    if isinstance(data.get("profe_web_chats"), list):
        APP_STATE.setdefault("profe_web_chats", {})[username] = data["profe_web_chats"][:40]
    if isinstance(data.get("profile"), dict) and data["profile"]:
        prof_copy = dict(data["profile"])
        prof_copy["username"] = username
        if isinstance(data.get("portfolio"), list):
            prof_copy["portfolio"] = data["portfolio"][:20]
        APP_STATE.setdefault("creator_profiles", {})[username] = prof_copy
    elif isinstance(data.get("portfolio"), list):
        prof_existing = APP_STATE.setdefault("creator_profiles", {}).setdefault(
            username,
            {"username": username, "provider": user_obj.get("provider", "C-PRE"), "initials": (username[:2] or "CP").upper()},
        )
        prof_existing["portfolio"] = data["portfolio"][:20]
    if isinstance(data.get("settings"), dict) and data["settings"]:
        APP_STATE.setdefault("user_settings", {})[username] = dict(data["settings"])


def _build_plain_text_report(bundle: dict) -> str:
    acc = bundle.get("account", {})
    data = bundle.get("data", {})
    lines = [
        "====================================================",
        "REPORTE DE RESPALDO - C-PRE MARKETING",
        "====================================================",
        f"Usuario: @{acc.get('username', 'creador')}",
        f"Proveedor: {acc.get('provider', 'C-PRE')}",
        f"Fecha UTC: {bundle.get('exported_at', '')}",
        "",
        "--- RESUMEN GENERAL ---",
        f"* Campañas registradas: {len(data.get('campaigns', []))}",
        f"* Borradores en Estudio: {len(data.get('studio_drafts', []))}",
        f"* Piezas en Calendario: {len(data.get('editorial_calendar', []))}",
        f"* Plantillas personalizadas: {len(data.get('custom_templates', []))}",
        f"* Giros de Ruleta: {len(data.get('roulette_history', []))}",
        f"* Mensajes Profe Web: {len(data.get('profe_web_chats', []))}",
        "",
        "--- CAMPAÑAS ---",
    ]
    for c in data.get("campaigns", []):
        lines.append(
            f"- [{c.get('status', 'active').upper()}] {c.get('name', '')} "
            f"({c.get('channel', '')}): {c.get('current_value', 0)}/{c.get('goal_value', 0)}"
        )

    lines.append("")
    lines.append("--- BORRADORES DE ESTUDIO ---")
    for d in data.get("studio_drafts", []):
        lines.append(
            f"- {d.get('headline', '')} | {d.get('format_label', '')} | Escena: {d.get('scene_name', '')}"
        )

    lines.append("")
    lines.append("--- CALENDARIO EDITORIAL ---")
    for e in data.get("editorial_calendar", []):
        state_txt = "PUBLICADA" if e.get("is_done") else "PENDIENTE"
        lines.append(
            f"- [{state_txt}] {e.get('day_name', '')} {e.get('time_slot', '')} "
            f"({e.get('channel', '')}): {e.get('piece_title', '')}"
        )

    lines.append("")
    lines.append("--- GIROS DE RULETA ---")
    for g in data.get("roulette_history", []):
        lines.append(
            f"- [{g.get('spun_at_short', '--:--')}] {g.get('label', '')}: {g.get('title', '')}"
        )

    return "\n".join(lines)

    return redirect(url_for("export_hub", msg="Punto de restauración guardado correctamente."))


@app.post("/export/snapshot/restore/<snap_id>")
def export_restore_snapshot(snap_id: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    user_snaps = APP_STATE.setdefault("workspace_snapshots", {}).setdefault(user["username"], [])
    target = next((s for s in user_snaps if s["id"] == snap_id), None)
    if not target:
        return redirect(url_for("export_hub", msg="No se encontró el punto de restauración.", err=1))

    _apply_workspace_bundle(user, target["bundle"])
    return redirect(url_for("export_hub", msg=f"Estado '{target['label']}' restaurado con éxito."))


@app.post("/export/snapshot/delete/<snap_id>")
def export_delete_snapshot(snap_id: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    user_snaps = APP_STATE.setdefault("workspace_snapshots", {}).setdefault(user["username"], [])
    APP_STATE["workspace_snapshots"][user["username"]] = [s for s in user_snaps if s["id"] != snap_id]
    return redirect(url_for("export_hub", msg="Punto de restauración eliminado."))


@app.post("/export/import")
def export_import_json():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    raw_json = (request.form.get("raw_json") or "").strip()
    if not raw_json:
        return redirect(url_for("export_hub", msg="Pega un paquete JSON antes de importar.", err=1))

    try:
        parsed = json.loads(raw_json)
    except ValueError:
        return redirect(url_for("export_hub", msg="El texto ingresado no es un JSON válido.", err=1))

    if not isinstance(parsed, dict) or parsed.get("app") != "C-PRE Marketing" or not isinstance(parsed.get("data"), dict):
        return redirect(url_for("export_hub", msg="El formato del JSON no corresponde a un respaldo de C-PRE Marketing.", err=1))

    _apply_workspace_bundle(user, parsed)
    return redirect(url_for("export_hub", msg="Respaldo importado y aplicado a tu cuenta."))
HELP_MODULES_GUIDE = [
    {
        "route": "/home",
        "tag": "ETAPA 3",
        "title": "Inicio y Buscador",
        "summary": "Explora el carrusel destacado, filtra módulos y busca campañas, plantillas o piezas agendadas.",
    },
    {
        "route": "/news",
        "tag": "ETAPA 4",
        "title": "Noticias y Radar 3.5h",
        "summary": "Consulta tendencias rotativas cada 3.5 horas, publica aportes moderados y reacciona con útil o guardar.",
    },
    {
        "route": "/studio",
        "tag": "ETAPA 5",
        "title": "Estudio Visual",
        "summary": "Cambia escenas de fondo, aplica plantillas rápidas, edita textos en vivo y guarda borradores.",
    },
    {
        "route": "/roulette",
        "tag": "ETAPA 6",
        "title": "Ruleta Creativa",
        "summary": "Gira para obtener ángulos de contenido, ganchos o retos y guarda tu historial de giros.",
    },
    {
        "route": "/profe-web",
        "tag": "ETAPA 7",
        "title": "Profe Web IA",
        "summary": "Consulta por ganchos, copys, planes de contenido o revisión creativa con soporte Gemini o guía local.",
    },
    {
        "route": "/campaigns",
        "tag": "ETAPA 8",
        "title": "Gestor de Campañas",
        "summary": "Crea campañas por canal y objetivo, suma avances numéricos, pausa o marca metas completadas.",
    },
    {
        "route": "/templates",
        "tag": "ETAPA 9",
        "title": "Plantillas y Ganchos",
        "summary": "Filtra estructuras base y propias, marca favoritas y envía ganchos directo al Estudio Visual.",
    },
    {
        "route": "/calendar",
        "tag": "ETAPA 10",
        "title": "Calendario Editorial",
        "summary": "Programa publicaciones por día y franja horaria y marca piezas como pendientes o publicadas.",
    },
    {
        "route": "/analytics",
        "tag": "ETAPA 11",
        "title": "Analítica y Métricas",
        "summary": "Revisa tu puntaje creativo, progreso de campañas, distribución por canal y recomendaciones.",
    },
    {
        "route": "/profile",
        "tag": "ETAPA 12",
        "title": "Perfil y Portafolio",
        "summary": "Edita tu rol, nicho y biografía y administra tus piezas destacadas en el portafolio.",
    },
    {
        "route": "/settings",
        "tag": "ETAPA 13",
        "title": "Ajustes y Preferencias",
        "summary": "Configura tema visual, densidad, ruta inicial, sonidos, audio ambiental y alertas.",
    },
    {
        "route": "/export",
        "tag": "ETAPA 14",
        "title": "Exportación y Respaldo",
        "summary": "Descarga paquetes JSON o TXT, crea snapshots internos y restaura o importa respaldos.",
    },
]

HELP_TROUBLESHOOTING_ITEMS = [
    {
        "code": "DIAG-01",
        "title": "Redirección al inicio o pantalla de acceso",
        "fix": "Si no has aceptado los términos o la sesión no está activa, las rutas protegidas redirigen a la entrada o a /auth. Inicia sesión o revalida la sesión activa.",
    },
    {
        "code": "DIAG-02",
        "title": "Datos reiniciados tras recargar o reiniciar el servidor",
        "fix": "El estado en memoria se mantiene mientras el proceso está activo. Usa /export para descargar tu JSON o crear un snapshot antes de probar cambios grandes.",
    },
    {
        "code": "DIAG-03",
        "title": "Profe Web responde en modo guía local",
        "fix": "Cuando no hay GOOGLE_API_KEY configurada o no hay conexión externa, Profe Web entrega respuestas estructuradas locales sin bloquear el flujo.",
    },
    {
        "code": "DIAG-04",
        "title": "Error de validación al publicar, guardar o importar",
        "fix": "Revisa longitudes mínimas de campos, formato numérico en metas/avances o estructura JSON válida con la clave 'app': 'C-PRE Marketing'.",
    },
]

HELP_STYLES = """
<style>
  .help-hero {
    background: linear-gradient(150deg, #090D16 0%, #111827 55%, #172554 100%);
    color: #FFFFFF;
    border-radius: 22px;
    padding: 18px;
    border: 1px solid rgba(56, 189, 248, 0.25);
    box-shadow: 0 16px 36px rgba(15, 23, 42, 0.24);
  }

  .help-hero h1,
  .help-hero h2 {
    color: #FFFFFF;
  }

  .help-hero p {
    color: #CBD5E1;
  }

  .diag-grid-2 {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
    margin-top: 12px;
  }

  .diag-tile {
    background: #F8FAFC;
    border: 1px solid var(--border-soft);
    border-radius: 15px;
    padding: 12px;
  }

  .diag-tile-k {
    font-size: 0.7rem;
    font-weight: 800;
    text-transform: uppercase;
    color: var(--text-muted);
  }

  .diag-tile-v {
    font-size: 1.05rem;
    font-weight: 900;
    color: var(--text-main);
    margin-top: 4px;
  }

  .diag-tile-s {
    font-size: 0.74rem;
    font-weight: 700;
    color: var(--accent-blue);
    margin-top: 2px;
  }

  .guide-module-card {
    background: #F9FAFB;
    border: 1px solid var(--border-soft);
    border-left: 4px solid var(--accent-blue);
    border-radius: 15px;
    padding: 12px 14px;
    margin-top: 10px;
  }

  .guide-module-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    flex-wrap: wrap;
    margin-bottom: 4px;
  }

  .guide-module-title {
    font-size: 0.92rem;
    font-weight: 800;
    color: var(--text-main);
  }

  .guide-route-link {
    font-size: 0.78rem;
    font-weight: 800;
    color: var(--accent-blue);
    text-decoration: none;
  }

  .diag-log-item {
    background: #F8FAFC;
    border: 1px solid var(--border-soft);
    border-left: 4px solid var(--accent-red);
    border-radius: 14px;
    padding: 11px 13px;
    margin-top: 9px;
  }
</style>
"""

HELP_HUB_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>Centro de Ayuda y Diagnóstico | C-PRE Marketing</title>
  """ + BASE_STYLES + AUTH_STYLES + HOME_STYLES + NEWS_STYLES + CAMPAIGN_STYLES + HELP_STYLES + """
</head>
<body>
  <div class="spark yellow"></div>
  <div class="spark blue"></div>
  <div class="spark red"></div>

  <header class="top-header">
    <div class="brand-title">C-PRE <span>MARKETING</span></div>
    <form class="search-box" action="/search" method="get">
      <input type="search" name="q" placeholder="Buscar..." aria-label="Buscar">
    </form>
  </header>

  <main class="main-stage">
    <section class="help-hero">
      <div class="badge-row">
        <span class="pill-blue">ETAPA 15 · AYUDA Y DIAGNÓSTICO</span>
        <span class="pill-red">CIERRE BLOQUE BASE</span>
      </div>
      <h1>Centro de Ayuda y Diagnóstico</h1>
      <p>
        Revisa el estado de salud de tu sesión, consulta los módulos disponibles y ejecuta diagnósticos rápidos antes de pasar a las etapas 16 a 20.
      </p>
      <div class="profe-status-strip">
        <span>Usuario: <strong>@{{ username }}</strong></span>
        <span>Rutas verificadas: <strong>{{ verified_routes }}/{{ total_routes }}</strong></span>
        <span>Estado: <strong>{{ health_status }}</strong></span>
      </div>
    </section>

    {% if flash_msg %}
      <div class="flash-banner {{ 'flash-err' if flash_error else 'flash-ok' }}">
        {{ flash_msg }}
      </div>
    {% endif %}

    <section class="floating-panel">
      <div class="campaign-card-top">
        <h2 style="margin:0;">Diagnóstico rápido del sistema</h2>
        <form action="/help/check" method="post" style="margin:0;">
          <button type="submit" class="react-btn saved">Ejecutar verificación</button>
        </form>
      </div>

      <div class="diag-grid-2">
        <div class="diag-tile">
          <div class="diag-tile-k">Términos y Sesión</div>
          <div class="diag-tile-v">{{ 'OK · Activa' if session_ok else 'Pendiente' }}</div>
          <div class="diag-tile-s">Proveedor: {{ provider_label }}</div>
        </div>
        <div class="diag-tile">
          <div class="diag-tile-k">Motor Profe Web</div>
          <div class="diag-tile-v">{{ 'Gemini API' if ai_key_ready else 'Guía Local' }}</div>
          <div class="diag-tile-s">{{ 'Clave configurada' if ai_key_ready else 'Fallback activo' }}</div>
        </div>
        <div class="diag-tile">
          <div class="diag-tile-k">Registros de Usuario</div>
          <div class="diag-tile-v">{{ total_user_items }}</div>
          <div class="diag-tile-s">Campañas, agenda y piezas</div>
        </div>
        <div class="diag-tile">
          <div class="diag-tile-k">Radar de Noticias</div>
          <div class="diag-tile-v">{{ news_posts_count }}</div>
          <div class="diag-tile-s">Publicaciones en memoria</div>
        </div>
      </div>

      <div class="module-check-list">
        {% for chk in route_checks %}
          <div class="module-check-row">
            <span class="module-check-name">{{ chk.label }} ({{ chk.rule }})</span>
            <span class="module-check-meta">{{ 'Registrada' if chk.present else 'No cargada' }}</span>
          </div>
        {% endfor %}
      </div>
    </section>

    <section class="floating-panel">
      <h2>Guía rápida de módulos (Etapas 3 a 14)</h2>
      <p>Accesos directos a cada sección construida en la aplicación:</p>

      {% for mod in modules_guide %}
        <article class="guide-module-card">
          <div class="guide-module-top">
            <span class="guide-module-title">{{ mod.title }}</span>
            <span class="pill-blue">{{ mod.tag }}</span>
          </div>
          <p style="font-size:0.82rem;">{{ mod.summary }}</p>
          <div style="margin-top:6px;">
            <a href="{{ mod.route }}" class="guide-route-link">Abrir {{ mod.route }} →</a>
          </div>
        </article>
      {% endfor %}
    </section>

    <section class="floating-panel">
      <h2>Solución rápida de incidencias</h2>
      {% for item in troubleshooting %}
        <div class="diag-log-item">
          <div class="guide-module-top">
            <strong style="font-size:0.88rem; color:var(--text-main);">{{ item.title }}</strong>
            <span class="pill-red">{{ item.code }}</span>
          </div>
          <p style="font-size:0.81rem; margin-top:4px;">{{ item.fix }}</p>
        </div>
      {% endfor %}
    </section>

    <section class="floating-panel">
      <div class="badge-row">
        <span class="pill-blue">BITÁCORA DE VERIFICACIONES</span>
        <span class="pill-red">{{ check_logs|length }} EJECUCIÓN(ES)</span>
      </div>
      <h2>Historial de diagnósticos</h2>

      {% for log in check_logs %}
        <div class="diag-log-item" style="border-left-color:var(--accent-blue);">
          <div class="guide-module-top">
            <strong style="font-size:0.86rem; color:var(--text-main);">{{ log.summary }}</strong>
            <span class="pill-blue">{{ log.checked_at_short }}</span>
          </div>
          <p style="font-size:0.79rem; margin-top:3px;">{{ log.detail }}</p>
        </div>
      {% else %}
        <p style="margin-top:8px;">Pulsa "Ejecutar verificación" arriba para registrar un chequeo completo de rutas y estado.</p>
      {% endfor %}
    </section>
  </main>

  <nav class="bottom-dock">
    <a href="/home" class="dock-btn"><span>Inicio</span></a>
    <a href="/news" class="dock-btn"><span>Noticias</span></a>
    <a href="/studio" class="dock-btn"><span>Estudio</span></a>
    <a href="/profe-web" class="dock-btn"><span>Profe Web</span></a>
    <a href="/profile" class="dock-btn active"><span>Perfil</span></a>
  </nav>
</body>
</html>
"""


def _collect_route_diagnostics() -> list:
    expected = [
        ("Inicio", "/home"),
        ("Noticias", "/news"),
        ("Estudio", "/studio"),
        ("Ruleta", "/roulette"),
        ("Profe Web", "/profe-web"),
        ("Campañas", "/campaigns"),
        ("Plantillas", "/templates"),
        ("Calendario", "/calendar"),
        ("Analítica", "/analytics"),
        ("Perfil", "/profile"),
        ("Ajustes", "/settings"),
        ("Exportación", "/export"),
        ("Ayuda", "/help"),
    ]
    registered_rules = {rule.rule for rule in app.url_map.iter_rules()}
    out = []
    for label, path in expected:
        out.append({"label": label, "rule": path, "present": path in registered_rules})
    return out


@app.get("/help")
def help_hub():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub", msg="Inicia sesión para abrir el Centro de Ayuda."))

    username = user["username"]
    checks = _collect_route_diagnostics()
    verified = sum(1 for c in checks if c["present"])
    total_routes = len(checks)
    health_status = "Operativo" if verified == total_routes else "Revisión"

    total_user_items = (
        len(APP_STATE.get("user_campaigns", {}).get(username, []))
        + len(APP_STATE.get("studio_drafts", {}).get(username, []))
        + len(APP_STATE.get("editorial_calendar", {}).get(username, []))
        + len(APP_STATE.get("custom_templates", {}).get(username, []))
    )

    ai_key_ready = bool((app.config.get("GOOGLE_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip())
    news_posts_count = len(NEWS_FEED_STATE.get("posts", [])) if "NEWS_FEED_STATE" in globals() else 0
    check_logs = APP_STATE.setdefault("diagnostic_logs", {}).setdefault(username, [])

    return render_template_string(
        HELP_HUB_TEMPLATE,
        username=username,
        provider_label=user.get("provider", "C-PRE"),
        session_ok=True,
        verified_routes=verified,
        total_routes=total_routes,
        health_status=health_status,
        total_user_items=total_user_items,
        ai_key_ready=ai_key_ready,
        news_posts_count=news_posts_count,
        route_checks=checks,
        modules_guide=HELP_MODULES_GUIDE,
        troubleshooting=HELP_TROUBLESHOOTING_ITEMS,
        check_logs=check_logs[:10],
        flash_msg=request.args.get("msg", ""),
        flash_error=request.args.get("err", "0") == "1",
    )


@app.post("/help/check")
def help_run_diagnostic():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    checks = _collect_route_diagnostics()
    verified = sum(1 for c in checks if c["present"])
    total_routes = len(checks)
    missing = [c["rule"] for c in checks if not c["present"]]

    now_dt = datetime.now(timezone.utc)
    log_entry = {
        "id": f"diag-{int(now_dt.timestamp() * 1000)}",
        "summary": f"Chequeo de rutas: {verified}/{total_routes} activas",
        "detail": (
            "Todas las rutas base de la aplicación están registradas correctamente."
            if not missing
            else f"Rutas pendientes de cargar: {', '.join(missing)}"
        ),
        "checked_at_short": now_dt.strftime("%H:%M:%S"),
    }

    logs = APP_STATE.setdefault("diagnostic_logs", {}).setdefault(user["username"], [])
    logs.insert(0, log_entry)
    APP_STATE["diagnostic_logs"][user["username"]] = logs[:15]

    return redirect(url_for("help_hub", msg=f"Diagnóstico completado: {verified}/{total_routes} rutas verificadas."))
AMBIENT_TRACKS = [
    {
        "id": "track-pulse-studio",
        "name": "Pulso Estudio Limpio",
        "bpm": 88,
        "notes_hz": [261.63, 329.63, 392.00, 493.88, 523.25],
        "mood": "Enfoque · Ritmo constante",
    },
    {
        "id": "track-midnight-work",
        "name": "Cabina Nocturna Pro",
        "bpm": 76,
        "notes_hz": [220.00, 277.18, 329.63, 440.00, 554.37],
        "mood": "Sereno · Profundo",
    },
    {
        "id": "track-sprint-energy",
        "name": "Sprint Creativo Up",
        "bpm": 102,
        "notes_hz": [293.66, 369.99, 440.00, 587.33, 659.25],
        "mood": "Ágil · Impulso",
    },
]

STAGE16_STYLES = """
<style>
  .cpre-welcome-overlay {
    position: fixed;
    inset: 0;
    z-index: 9999;
    background: radial-gradient(circle at 20% 20%, rgba(0, 82, 204, 0.34), transparent 45%),
                radial-gradient(circle at 82% 78%, rgba(217, 45, 32, 0.30), transparent 45%),
                linear-gradient(155deg, #060913 0%, #0B1120 55%, #111827 100%);
    color: #FFFFFF;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 20px;
    opacity: 0;
    pointer-events: none;
    transition: opacity 0.32s ease;
  }

  .cpre-welcome-overlay.is-open {
    opacity: 1;
    pointer-events: auto;
  }

  .cpre-welcome-card {
    position: relative;
    width: 100%;
    max-width: 430px;
    border-radius: 26px;
    padding: 24px 20px;
    background: rgba(15, 23, 42, 0.88);
    border: 1px solid rgba(255, 255, 255, 0.16);
    box-shadow: 0 24px 60px rgba(0, 0, 0, 0.55);
    text-align: center;
    overflow: hidden;
  }

  .cpre-orbit-stage {
    position: relative;
    width: 138px;
    height: 138px;
    margin: 6px auto 16px;
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .cpre-orbit-ring-outer {
    position: absolute;
    inset: 0;
    border-radius: 50%;
    border: 2px dashed rgba(56, 189, 248, 0.55);
    animation: cpreSpinCW 9s linear infinite;
  }

  .cpre-orbit-ring-inner {
    position: absolute;
    inset: 16px;
    border-radius: 50%;
    border: 2px solid rgba(239, 68, 68, 0.55);
    border-top-color: #FACC15;
    animation: cpreSpinCCW 5.2s linear infinite;
  }

  .cpre-orbit-core {
    position: relative;
    z-index: 2;
    width: 74px;
    height: 74px;
    border-radius: 22px;
    background: linear-gradient(135deg, #0052CC 0%, #D92D20 100%);
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 900;
    font-size: 1.05rem;
    letter-spacing: 0.6px;
    box-shadow: 0 12px 28px rgba(0, 82, 204, 0.45);
    animation: cprePulseFloat 2.8s ease-in-out infinite alternate;
  }

  .cpre-orbit-dot {
    position: absolute;
    width: 12px;
    height: 12px;
    border-radius: 50%;
    top: -6px;
    left: 50%;
    margin-left: -6px;
    background: #FACC15;
    box-shadow: 0 0 12px rgba(250, 204, 21, 0.85);
  }

  @keyframes cpreSpinCW {
    from { transform: rotate(0deg); }
    to { transform: rotate(360deg); }
  }

  @keyframes cpreSpinCCW {
    from { transform: rotate(360deg); }
    to { transform: rotate(0deg); }
  }

  @keyframes cprePulseFloat {
    0% { transform: translateY(0px) scale(1); }
    100% { transform: translateY(-5px) scale(1.04); }
  }

  .cpre-welcome-title {
    font-size: 1.45rem;
    font-weight: 900;
    letter-spacing: -0.02em;
    color: #FFFFFF;
  }

  .cpre-welcome-sub {
    margin-top: 8px;
    font-size: 0.9rem;
    line-height: 1.48;
    color: #CBD5E1;
  }

  .cpre-welcome-actions {
    display: grid;
    grid-template-columns: 1fr;
    gap: 10px;
    margin-top: 18px;
  }

  .cpre-audio-fab {
    position: fixed;
    right: 14px;
    bottom: 84px;
    z-index: 950;
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 8px 12px;
    border-radius: 999px;
    background: rgba(11, 17, 32, 0.92);
    color: #FFFFFF;
    border: 1px solid rgba(255, 255, 255, 0.18);
    box-shadow: 0 10px 26px rgba(0, 0, 0, 0.35);
    backdrop-filter: blur(10px);
    font-size: 0.76rem;
    font-weight: 800;
  }

  .cpre-fab-spinner {
    width: 16px;
    height: 16px;
    border-radius: 50%;
    border: 2px solid rgba(255, 255, 255, 0.25);
    border-top-color: #38BDF8;
    animation: cpreSpinCW 2.4s linear infinite;
  }

  .cpre-fab-spinner.paused {
    animation-play-state: paused;
    border-top-color: #94A3B8;
  }

  .cpre-fab-btn {
    border: none;
    border-radius: 999px;
    padding: 5px 9px;
    font-size: 0.7rem;
    font-weight: 800;
    cursor: pointer;
    background: rgba(255, 255, 255, 0.14);
    color: #FFFFFF;
  }

  .cpre-fab-btn.active-music {
    background: #0052CC;
    color: #FFFFFF;
  }

  .atmosphere-control-card {
    background: linear-gradient(150deg, #090D16 0%, #111827 55%, #1E293B 100%);
    color: #FFFFFF;
    border-radius: 22px;
    padding: 18px;
    border: 1px solid rgba(56, 189, 248, 0.24);
    box-shadow: 0 16px 36px rgba(15, 23, 42, 0.25);
  }

  .atmosphere-control-card h1,
  .atmosphere-control-card h2 {
    color: #FFFFFF;
  }

  .atmosphere-control-card p {
    color: #CBD5E1;
  }

  .track-selector-grid {
    display: grid;
    grid-template-columns: 1fr;
    gap: 10px;
    margin-top: 12px;
  }

  .track-option-box {
    background: #F8FAFC;
    border: 1.5px solid var(--border-soft);
    border-radius: 15px;
    padding: 12px 14px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
  }

  .track-option-box.selected {
    border-color: var(--accent-blue);
    background: rgba(0, 82, 204, 0.05);
  }

  .spinner-showcase-row {
    display: flex;
    align-items: center;
    justify-content: space-around;
    gap: 12px;
    padding: 16px 10px;
    border-radius: 16px;
    background: #0B1120;
    margin-top: 12px;
    border: 1px solid rgba(255, 255, 255, 0.12);
  }

  .rotor-sample {
    width: 58px;
    height: 58px;
    border-radius: 50%;
    border: 3px dashed #38BDF8;
    border-bottom-color: #EF4444;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #FFFFFF;
    font-size: 0.72rem;
    font-weight: 900;
    animation: cpreSpinCW 4.5s linear infinite;
  }

  .rotor-sample.reverse {
    border-style: solid;
    border-color: rgba(250, 204, 21, 0.35);
    border-top-color: #FACC15;
    animation: cpreSpinCCW 3.2s linear infinite;
  }

  .rotor-sample.pulse-disc {
    border-style: dotted;
    border-color: #EF4444;
    border-left-color: #0052CC;
    animation: cpreSpinCW 2.2s linear infinite;
  }
</style>
"""

STAGE16_HUB_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>Atmósfera, Giro y Sonido | C-PRE Marketing</title>
  """ + BASE_STYLES + AUTH_STYLES + HOME_STYLES + NEWS_STYLES + CAMPAIGN_STYLES + STAGE16_STYLES + """
</head>
<body data-sound-enabled="{{ '1' if stage16_cfg.click_sound else '0' }}"
      data-music-enabled="{{ '1' if stage16_cfg.ambient_music else '0' }}"
      data-track-id="{{ stage16_cfg.track_id }}"
      data-volume="{{ stage16_cfg.volume_pct }}">
  <div class="spark yellow"></div>
  <div class="spark blue"></div>
  <div class="spark red"></div>

  <header class="top-header">
    <div class="brand-title">C-PRE <span>MARKETING</span></div>
    <form class="search-box" action="/search" method="get">
      <input type="search" name="q" placeholder="Buscar..." aria-label="Buscar">
    </form>
  </header>

  <main class="main-stage">
    <section class="atmosphere-control-card">
      <div class="badge-row">
        <span class="pill-blue">ETAPA 16 · VIDA Y SONIDO</span>
        <span class="pill-red">WELCOME + GIRO + AUDIO</span>
      </div>
      <h1>Atmósfera, Giro y Sonido</h1>
      <p>
        Activa la bienvenida animada con anillo giratorio, prueba los sonidos de clic en cada botón y controla la música instrumental suave.
      </p>
      <div class="profe-status-strip">
        <span>Clics: <strong>{{ 'ON' if stage16_cfg.click_sound else 'OFF' }}</strong></span>
        <span>Música: <strong>{{ 'ON' if stage16_cfg.ambient_music else 'OFF' }}</strong></span>
        <span>Volumen: <strong>{{ stage16_cfg.volume_pct }}%</strong></span>
      </div>

      <div class="welcome-cta-row">
        <button type="button" class="btn-chip-blue" onclick="cpreOpenWelcomeModal(); cprePlayClickTone('confirm');">
          Abrir Welcome Animado
        </button>
        <button type="button" class="btn-chip-red" id="stage16MusicToggleBtn" onclick="cpreToggleAmbientMusic()">
          {{ 'Pausar Instrumental' if stage16_cfg.ambient_music else 'Reproducir Instrumental' }}
        </button>
      </div>
    </section>

    {% if flash_msg %}
      <div class="flash-banner {{ 'flash-err' if flash_error else 'flash-ok' }}">
        {{ flash_msg }}
      </div>
    {% endif %}

    <section class="floating-panel">
      <h2>Núcleo giratorio y micro-movimiento</h2>
      <p>Componentes circulares y flotantes pensados para dar dinamismo visual sin saturar la lectura.</p>

      <div class="spinner-showcase-row">
        <div class="rotor-sample">ORBITA</div>
        <div class="rotor-sample reverse">GIRO</div>
        <div class="rotor-sample pulse-disc">PULSO</div>
      </div>

      <div class="news-actions" style="margin-top:12px;">
        <button type="button" class="react-btn saved" onclick="cprePlayClickTone('tap'); cpreBoostRotorSpeed();">
          Acelerar giro prueba
        </button>
        <button type="button" class="react-btn" onclick="cprePlayClickTone('confirm');">
          Probar sonido de clic
        </button>
      </div>
    </section>

    <section class="floating-panel">
      <h2>Configuración de sonido y bienvenida</h2>
      <form class="form-stack" action="/atmosphere/save" method="post" style="margin-top:10px;">
        <label style="font-size:0.8rem; font-weight:800; color:var(--text-muted);">Base instrumental ambiental</label>
        <select class="select-field" name="track_id">
          {% for tr in tracks %}
            <option value="{{ tr.id }}" {{ 'selected' if stage16_cfg.track_id == tr.id else '' }}>
              {{ tr.name }} ({{ tr.bpm }} BPM · {{ tr.mood }})
            </option>
          {% endfor %}
        </select>

        <label style="font-size:0.8rem; font-weight:800; color:var(--text-muted);">Volumen suave (5% a 60%)</label>
        <input class="input-field" type="number" name="volume_pct" min="5" max="60" value="{{ stage16_cfg.volume_pct }}" required>

        <label style="font-size:0.8rem; font-weight:800; color:var(--text-muted);">Saludo del Welcome flotante</label>
        <input class="input-field" type="text" name="welcome_title" maxlength="75" value="{{ stage16_cfg.welcome_title }}" required>

        <input class="input-field" type="text" name="welcome_subtitle" maxlength="160" value="{{ stage16_cfg.welcome_subtitle }}" required>

        <div class="setting-toggle-row">
          <div>
            <div class="setting-toggle-title">Sonido en cada clic</div>
            <div class="setting-toggle-desc">Emite un toque suave y limpio al pulsar botones y controles</div>
          </div>
          <input type="checkbox" name="click_sound" value="1" {{ 'checked' if stage16_cfg.click_sound else '' }} style="width:20px; height:20px;">
        </div>

        <div class="setting-toggle-row">
          <div>
            <div class="setting-toggle-title">Música instrumental de fondo</div>
            <div class="setting-toggle-desc">Acorde suave y arpegio ambiental sintetizado sin archivos externos</div>
          </div>
          <input type="checkbox" name="ambient_music" value="1" {{ 'checked' if stage16_cfg.ambient_music else '' }} style="width:20px; height:20px;">
        </div>

        <div class="setting-toggle-row">
          <div>
            <div class="setting-toggle-title">Mostrar Welcome al entrar a Inicio</div>
            <div class="setting-toggle-desc">Presenta el panel animado de bienvenida con giro al iniciar sesión</div>
          </div>
          <input type="checkbox" name="show_welcome_modal" value="1" {{ 'checked' if stage16_cfg.show_welcome_modal else '' }} style="width:20px; height:20px;">
        </div>

        <button type="submit" class="btn-primary" style="margin-top:6px;">Guardar ajustes de atmósfera</button>
      </form>
    </section>

    <section class="floating-panel">
      <h2>Pistas instrumentales disponibles</h2>
      <div class="track-selector-grid">
        {% for tr in tracks %}
          <div class="track-option-box {{ 'selected' if stage16_cfg.track_id == tr.id else '' }}">
            <div>
              <div class="setting-toggle-title">{{ tr.name }}</div>
              <div class="setting-toggle-desc">{{ tr.bpm }} BPM · {{ tr.mood }}</div>
            </div>
            <button type="button" class="react-btn saved" onclick="cprePreviewTrack('{{ tr.id }}')">
              Escuchar
            </button>
          </div>
        {% endfor %}
      </div>
    </section>
  </main>

  <nav class="bottom-dock">
    <a href="/home" class="dock-btn"><span>Inicio</span></a>
    <a href="/news" class="dock-btn"><span>Noticias</span></a>
    <a href="/studio" class="dock-btn"><span>Estudio</span></a>
    <a href="/profe-web" class="dock-btn"><span>Profe Web</span></a>
    <a href="/profile" class="dock-btn active"><span>Perfil</span></a>
  </nav>
  """
STAGE16_RUNTIME_HTML_AND_JS = """
<div id="cpreWelcomeOverlay" class="cpre-welcome-overlay" role="dialog" aria-modal="true" aria-labelledby="cpreWelcomeHeading">
  <div class="cpre-welcome-card">
    <div class="cpre-orbit-stage">
      <div class="cpre-orbit-ring-outer"><span class="cpre-orbit-dot"></span></div>
      <div class="cpre-orbit-ring-inner"><span class="cpre-orbit-dot"></span></div>
      <div class="cpre-orbit-core">C-PRE</div>
    </div>
    <div class="badge-row" style="justify-content:center; margin-bottom:6px;">
      <span class="pill-blue">WORKSPACE ACTIVO</span>
      <span class="pill-red">EDICIÓN PRO</span>
    </div>
    <h2 id="cpreWelcomeHeading" class="cpre-welcome-title">Bienvenido a C-PRE Marketing</h2>
    <p id="cpreWelcomeSubtext" class="cpre-welcome-sub">
      Listo para crear piezas, girar ideas y mover tus campañas con ritmo propio.
    </p>
    <div class="cpre-welcome-actions">
      <button type="button" class="btn-primary" onclick="cpreDismissWelcome(true)">
        Entrar y activar sonido suave
      </button>
      <button type="button" class="btn-secondary-blue" style="background:rgba(255,255,255,0.08); color:#FFFFFF; border-color:rgba(255,255,255,0.22);" onclick="cpreDismissWelcome(false)">
        Continuar ahora
      </button>
    </div>
  </div>
</div>

<div id="cpreFloatingAudioBar" class="cpre-audio-fab" aria-label="Control de audio">
  <span id="cpreFabSpinner" class="cpre-fab-spinner paused"></span>
  <span id="cpreFabStatus">Música OFF</span>
  <button type="button" id="cpreFabMusicBtn" class="cpre-fab-btn" onclick="cpreToggleAmbientMusic()">Play</button>
  <button type="button" id="cpreFabClickBtn" class="cpre-fab-btn" onclick="cpreToggleClickSound()">Clic ON</button>
</div>

<script>
(function() {
  const TRACK_PRESETS = {
    "track-pulse-studio": { bpm: 88, notes: [261.63, 329.63, 392.00, 493.88, 523.25] },
    "track-midnight-work": { bpm: 76, notes: [220.00, 277.18, 329.63, 440.00, 554.37] },
    "track-sprint-energy": { bpm: 102, notes: [293.66, 369.99, 440.00, 587.33, 659.25] }
  };

  let audioCtx = null;
  let musicTimer = null;
  let noteCursor = 0;
  let clickEnabled = document.body.getAttribute("data-sound-enabled") !== "0";
  let musicEnabled = document.body.getAttribute("data-music-enabled") === "1";
  let currentTrackId = document.body.getAttribute("data-track-id") || "track-pulse-studio";
  let volumePct = parseInt(document.body.getAttribute("data-volume") || "22", 10);
  if (isNaN(volumePct)) volumePct = 22;

  function ensureAudioContext() {
    const AudioContextClass = window.AudioContext || window.webkitAudioContext;
    if (!AudioContextClass) return null;
    if (!audioCtx) {
      audioCtx = new AudioContextClass();
    }
    if (audioCtx.state === "suspended") {
      audioCtx.resume().catch(function() {});
    }
    return audioCtx;
  }

  window.cprePlayClickTone = function(kind) {
    if (!clickEnabled) return;
    const ctx = ensureAudioContext();
    if (!ctx) return;
    try {
      const now = ctx.currentTime;
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = kind === "confirm" ? "triangle" : "sine";
      const startFreq = kind === "confirm" ? 520 : 680;
      const endFreq = kind === "confirm" ? 780 : 420;
      osc.frequency.setValueAtTime(startFreq, now);
      osc.frequency.exponentialRampToValueAtTime(endFreq, now + 0.055);
      const peakGain = Math.min(0.12, Math.max(0.015, (volumePct / 100) * 0.25));
      gain.gain.setValueAtTime(0.0001, now);
      gain.gain.linearRampToValueAtTime(peakGain, now + 0.008);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.065);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now);
      osc.stop(now + 0.07);
    } catch (e) {}
  };

  function playSoftAmbientStep() {
    if (!musicEnabled) return;
    const ctx = ensureAudioContext();
    if (!ctx) return;
    const preset = TRACK_PRESETS[currentTrackId] || TRACK_PRESETS["track-pulse-studio"];
    const freq = preset.notes[noteCursor % preset.notes.length];
    noteCursor += 1;

    try {
      const now = ctx.currentTime;
      const osc = ctx.createOscillator();
      const filter = ctx.createBiquadFilter();
      const gain = ctx.createGain();

      osc.type = "sine";
      osc.frequency.setValueAtTime(freq, now);

      filter.type = "lowpass";
      filter.frequency.setValueAtTime(920, now);

      const softGain = Math.min(0.055, Math.max(0.008, (volumePct / 100) * 0.11));
      gain.gain.setValueAtTime(0.0001, now);
      gain.gain.linearRampToValueAtTime(softGain, now + 0.16);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + 1.15);

      osc.connect(filter);
      filter.connect(gain);
      gain.connect(ctx.destination);

      osc.start(now);
      osc.stop(now + 1.2);
    } catch (e) {}
  }

  function syncAudioUI() {
    const spinner = document.getElementById("cpreFabSpinner");
    const statusTxt = document.getElementById("cpreFabStatus");
    const musicBtn = document.getElementById("cpreFabMusicBtn");
    const clickBtn = document.getElementById("cpreFabClickBtn");
    const pageMusicBtn = document.getElementById("stage16MusicToggleBtn");

    if (spinner) {
      spinner.classList.toggle("paused", !musicEnabled);
    }
    if (statusTxt) {
      statusTxt.textContent = musicEnabled ? "Instrumental ON" : "Música OFF";
    }
    if (musicBtn) {
      musicBtn.textContent = musicEnabled ? "❚❚ Pausa" : "▶ Play";
      musicBtn.classList.toggle("active-music", musicEnabled);
    }
    if (clickBtn) {
      clickBtn.textContent = clickEnabled ? "Clic ON" : "Clic OFF";
      clickBtn.classList.toggle("active-music", clickEnabled);
    }
    if (pageMusicBtn) {
      pageMusicBtn.textContent = musicEnabled ? "Pausar Instrumental" : "Reproducir Instrumental";
    }
  }

  function restartMusicLoop() {
    if (musicTimer) {
      clearInterval(musicTimer);
      musicTimer = null;
    }
    if (!musicEnabled) return;
    const preset = TRACK_PRESETS[currentTrackId] || TRACK_PRESETS["track-pulse-studio"];
    const stepMs = Math.max(420, Math.round((60 / preset.bpm) * 1000));
    playSoftAmbientStep();
    musicTimer = setInterval(playSoftAmbientStep, stepMs);
  }

  window.cpreToggleAmbientMusic = function() {
    musicEnabled = !musicEnabled;
    if (musicEnabled) {
      ensureAudioContext();
      restartMusicLoop();
    } else if (musicTimer) {
      clearInterval(musicTimer);
      musicTimer = null;
    }
    syncAudioUI();
  };

  window.cpreToggleClickSound = function() {
    clickEnabled = !clickEnabled;
    if (clickEnabled) {
      window.cprePlayClickTone("confirm");
    }
    syncAudioUI();
  };

  window.cprePreviewTrack = function(trackId) {
    if (TRACK_PRESETS[trackId]) {
      currentTrackId = trackId;
    }
    musicEnabled = true;
    ensureAudioContext();
    restartMusicLoop();
    syncAudioUI();
  };

  window.cpreOpenWelcomeModal = function() {
    const ov = document.getElementById("cpreWelcomeOverlay");
    if (ov) {
      ov.classList.add("is-open");
    }
  };

  window.cpreDismissWelcome = function(enableAudio) {
    const ov = document.getElementById("cpreWelcomeOverlay");
    if (ov) {
      ov.classList.remove("is-open");
    }
    if (enableAudio) {
      clickEnabled = true;
      musicEnabled = true;
      ensureAudioContext();
      restartMusicLoop();
      window.cprePlayClickTone("confirm");
      syncAudioUI();
    } else {
      window.cprePlayClickTone("tap");
    }
    try {
      sessionStorage.setItem("cpre_welcome_seen", "1");
    } catch (e) {}
  };

  window.cpreBoostRotorSpeed = function() {
    document.querySelectorAll(".rotor-sample").forEach(function(el) {
      el.style.animationDuration = "1.15s";
      setTimeout(function() {
        el.style.animationDuration = "";
      }, 2400);
    });
  };

  document.addEventListener("click", function(ev) {
    const target = ev.target ? ev.target.closest("button, a.btn-primary, a.btn-chip-blue, a.btn-chip-red, a.filter-chip, a.dock-btn") : null;
    if (target && !target.hasAttribute("data-no-click-tone")) {
      window.cprePlayClickTone("tap");
    }
  });

  syncAudioUI();
  if (musicEnabled) {
    restartMusicLoop();
  }

  const isHomeRoute = window.location.pathname === "/home";
  const shouldAutoWelcome = document.body.getAttribute("data-auto-welcome") === "1";
  let alreadySeen = false;
  try {
    alreadySeen = sessionStorage.getItem("cpre_welcome_seen") === "1";
  } catch (e) {}

  if (isHomeRoute && shouldAutoWelcome && !alreadySeen) {
    setTimeout(window.cpreOpenWelcomeModal, 180);
  }
})();
</script>
"""

def _default_stage16_config() -> dict:
    return {
        "click_sound": True,
        "ambient_music": False,
        "track_id": "track-pulse-studio",
        "volume_pct": 22,
        "show_welcome_modal": True,
        "welcome_title": "Bienvenido a C-PRE Marketing",
        "welcome_subtitle": "Espacio interactivo con diseño moderno, ideas al instante y control total de tu flujo.",
    }


def _get_or_init_stage16_config(username: str) -> dict:
    store = APP_STATE.setdefault("stage16_atmosphere", {})
    if username not in store:
        store[username] = _default_stage16_config()
    return store[username]


@app.get("/atmosphere")
def atmosphere_hub():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub", msg="Inicia sesión para ajustar sonidos y bienvenida."))

    cfg = _get_or_init_stage16_config(user["username"])
    return render_template_string(
        STAGE16_HUB_TEMPLATE,
        tracks=AMBIENT_TRACKS,
        stage16_cfg=cfg,
        flash_msg=request.args.get("msg", ""),
        flash_error=request.args.get("err", "0") == "1",
    )


@app.post("/atmosphere/save")
def atmosphere_save():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    track_id = (request.form.get("track_id") or "track-pulse-studio").strip()
    if not any(t["id"] == track_id for t in AMBIENT_TRACKS):
        track_id = "track-pulse-studio"

    try:
        vol = int(request.form.get("volume_pct") or "22")
    except ValueError:
        vol = 22
    vol = max(5, min(60, vol))

    w_title = (request.form.get("welcome_title") or "").strip()[:75]
    w_sub = (request.form.get("welcome_subtitle") or "").strip()[:160]
    if not w_title:
        w_title = "Bienvenido a C-PRE Marketing"
    if not w_sub:
        w_sub = "Espacio interactivo con diseño moderno y control total de tu flujo."

    cfg = _get_or_init_stage16_config(user["username"])
    cfg.update(
        {
            "track_id": track_id,
            "volume_pct": vol,
            "welcome_title": w_title,
            "welcome_subtitle": w_sub,
            "click_sound": bool(request.form.get("click_sound")),
            "ambient_music": bool(request.form.get("ambient_music")),
            "show_welcome_modal": bool(request.form.get("show_welcome_modal")),
        }
    )

    return redirect(url_for("atmosphere_hub", msg="Configuración de bienvenida, giros y sonido guardada."))
WORKSPACE_VIEWS = [
    {
        "id": "sprint-board",
        "label": "Tablero de Sprint",
        "badge": "FLUJO ACTIVO",
        "summary": "Vista ordenada de tareas, entregas y prioridades con estados claros sin ruido visual.",
    },
    {
        "id": "client-briefs",
        "label": "Briefs y Entregas",
        "badge": "PROPUESTAS",
        "summary": "Estructura alcances, fechas de cierre y entregables listos para revisión o publicación.",
    },
    {
        "id": "milestones-feed",
        "label": "Hitos y Avances",
        "badge": "SEGUIMIENTO",
        "summary": "Registra hitos completados, bloqueos resueltos y próximos pasos con trazo limpio.",
    },
]

WORKSPACE_PRIORITIES = ["Alta", "Media", "Baja"]

WORKSPACE_STYLES = """
<style>
  .upwork-stage-banner {
    background: linear-gradient(145deg, #070B14 0%, #0F172A 52%, #132A4A 100%);
    color: #FFFFFF;
    border-radius: 24px;
    padding: 20px;
    border: 1px solid rgba(56, 189, 248, 0.24);
    box-shadow: 0 20px 44px rgba(2, 6, 23, 0.34);
    position: relative;
    overflow: hidden;
  }

  .upwork-stage-banner::after {
    content: "";
    position: absolute;
    width: 148px;
    height: 148px;
    right: -36px;
    top: -36px;
    border-radius: 50%;
    border: 2px dashed rgba(56, 189, 248, 0.32);
    animation: cpreSpinCW 14s linear infinite;
    pointer-events: none;
  }

  .upwork-stage-banner h1,
  .upwork-stage-banner h2 {
    color: #FFFFFF;
  }

  .upwork-stage-banner p {
    color: #CBD5E1;
  }

  .upwork-kpi-strip {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 9px;
    margin-top: 14px;
  }

  .upwork-kpi-box {
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 15px;
    padding: 11px 10px;
    text-align: center;
    backdrop-filter: blur(8px);
    transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1), border-color 0.22s ease;
  }

  .upwork-kpi-box:hover,
  .upwork-kpi-box:active {
    transform: translateY(-2px);
    border-color: rgba(56, 189, 248, 0.5);
  }

  .upwork-kpi-val {
    font-size: 1.22rem;
    font-weight: 900;
    color: #FFFFFF;
  }

  .upwork-kpi-lbl {
    font-size: 0.7rem;
    font-weight: 700;
    color: #93C5FD;
    text-transform: uppercase;
    margin-top: 2px;
  }

  .ws-view-tabs {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 8px;
    margin-top: 10px;
  }

  .ws-view-btn {
    border: 1.5px solid var(--border-soft);
    background: #F8FAFC;
    color: var(--text-main);
    border-radius: 14px;
    padding: 10px 8px;
    font-size: 0.76rem;
    font-weight: 800;
    text-align: center;
    cursor: pointer;
    transition: all 0.2s cubic-bezier(0.22, 1, 0.36, 1);
  }

  .ws-view-btn.active {
    background: rgba(0, 82, 204, 0.11);
    border-color: var(--accent-blue);
    color: var(--accent-blue);
    box-shadow: 0 6px 16px rgba(0, 82, 204, 0.14);
  }

  .ws-task-card {
    background: #FFFFFF;
    border: 1px solid var(--border-soft);
    border-radius: 19px;
    padding: 16px;
    box-shadow: 0 10px 24px rgba(15, 23, 42, 0.06);
    transition: transform 0.24s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.24s ease;
    animation: wsCardEnter 0.32s cubic-bezier(0.22, 1, 0.36, 1);
  }

  .ws-task-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 14px 28px rgba(15, 23, 42, 0.1);
  }

  .ws-task-card.done-card {
    border-left: 4px solid #10B981;
    background: #F9FAFB;
  }

  .ws-task-card.open-card {
    border-left: 4px solid var(--accent-blue);
  }

  @keyframes wsCardEnter {
    from {
      opacity: 0;
      transform: translateY(10px) scale(0.99);
    }
    to {
      opacity: 1;
      transform: translateY(0) scale(1);
    }
  }

  .ws-task-header {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 10px;
  }

  .ws-task-title {
    font-size: 0.98rem;
    font-weight: 900;
    color: var(--text-main);
    line-height: 1.3;
  }

  .ws-prio-pill {
    font-size: 0.7rem;
    font-weight: 800;
    padding: 4px 9px;
    border-radius: 999px;
    white-space: nowrap;
  }

  .prio-alta {
    background: rgba(217, 45, 32, 0.12);
    color: var(--accent-red);
  }

  .prio-media {
    background: rgba(0, 82, 204, 0.12);
    color: var(--accent-blue);
  }

  .prio-baja {
    background: #E5E7EB;
    color: #374151;
  }

  .ws-checklist-box {
    margin-top: 10px;
    padding: 10px 12px;
    border-radius: 13px;
    background: #F8FAFC;
    border: 1px dashed rgba(15, 23, 42, 0.16);
    font-size: 0.8rem;
    color: var(--text-muted);
    line-height: 1.45;
  }

  .ws-drawer-backdrop {
    position: fixed;
    inset: 0;
    background: rgba(2, 6, 23, 0.56);
    backdrop-filter: blur(4px);
    z-index: 980;
    opacity: 0;
    pointer-events: none;
    transition: opacity 0.25s ease;
  }

  .ws-drawer-backdrop.open {
    opacity: 1;
    pointer-events: auto;
  }

  .ws-slide-drawer {
    position: fixed;
    left: 0;
    right: 0;
    bottom: 0;
    max-height: 82vh;
    overflow-y: auto;
    background: #FFFFFF;
    border-radius: 24px 24px 0 0;
    padding: 20px 18px 92px;
    z-index: 990;
    box-shadow: 0 -18px 48px rgba(2, 6, 23, 0.35);
    transform: translateY(102%);
    transition: transform 0.32s cubic-bezier(0.22, 1, 0.36, 1);
  }

  .ws-slide-drawer.open {
    transform: translateY(0);
  }

  .ws-drawer-handle {
    width: 44px;
    height: 5px;
    border-radius: 999px;
    background: #CBD5E1;
    margin: 0 auto 14px;
  }

  .ws-route-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
    margin-top: 10px;
  }

  .ws-quick-link {
    text-decoration: none;
    background: #F8FAFC;
    border: 1px solid var(--border-soft);
    border-radius: 14px;
    padding: 11px;
    color: var(--text-main);
    transition: transform 0.2s ease, border-color 0.2s ease;
  }

  .ws-quick-link:hover {
    transform: translateY(-2px);
    border-color: var(--accent-blue);
  }
</style>
"""

WORKSPACE_HUB_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>Workspace Pro | C-PRE Marketing</title>
  """ + BASE_STYLES + AUTH_STYLES + HOME_STYLES + NEWS_STYLES + CAMPAIGN_STYLES + STAGE16_STYLES + WORKSPACE_STYLES + """
</head>
<body data-sound-enabled="{{ '1' if stage16_cfg.click_sound else '0' }}"
      data-music-enabled="{{ '1' if stage16_cfg.ambient_music else '0' }}"
      data-track-id="{{ stage16_cfg.track_id }}"
      data-volume="{{ stage16_cfg.volume_pct }}">
  <div class="spark yellow"></div>
  <div class="spark blue"></div>
  <div class="spark red"></div>

  <header class="top-header">
    <div class="brand-title">C-PRE <span>MARKETING</span></div>
    <form class="search-box" action="/search" method="get">
      <input type="search" name="q" placeholder="Buscar..." aria-label="Buscar">
    </form>
  </header>

  <main class="main-stage">
    <section class="upwork-stage-banner">
      <div class="badge-row">
        <span class="pill-blue">ETAPA 17 · WORKSPACE PRO</span>
        <span class="pill-red">FLUJO Y MICROINTERACCIONES</span>
      </div>
      <h1>Workspace y Entregas Pro</h1>
      <p>
        Gestiona entregables, briefs y sprints con tarjetas limpias, transiciones suaves y cajón rápido de inspección.
      </p>

      <div class="upwork-kpi-strip">
        <div class="upwork-kpi-box">
          <div class="upwork-kpi-val">{{ open_count }}</div>
          <div class="upwork-kpi-lbl">En curso</div>
        </div>
        <div class="upwork-kpi-box">
          <div class="upwork-kpi-val">{{ done_count }}</div>
          <div class="upwork-kpi-lbl">Entregados</div>
        </div>
        <div class="upwork-kpi-box">
          <div class="upwork-kpi-val">{{ completion_pct }}%</div>
          <div class="upwork-kpi-lbl">Avance</div>
        </div>
      </div>

      <div class="welcome-cta-row">
        <button type="button" class="btn-chip-blue" onclick="cpreOpenWsDrawer(); cprePlayClickTone('confirm');">
          Abrir Cajón Rápido
        </button>
        <a href="/studio-layers" class="btn-chip-red">Ir a Capas (Etapa 18) →</a>
      </div>
    </section>

    {% if flash_msg %}
      <div class="flash-banner {{ 'flash-err' if flash_error else 'flash-ok' }}">
        {{ flash_msg }}
      </div>
    {% endif %}

    <section class="floating-panel">
      <h2>Modos de vista del workspace</h2>
      <div class="ws-view-tabs">
        {% for vw in views %}
          <button type="button"
                  class="ws-view-btn {{ 'active' if active_view == vw.id else '' }}"
                  data-ws-view="{{ vw.id }}"
                  onclick="cpreSelectWsView('{{ vw.id }}')">
            {{ vw.label }}
          </button>
        {% endfor %}
      </div>
      <p id="wsViewDesc" style="margin-top:10px; font-size:0.83rem;">
        {{ current_view_obj.summary }}
      </p>
    </section>

    <section class="floating-panel">
      <h2>Nuevo entregable o tarea</h2>
      <form class="form-stack" action="/workspace/create" method="post" style="margin-top:10px;">
        <input class="input-field" type="text" name="title" maxlength="95" placeholder="Título del entregable (ej. Guion y portada de lanzamiento)" required>

        <select class="select-field" name="view_mode">
          {% for vw in views %}
            <option value="{{ vw.id }}" {{ 'selected' if active_view == vw.id else '' }}>Vista: {{ vw.label }}</option>
          {% endfor %}
        </select>

        <select class="select-field" name="priority">
          {% for pr in priorities %}
            <option value="{{ pr }}">Prioridad: {{ pr }}</option>
          {% endfor %}
        </select>

        <input class="input-field" type="text" name="deliverable_tag" maxlength="45" value="Pieza + Copy" placeholder="Entregable (ej. Reel 9:16, Propuesta, Carrusel)" required>

        <textarea class="textarea-field" name="scope_notes" maxlength="320" placeholder="Alcance, criterios de entrega o checklist de revisión..." required></textarea>

        <button type="submit" class="btn-primary" style="margin-top:4px;">Añadir al workspace</button>
      </form>
    </section>

    <div class="filter-chips">
      {% for st in status_filters %}
        <a href="/workspace?status={{ st }}&view={{ active_view }}"
           class="filter-chip {{ 'active' if active_status == st else '' }}">{{ st }}</a>
      {% endfor %}
    </div>

    {% for item in tasks %}
      <article class="ws-task-card {{ 'done-card' if item.is_done else 'open-card' }}">
        <div class="ws-task-header">
          <span class="ws-task-title">{{ item.title }}</span>
          <span class="ws-prio-pill prio-{{ item.priority|lower }}">Prioridad {{ item.priority }}</span>
        </div>

        <div class="badge-row" style="margin-top:8px;">
          <span class="pill-blue">{{ item.deliverable_tag }}</span>
          <span class="pill-red">{{ 'ENTREGADO' if item.is_done else 'ACTIVO' }}</span>
        </div>

        <div class="ws-checklist-box">{{ item.scope_notes }}</div>

        <div class="progress-track">
          <div class="progress-fill" style="width: {{ 100 if item.is_done else 45 }}%;"></div>
        </div>

        <div class="news-actions">
          <form action="/workspace/toggle/{{ item.id }}" method="post" style="margin:0;">
            <button type="submit" class="react-btn saved">
              {{ 'Reabrir tarea' if item.is_done else '✓ Marcar entregada' }}
            </button>
          </form>
          <button type="button"
                  class="react-btn"
                  onclick="cpreInspectTask('{{ item.title|e }}', '{{ item.deliverable_tag|e }}', '{{ item.priority|e }}', '{{ item.scope_notes|e }}')">
            Inspeccionar
          </button>
          <form action="/workspace/delete/{{ item.id }}" method="post" style="margin:0;">
            <button type="submit" class="react-btn liked">Eliminar</button>
          </form>
        </div>
      </article>
    {% else %}
      <section class="floating-panel">
        <h2>Sin entregables en este filtro</h2>
        <p>Crea una tarea arriba o cambia el filtro para revisar tu flujo de trabajo.</p>
      </section>
    {% endfor %}

    <section class="floating-panel">
      <h2>Accesos directos de producción</h2>
      <div class="ws-route-grid">
        <a href="/campaigns" class="ws-quick-link">
          <div class="module-jump-title">Campañas</div>
          <div class="module-jump-meta">Metas y canales</div>
        </a>
        <a href="/calendar" class="ws-quick-link">
          <div class="module-jump-title">Calendario</div>
          <div class="module-jump-meta">Turnos semanales</div>
        </a>
        <a href="/studio-layers" class="ws-quick-link">
          <div class="module-jump-title">Capas (Etapa 18)</div>
          <div class="module-jump-meta">Editor visual rápido</div>
        </a>
        <a href="/doc-editor" class="ws-quick-link">
          <div class="module-jump-title">Redacción (Etapa 19)</div>
          <div class="module-jump-meta">Bloques y guion</div>
        </a>
      </div>
    </section>
  </main>

  <div id="wsDrawerBackdrop" class="ws-drawer-backdrop" onclick="cpreCloseWsDrawer()"></div>
  <aside id="wsSlideDrawer" class="ws-slide-drawer" aria-label="Inspector de entregable">
    <div class="ws-drawer-handle"></div>
    <div class="badge-row">
      <span id="wsDrawerBadge" class="pill-blue">INSPECTOR</span>
      <span id="wsDrawerPrio" class="pill-red">PRIORIDAD</span>
    </div>
    <h2 id="wsDrawerTitle" style="margin-top:6px;">Detalle del entregable</h2>
    <p id="wsDrawerBody" style="margin-top:8px; font-size:0.88rem; line-height:1.5;">
      Selecciona cualquier tarjeta para revisar su alcance y formato.
    </p>
    <div class="welcome-cta-row">
      <a href="/studio" class="btn-chip-blue">Abrir Estudio Visual</a>
      <button type="button" class="btn-chip-red" onclick="cpreCloseWsDrawer()">Cerrar cajón</button>
    </div>
  </aside>

  <nav class="bottom-dock">
    <a href="/home" class="dock-btn"><span>Inicio</span></a>
    <a href="/news" class="dock-btn"><span>Noticias</span></a>
    <a href="/studio" class="dock-btn"><span>Estudio</span></a>
    <a href="/profe-web" class="dock-btn"><span>Profe Web</span></a>
    <a href="/profile" class="dock-btn active"><span>Perfil</span></a>
  </nav>

  """ + STAGE16_RUNTIME_HTML_AND_JS + """

  <script>
  (function() {
    const VIEW_INFO = {
      {% for vw in views %}
      "{{ vw.id }}": "{{ vw.summary|e }}"{{ ',' if not loop.last else '' }}
      {% endfor %}
    };

    window.cpreSelectWsView = function(viewId) {
      const desc = document.getElementById("wsViewDesc");
      if (desc && VIEW_INFO[viewId]) {
        desc.textContent = VIEW_INFO[viewId];
      }
      document.querySelectorAll(".ws-view-btn").forEach(function(btn) {
        btn.classList.toggle("active", btn.getAttribute("data-ws-view") === viewId);
      });
    };

    window.cpreOpenWsDrawer = function() {
      const bd = document.getElementById("wsDrawerBackdrop");
      const dr = document.getElementById("wsSlideDrawer");
      if (bd) bd.classList.add("open");
      if (dr) dr.classList.add("open");
    };

    window.cpreCloseWsDrawer = function() {
      const bd = document.getElementById("wsDrawerBackdrop");
      const dr = document.getElementById("wsSlideDrawer");
      if (bd) bd.classList.remove("open");
      if (dr) dr.classList.remove("open");
    };

    window.cpreInspectTask = function(title, tag, prio, notes) {
      const tEl = document.getElementById("wsDrawerTitle");
      const bEl = document.getElementById("wsDrawerBadge");
      const pEl = document.getElementById("wsDrawerPrio");
      const bodyEl = document.getElementById("wsDrawerBody");
      if (tEl) tEl.textContent = title;
      if (bEl) bEl.textContent = tag || "ENTREGABLE";
      if (pEl) pEl.textContent = "PRIORIDAD " + (prio || "MEDIA").toUpperCase();
      if (bodyEl) bodyEl.textContent = notes;
      window.cpreOpenWsDrawer();
    };
  })();
  </script>
</body>
</html>
"""


def _seed_user_workspace_tasks(username: str) -> list:
    store = APP_STATE.setdefault("workspace_tasks", {})
    if username not in store:
        now_iso = datetime.now(timezone.utc).isoformat()
        store[username] = [
            {
                "id": "ws-init-1",
                "title": "Definir gancho de apertura y portada de lanzamiento",
                "view_mode": "sprint-board",
                "priority": "Alta",
                "deliverable_tag": "Video Corto 9:16",
                "scope_notes": "Validar frase de los primeros 2 segundos, contraste tipográfico y cierre directo.",
                "is_done": False,
                "created_at": now_iso,
            },
            {
                "id": "ws-init-2",
                "title": "Armar secuencia de 4 piezas semanales en agenda",
                "view_mode": "client-briefs",
                "priority": "Media",
                "deliverable_tag": "Plan Editorial",
                "scope_notes": "Cubrir apertura de alcance, demostración práctica, prueba visual y llamado a la acción.",
                "is_done": True,
                "created_at": now_iso,
            },
            {
                "id": "ws-init-3",
                "title": "Revisar métricas de retención y ajustar próximo lote",
                "view_mode": "milestones-feed",
                "priority": "Baja",
                "deliverable_tag": "Revisión Métrica",
                "scope_notes": "Comparar guardados y respuestas para repetir el formato con mayor tracción.",
                "is_done": False,
                "created_at": now_iso,
            },
        ]
    return store[username]


@app.get("/workspace")
def workspace_hub():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub", msg="Inicia sesión para entrar al Workspace Pro."))

    username = user["username"]
    all_tasks = _seed_user_workspace_tasks(username)

    active_view = (request.args.get("view") or WORKSPACE_VIEWS[0]["id"]).strip()
    current_view_obj = next((v for v in WORKSPACE_VIEWS if v["id"] == active_view), WORKSPACE_VIEWS[0])
    active_view = current_view_obj["id"]

    status_filters = ["Todos", "Activos", "Entregados"]
    active_status = (request.args.get("status") or "Todos").strip()
    if active_status not in status_filters:
        active_status = "Todos"

    if active_status == "Activos":
        filtered = [t for t in all_tasks if not t.get("is_done")]
    elif active_status == "Entregados":
        filtered = [t for t in all_tasks if t.get("is_done")]
    else:
        filtered = all_tasks

    done_count = sum(1 for t in all_tasks if t.get("is_done"))
    open_count = len(all_tasks) - done_count
    completion_pct = int(round((done_count / len(all_tasks)) * 100)) if all_tasks else 0
    stage16_cfg = _get_or_init_stage16_config(username) if "_get_or_init_stage16_config" in globals() else _default_stage16_config()

    return render_template_string(
        WORKSPACE_HUB_TEMPLATE,
        views=WORKSPACE_VIEWS,
        active_view=active_view,
        current_view_obj=current_view_obj,
        priorities=WORKSPACE_PRIORITIES,
        status_filters=status_filters,
        active_status=active_status,
        tasks=filtered,
        open_count=open_count,
        done_count=done_count,
        completion_pct=completion_pct,
        stage16_cfg=stage16_cfg,
        flash_msg=request.args.get("msg", ""),
        flash_error=request.args.get("err", "0") == "1",
    )


@app.post("/workspace/create")
def workspace_create():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    title = (request.form.get("title") or "").strip()
    view_mode = (request.form.get("view_mode") or WORKSPACE_VIEWS[0]["id"]).strip()
    if not any(v["id"] == view_mode for v in WORKSPACE_VIEWS):
        view_mode = WORKSPACE_VIEWS[0]["id"]

    priority = (request.form.get("priority") or "Media").strip()
    if priority not in WORKSPACE_PRIORITIES:
        priority = "Media"

    deliverable_tag = (request.form.get("deliverable_tag") or "Pieza + Copy").strip()[:45]
    scope_notes = (request.form.get("scope_notes") or "").strip()[:320]

    if len(title) < 3 or len(scope_notes) < 5:
        return redirect(url_for("workspace_hub", view=view_mode, msg="Completa un título y un alcance claro para el entregable.", err=1))

    tasks_list = _seed_user_workspace_tasks(user["username"])
    new_task = {
        "id": f"ws-{int(datetime.now(timezone.utc).timestamp() * 1000)}",
        "title": title[:95],
        "view_mode": view_mode,
        "priority": priority,
        "deliverable_tag": deliverable_tag or "Pieza + Copy",
        "scope_notes": scope_notes,
        "is_done": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    tasks_list.insert(0, new_task)
    APP_STATE["workspace_tasks"][user["username"]] = tasks_list[:40]

    return redirect(url_for("workspace_hub", view=view_mode, msg="Entregable añadido al workspace."))


@app.post("/workspace/toggle/<task_id>")
def workspace_toggle(task_id: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    tasks_list = _seed_user_workspace_tasks(user["username"])
    for t in tasks_list:
        if t["id"] == task_id:
            t["is_done"] = not bool(t.get("is_done"))
            break

    return redirect(url_for("workspace_hub", msg="Estado del entregable actualizado."))


@app.post("/workspace/delete/<task_id>")
def workspace_delete(task_id: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    tasks_list = _seed_user_workspace_tasks(user["username"])
    APP_STATE["workspace_tasks"][user["username"]] = [t for t in tasks_list if t["id"] != task_id]
    return redirect(url_for("workspace_hub", msg="Entregable eliminado del workspace."))
CAPCUT_ASPECT_RATIOS = [
    {
        "id": "ratio-9-16",
        "label": "9:16 Vertical",
        "tag": "Reels / TikTok / Shorts",
        "box_w": 154,
        "box_h": 258,
        "safe_zone_label": "Zona segura superior e inferior para textos y subtítulos",
    },
    {
        "id": "ratio-1-1",
        "label": "1:1 Cuadrado",
        "tag": "Feed / Carrusel",
        "box_w": 216,
        "box_h": 216,
        "safe_zone_label": "Margen equilibrado centrado para piezas de feed",
    },
    {
        "id": "ratio-16-9",
        "label": "16:9 Horizontal",
        "tag": "YouTube / Portada",
        "box_w": 268,
        "box_h": 156,
        "safe_zone_label": "Encuadre panorámico con foco principal lateral",
    },
]

CAPCUT_FILTER_PRESETS = [
    {
        "id": "flt-clean-studio",
        "name": "Limpio Estudio",
        "css_filter": "contrast(1.04) saturate(1.08) brightness(1.02)",
        "accent": "#38BDF8",
    },
    {
        "id": "flt-high-punch",
        "name": "Contraste Punch",
        "css_filter": "contrast(1.18) saturate(1.22) brightness(1.03)",
        "accent": "#FACC15",
    },
    {
        "id": "flt-cinema-cool",
        "name": "Cobalto Pro",
        "css_filter": "contrast(1.10) saturate(0.95) hue-rotate(-8deg) brightness(0.98)",
        "accent": "#0052CC",
    },
    {
        "id": "flt-crimson-cut",
        "name": "Corte Carmesí",
        "css_filter": "contrast(1.14) saturate(1.26) brightness(1.01)",
        "accent": "#EF4444",
    },
]

CAPCUT_LAYER_TYPES = [
    {"id": "hook-text", "label": "Capa Gancho", "default_text": "Abre fuerte en 2 segundos"},
    {"id": "sub-caption", "label": "Capa Subtítulo", "default_text": "Idea clara, ritmo directo y sin relleno"},
    {"id": "badge-tag", "label": "Capa Etiqueta", "default_text": "C-PRE · EDICIÓN PRO"},
    {"id": "cta-end", "label": "Capa Cierre", "default_text": "Guarda y pruébalo hoy"},
]

CAPCUT_STYLES = """
<style>
  .capcut-hero-banner {
    background: linear-gradient(150deg, #060913 0%, #0F172A 54%, #1E1B4B 100%);
    color: #FFFFFF;
    border-radius: 24px;
    padding: 20px;
    border: 1px solid rgba(129, 140, 248, 0.28);
    box-shadow: 0 20px 46px rgba(2, 6, 23, 0.36);
    position: relative;
    overflow: hidden;
  }

  .capcut-hero-banner h1,
  .capcut-hero-banner h2 {
    color: #FFFFFF;
  }

  .capcut-hero-banner p {
    color: #CBD5E1;
  }

  .capcut-monitor-shell {
    margin-top: 12px;
    background: #070B14;
    border-radius: 20px;
    padding: 16px 12px;
    border: 1px solid rgba(255, 255, 255, 0.14);
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 10px;
  }

  .capcut-canvas-frame {
    position: relative;
    width: 154px;
    height: 258px;
    border-radius: 18px;
    background: linear-gradient(145deg, #0052CC 0%, #111827 55%, #D92D20 100%);
    border: 2px solid rgba(255, 255, 255, 0.28);
    box-shadow: 0 18px 36px rgba(0, 0, 0, 0.55);
    overflow: hidden;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 12px;
    transition: width 0.28s cubic-bezier(0.22, 1, 0.36, 1),
                height 0.28s cubic-bezier(0.22, 1, 0.36, 1),
                filter 0.25s ease;
  }

  .capcut-rotor-corner {
    position: absolute;
    right: -18px;
    top: -18px;
    width: 64px;
    height: 64px;
    border-radius: 50%;
    border: 2px dashed rgba(250, 204, 21, 0.65);
    animation: cpreSpinCW 7s linear infinite;
    pointer-events: none;
  }

  .capcut-preview-badge {
    align-self: flex-start;
    background: rgba(9, 13, 22, 0.78);
    color: #FACC15;
    border: 1px solid rgba(250, 204, 21, 0.45);
    border-radius: 999px;
    padding: 3px 9px;
    font-size: 0.65rem;
    font-weight: 800;
    letter-spacing: 0.4px;
    z-index: 2;
  }

  .capcut-preview-headline {
    color: #FFFFFF;
    font-size: 0.92rem;
    font-weight: 900;
    line-height: 1.22;
    text-shadow: 0 2px 10px rgba(0, 0, 0, 0.75);
    z-index: 2;
    text-align: center;
  }

  .capcut-preview-cta {
    align-self: center;
    background: #FFFFFF;
    color: #0B1120;
    border-radius: 999px;
    padding: 4px 10px;
    font-size: 0.68rem;
    font-weight: 900;
    z-index: 2;
    box-shadow: 0 6px 16px rgba(0, 0, 0, 0.35);
  }

  .capcut-transport-row {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 8px;
    width: 100%;
    margin-top: 4px;
  }

  .capcut-transport-btn {
    border: 1px solid rgba(255, 255, 255, 0.16);
    background: rgba(255, 255, 255, 0.08);
    color: #FFFFFF;
    border-radius: 12px;
    padding: 8px 6px;
    font-size: 0.74rem;
    font-weight: 800;
    cursor: pointer;
    transition: all 0.2s ease;
  }

  .capcut-transport-btn.active {
    background: #0052CC;
    border-color: #60A5FA;
    color: #FFFFFF;
  }

  .ratio-pills-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 8px;
    margin-top: 10px;
  }

  .ratio-choice-btn {
    border: 1.5px solid var(--border-soft);
    background: #F8FAFC;
    color: var(--text-main);
    border-radius: 13px;
    padding: 9px 7px;
    font-size: 0.74rem;
    font-weight: 800;
    text-align: center;
    cursor: pointer;
    transition: all 0.2s ease;
  }

  .ratio-choice-btn.active {
    border-color: var(--accent-blue);
    background: rgba(0, 82, 204, 0.1);
    color: var(--accent-blue);
  }

  .filter-swatches-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
    margin-top: 10px;
  }

  .filter-swatch-btn {
    border: 1.5px solid var(--border-soft);
    background: #FFFFFF;
    color: var(--text-main);
    border-radius: 13px;
    padding: 9px 10px;
    font-size: 0.78rem;
    font-weight: 800;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    cursor: pointer;
    transition: all 0.2s ease;
  }

  .filter-swatch-btn.active {
    border-color: var(--accent-red);
    background: rgba(217, 45, 32, 0.06);
  }

  .swatch-dot {
    width: 14px;
    height: 14px;
    border-radius: 50%;
    flex-shrink: 0;
  }

  .timeline-stack {
    display: flex;
    flex-direction: column;
    gap: 9px;
    margin-top: 12px;
  }

  .timeline-track-card {
    background: #F8FAFC;
    border: 1px solid var(--border-soft);
    border-left: 4px solid var(--accent-blue);
    border-radius: 15px;
    padding: 12px;
    transition: transform 0.2s ease, opacity 0.2s ease;
  }

  .timeline-track-card.muted-track {
    opacity: 0.56;
    border-left-color: #94A3B8;
  }

  .timeline-track-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    flex-wrap: wrap;
  }

  .timeline-track-title {
    font-size: 0.9rem;
    font-weight: 900;
    color: var(--text-main);
  }

  .timeline-bar-track {
    width: 100%;
    height: 10px;
    border-radius: 999px;
    background: #E2E8F0;
    margin-top: 8px;
    overflow: hidden;
    position: relative;
  }

  .timeline-bar-fill {
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, #0052CC 0%, #38BDF8 60%, #EF4444 100%);
    transition: width 0.25s ease;
  }

  .capcut-slider-block {
    margin-top: 10px;
    background: #F8FAFC;
    border: 1px solid var(--border-soft);
    border-radius: 14px;
    padding: 11px 12px;
  }

  .capcut-slider-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 0.8rem;
    font-weight: 800;
    color: var(--text-main);
    margin-bottom: 6px;
  }

  .capcut-range-input {
    width: 100%;
    accent-color: var(--accent-blue);
    cursor: pointer;
  }
</style>
"""

CAPCUT_LAYERS_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>Capas y Vista Previa | C-PRE Marketing</title>
  """ + BASE_STYLES + AUTH_STYLES + HOME_STYLES + NEWS_STYLES + CAMPAIGN_STYLES + STAGE16_STYLES + WORKSPACE_STYLES + CAPCUT_STYLES + """
</head>
<body data-sound-enabled="{{ '1' if stage16_cfg.click_sound else '0' }}"
      data-music-enabled="{{ '1' if stage16_cfg.ambient_music else '0' }}"
      data-track-id="{{ stage16_cfg.track_id }}"
      data-volume="{{ stage16_cfg.volume_pct }}">
  <div class="spark yellow"></div>
  <div class="spark blue"></div>
  <div class="spark red"></div>

  <header class="top-header">
    <div class="brand-title">C-PRE <span>MARKETING</span></div>
    <form class="search-box" action="/search" method="get">
      <input type="search" name="q" placeholder="Buscar..." aria-label="Buscar">
    </form>
  </header>

  <main class="main-stage">
    <section class="capcut-hero-banner">
      <div class="badge-row">
        <span class="pill-blue">ETAPA 18 · CAPAS Y MONTAJE</span>
        <span class="pill-red">ESTILO EDITOR RÁPIDO</span>
      </div>
      <h1>Editor de Capas y Formatos</h1>
      <p>
        Ajusta relación de aspecto, aplica filtros visuales en vivo, controla el cabezal de reproducción y organiza tus capas de texto y cierre.
      </p>

      <div class="capcut-monitor-shell">
        <div id="capcutLiveCanvas"
             class="capcut-canvas-frame"
             style="width: {{ active_ratio.box_w }}px; height: {{ active_ratio.box_h }}px; filter: {{ active_filter.css_filter }};">
          <div class="capcut-rotor-corner"></div>
          <span id="capcutCanvasBadge" class="capcut-preview-badge">{{ active_ratio.label }} · <span id="capcutTimeReadout">00:0{{ (editor_state.playhead_pct // 10) }}</span></span>
          <div id="capcutCanvasHeadline" class="capcut-preview-headline">
            {{ layers[0].text_content if layers else 'Gancho directo de apertura' }}
          </div>
          <div id="capcutCanvasCta" class="capcut-preview-cta">
            {{ layers[-1].text_content if layers|length > 1 else 'Guarda y prueba hoy' }}
          </div>
        </div>

        <div style="font-size:0.74rem; color:#93C5FD; font-weight:700; text-align:center;">
          {{ active_ratio.safe_zone_label }}
        </div>

        <div class="capcut-transport-row">
          <button type="button" id="capcutPlayBtn" class="capcut-transport-btn" onclick="cpreTogglePlayhead()">
            ▶ Reproducir
          </button>
          <button type="button" class="capcut-transport-btn" onclick="cpreStepPlayhead(-10)">
            ◀ -1.0s
          </button>
          <button type="button" class="capcut-transport-btn" onclick="cpreStepPlayhead(10)">
            +1.0s ▶
          </button>
        </div>

        <div class="capcut-slider-block" style="width:100%; background:rgba(255,255,255,0.06); border-color:rgba(255,255,255,0.14);">
          <div class="capcut-slider-head" style="color:#E2E8F0;">
            <span>Cabezal de línea de tiempo</span>
            <span id="capcutPlayheadPctLabel">{{ editor_state.playhead_pct }}%</span>
          </div>
          <input id="capcutPlayheadRange"
                 type="range"
                 min="0"
                 max="100"
                 value="{{ editor_state.playhead_pct }}"
                 class="capcut-range-input"
                 oninput="cpreSyncPlayheadSlider(this.value)">
        </div>
      </div>

      <div class="welcome-cta-row">
        <a href="/doc-editor" class="btn-chip-blue">Ir a Redacción (Etapa 19) →</a>
        <a href="/workspace" class="btn-chip-red">Volver a Workspace</a>
      </div>
    </section>

    {% if flash_msg %}
      <div class="flash-banner {{ 'flash-err' if flash_error else 'flash-ok' }}">
        {{ flash_msg }}
      </div>
    {% endif %}

    <section class="floating-panel">
      <h2>Formato de lienzo y color</h2>
      <div class="ratio-pills-grid">
        {% for r in aspect_ratios %}
          <button type="button"
                  class="ratio-choice-btn {{ 'active' if editor_state.aspect_id == r.id else '' }}"
                  onclick="cpreApplyRatioPreview('{{ r.id }}', {{ r.box_w }}, {{ r.box_h }}, '{{ r.label|e }}')">
            {{ r.label }}
          </button>
        {% endfor %}
      </div>

      <div class="filter-swatches-grid">
        {% for flt in filter_presets %}
          <button type="button"
                  class="filter-swatch-btn {{ 'active' if editor_state.filter_id == flt.id else '' }}"
                  onclick="cpreApplyFilterPreview('{{ flt.id }}', '{{ flt.css_filter|e }}')">
            <span>{{ flt.name }}</span>
            <span class="swatch-dot" style="background: {{ flt.accent }};"></span>
          </button>
        {% endfor %}
      </div>

      <form class="form-stack" action="/studio-layers/config" method="post" style="margin-top:12px;">
        <input id="formAspectId" type="hidden" name="aspect_id" value="{{ editor_state.aspect_id }}">
        <input id="formFilterId" type="hidden" name="filter_id" value="{{ editor_state.filter_id }}">
        <input id="formPlayheadPct" type="hidden" name="playhead_pct" value="{{ editor_state.playhead_pct }}">

        <label style="font-size:0.8rem; font-weight:800; color:var(--text-muted);">Velocidad de reproducción ({{ editor_state.playback_speed }}x)</label>
        <select class="select-field" name="playback_speed">
          <option value="0.5" {{ 'selected' if editor_state.playback_speed == '0.5' else '' }}>Velocidad 0.5x · Lento / Detalle</option>
          <option value="1.0" {{ 'selected' if editor_state.playback_speed == '1.0' else '' }}>Velocidad 1.0x · Estándar</option>
          <option value="1.25" {{ 'selected' if editor_state.playback_speed == '1.25' else '' }}>Velocidad 1.25x · Dinámico</option>
          <option value="1.5" {{ 'selected' if editor_state.playback_speed == '1.5' else '' }}>Velocidad 1.5x · Ritmo rápido</option>
        </select>

        <input class="input-field" type="text" name="project_label" maxlength="75" value="{{ editor_state.project_label }}" placeholder="Nombre del montaje (ej. Reel Gancho 2s)" required>

        <button type="submit" class="btn-primary" style="margin-top:4px;">Guardar ajuste de lienzo y ritmo</button>
      </form>
    </section>

    <section class="floating-panel">
      <h2>Añadir nueva capa a la línea de tiempo</h2>
      <form class="form-stack" action="/studio-layers/add" method="post" style="margin-top:10px;">
        <select id="selectLayerKind" class="select-field" name="layer_kind" onchange="cpreFillLayerDefault()">
          {% for lt in layer_types %}
            <option value="{{ lt.id }}" data-sample="{{ lt.default_text }}">Tipo: {{ lt.label }}</option>
          {% endfor %}
        </select>

        <input id="inputLayerText" class="input-field" type="text" name="text_content" maxlength="120" placeholder="Texto de la capa (ej. El error que mata tu alcance en 2s)" required>

        <input class="input-field" type="number" name="duration_sec" min="1" max="30" value="4" placeholder="Duración en segundos (1-30)" required>

        <button type="submit" class="btn-secondary-blue">Añadir capa al montaje</button>
      </form>
    </section>

    <section class="floating-panel">
      <div class="badge-row">
        <span class="pill-blue">PILAS DE CAPAS</span>
        <span class="pill-red">{{ layers|length }} CAPA(S) · {{ total_duration_sec }}s</span>
      </div>
      <h2>Línea de tiempo de capas</h2>

      {% for ly in layers %}
        <article class="timeline-track-card {{ 'muted-track' if ly.muted else '' }}">
          <div class="timeline-track-head">
            <span class="timeline-track-title">{{ ly.kind_label }} · {{ ly.duration_sec }}s</span>
            <span class="pill-blue">{{ 'SILENCIADA' if ly.muted else 'ACTIVA' }}</span>
          </div>

          <p style="font-size:0.86rem; color:var(--text-main); font-weight:700; margin-top:5px;">
            “{{ ly.text_content }}”
          </p>

          <div class="timeline-bar-track">
            <div class="timeline-bar-fill" style="width: {{ ly.bar_pct }}%;"></div>
          </div>

          <div class="news-actions">
            <form action="/studio-layers/mute/{{ ly.id }}" method="post" style="margin:0;">
              <button type="submit" class="react-btn">
                {{ 'Activar capa' if ly.muted else 'Ocultar / Silenciar' }}
              </button>
            </form>
            <form action="/studio-layers/move-up/{{ ly.id }}" method="post" style="margin:0;">
              <button type="submit" class="react-btn saved">↑ Subir</button>
            </form>
            <form action="/studio-layers/delete/{{ ly.id }}" method="post" style="margin:0;">
              <button type="submit" class="react-btn liked">Quitar</button>
            </form>
          </div>
        </article>
      {% else %}
        <p style="margin-top:8px;">No hay capas en la línea de tiempo. Añade una arriba para comenzar.</p>
      {% endfor %}
    </section>
  </main>

  <nav class="bottom-dock">
    <a href="/home" class="dock-btn"><span>Inicio</span></a>
    <a href="/news" class="dock-btn"><span>Noticias</span></a>
    <a href="/studio" class="dock-btn active"><span>Estudio</span></a>
    <a href="/profe-web" class="dock-btn"><span>Profe Web</span></a>
    <a href="/profile" class="dock-btn"><span>Perfil</span></a>
  </nav>

  """ + STAGE16_RUNTIME_HTML_AND_JS + """

  <script>
  (function() {
    let playheadVal = parseInt("{{ editor_state.playhead_pct }}", 10) || 0;
    let playInterval = null;

    function refreshPlayheadVisual() {
      playheadVal = Math.max(0, Math.min(100, playheadVal));
      const rangeEl = document.getElementById("capcutPlayheadRange");
      const pctLbl = document.getElementById("capcutPlayheadPctLabel");
      const formHidden = document.getElementById("formPlayheadPct");
      const timeReadout = document.getElementById("capcutTimeReadout");

      if (rangeEl) rangeEl.value = playheadVal;
      if (pctLbl) pctLbl.textContent = playheadVal + "%";
      if (formHidden) formHidden.value = playheadVal;
      if (timeReadout) {
        const tenths = Math.floor((playheadVal / 100) * 99);
        const sec = Math.floor(tenths / 10);
        const dec = tenths % 10;
        timeReadout.textContent = "0" + sec + "." + dec + "s";
      }
    }

    window.cpreSyncPlayheadSlider = function(val) {
      playheadVal = parseInt(val, 10) || 0;
      refreshPlayheadVisual();
    };

    window.cpreStepPlayhead = function(delta) {
      playheadVal = (playheadVal + delta + 101) % 101;
      refreshPlayheadVisual();
    };

    window.cpreTogglePlayhead = function() {
      const btn = document.getElementById("capcutPlayBtn");
      if (playInterval) {
        clearInterval(playInterval);
        playInterval = null;
        if (btn) {
          btn.textContent = "▶ Reproducir";
          btn.classList.remove("active");
        }
        return;
      }
      if (btn) {
        btn.textContent = "❚❚ Pausar";
        btn.classList.add("active");
      }
      playInterval = setInterval(function() {
        playheadVal += 4;
        if (playheadVal > 100) playheadVal = 0;
        refreshPlayheadVisual();
      }, 180);
    };

    window.cpreApplyRatioPreview = function(ratioId, wPx, hPx, label) {
      const frame = document.getElementById("capcutLiveCanvas");
      const hid = document.getElementById("formAspectId");
      if (frame) {
        frame.style.width = wPx + "px";
        frame.style.height = hPx + "px";
      }
      if (hid) hid.value = ratioId;
      document.querySelectorAll(".ratio-choice-btn").forEach(function(b) {
        b.classList.toggle("active", (b.textContent || "").trim() === label);
      });
    };

    window.cpreApplyFilterPreview = function(filterId, cssFilterStr) {
      const frame = document.getElementById("capcutLiveCanvas");
      const hid = document.getElementById("formFilterId");
      if (frame) {
        frame.style.filter = cssFilterStr;
      }
      if (hid) hid.value = filterId;
      const btns = document.querySelectorAll(".filter-swatch-btn");
      btns.forEach(function(b, idx) {
        const ids = ["flt-clean-studio", "flt-high-punch", "flt-cinema-cool", "flt-crimson-cut"];
        b.classList.toggle("active", ids[idx] === filterId);
      });
    };

    window.cpreFillLayerDefault = function() {
      const sel = document.getElementById("selectLayerKind");
      const inp = document.getElementById("inputLayerText");
      if (!sel || !inp) return;
      const opt = sel.options[sel.selectedIndex];
      const sample = opt ? opt.getAttribute("data-sample") : "";
      if (sample && !inp.value.trim()) {
        inp.value = sample;
      }
    };

    refreshPlayheadVisual();
  })();
  </script>
</body>
</html>
"""


def _default_capcut_state() -> dict:
    return {
        "project_label": "Montaje Gancho y Cierre Pro",
        "aspect_id": "ratio-9-16",
        "filter_id": "flt-clean-studio",
        "playback_speed": "1.0",
        "playhead_pct": 24,
        "layers": [
            {
                "id": "ly-1",
                "kind_id": "hook-text",
                "kind_label": "Capa Gancho",
                "text_content": "El error que mata tu alcance en el segundo 2",
                "duration_sec": 3,
                "muted": False,
            },
            {
                "id": "ly-2",
                "kind_id": "sub-caption",
                "kind_label": "Capa Subtítulo",
                "text_content": "Muestra el cambio real rápido y mantén el texto limpio",
                "duration_sec": 6,
                "muted": False,
            },
            {
                "id": "ly-3",
                "kind_id": "cta-end",
                "kind_label": "Capa Cierre",
                "text_content": "Guarda esta estructura y pruébala hoy",
                "duration_sec": 3,
                "muted": False,
            },
        ],
    }


def _get_or_init_capcut_state(username: str) -> dict:
    store = APP_STATE.setdefault("capcut_editor_state", {})
    if username not in store:
        store[username] = _default_capcut_state()
    return store[username]


@app.get("/studio-layers")
def studio_layers_hub():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub", msg="Inicia sesión para usar el Editor de Capas."))

    username = user["username"]
    ed = _get_or_init_capcut_state(username)
    active_ratio = next((r for r in CAPCUT_ASPECT_RATIOS if r["id"] == ed.get("aspect_id")), CAPCUT_ASPECT_RATIOS[0])
    active_filter = next((f for f in CAPCUT_FILTER_PRESETS if f["id"] == ed.get("filter_id")), CAPCUT_FILTER_PRESETS[0])

    raw_layers = ed.get("layers", [])
    total_dur = sum(max(1, int(x.get("duration_sec", 3))) for x in raw_layers) or 1
    enriched_layers = []
    for item in raw_layers:
        cp = dict(item)
        dur = max(1, int(cp.get("duration_sec", 3)))
        cp["duration_sec"] = dur
        cp["bar_pct"] = min(100, max(18, int(round((dur / total_dur) * 100))))
        enriched_layers.append(cp)

    stage16_cfg = _get_or_init_stage16_config(username) if "_get_or_init_stage16_config" in globals() else _default_stage16_config()

    return render_template_string(
        CAPCUT_LAYERS_TEMPLATE,
        editor_state=ed,
        active_ratio=active_ratio,
        active_filter=active_filter,
        aspect_ratios=CAPCUT_ASPECT_RATIOS,
        filter_presets=CAPCUT_FILTER_PRESETS,
        layer_types=CAPCUT_LAYER_TYPES,
        layers=enriched_layers,
        total_duration_sec=sum(max(1, int(x.get("duration_sec", 3))) for x in raw_layers),
        stage16_cfg=stage16_cfg,
        flash_msg=request.args.get("msg", ""),
        flash_error=request.args.get("err", "0") == "1",
    )


@app.post("/studio-layers/config")
def studio_layers_save_config():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    ed = _get_or_init_capcut_state(user["username"])
    aspect_id = (request.form.get("aspect_id") or "ratio-9-16").strip()
    if any(r["id"] == aspect_id for r in CAPCUT_ASPECT_RATIOS):
        ed["aspect_id"] = aspect_id

    filter_id = (request.form.get("filter_id") or "flt-clean-studio").strip()
    if any(f["id"] == filter_id for f in CAPCUT_FILTER_PRESETS):
        ed["filter_id"] = filter_id

    speed = (request.form.get("playback_speed") or "1.0").strip()
    if speed in {"0.5", "1.0", "1.25", "1.5"}:
        ed["playback_speed"] = speed

    try:
        ph = int(request.form.get("playhead_pct") or ed.get("playhead_pct", 0))
    except ValueError:
        ph = 0
    ed["playhead_pct"] = max(0, min(100, ph))

    proj_lbl = (request.form.get("project_label") or "").strip()[:75]
    if proj_lbl:
        ed["project_label"] = proj_lbl

    return redirect(url_for("studio_layers_hub", msg="Configuración de formato, filtro y cabezal guardada."))


@app.post("/studio-layers/add")
def studio_layers_add():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    kind_id = (request.form.get("layer_kind") or "hook-text").strip()
    kind_obj = next((lt for lt in CAPCUT_LAYER_TYPES if lt["id"] == kind_id), CAPCUT_LAYER_TYPES[0])
    txt = (request.form.get("text_content") or "").strip()[:120]
    try:
        dur = int(request.form.get("duration_sec") or "4")
    except ValueError:
        dur = 4
    dur = max(1, min(30, dur))

    if len(txt) < 2:
        return redirect(url_for("studio_layers_hub", msg="Escribe el texto de la capa antes de añadirla.", err=1))

    ed = _get_or_init_capcut_state(user["username"])
    layers = ed.setdefault("layers", [])
    layers.append(
        {
            "id": f"ly-{int(datetime.now(timezone.utc).timestamp() * 1000)}",
            "kind_id": kind_obj["id"],
            "kind_label": kind_obj["label"],
            "text_content": txt,
            "duration_sec": dur,
            "muted": False,
        }
    )
    ed["layers"] = layers[:20]

    return redirect(url_for("studio_layers_hub", msg="Capa añadida a la línea de tiempo."))


@app.post("/studio-layers/mute/<layer_id>")
def studio_layers_mute(layer_id: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    ed = _get_or_init_capcut_state(user["username"])
    for ly in ed.get("layers", []):
        if ly["id"] == layer_id:
            ly["muted"] = not bool(ly.get("muted"))
            break

    return redirect(url_for("studio_layers_hub", msg="Visibilidad de la capa actualizada."))


@app.post("/studio-layers/move-up/<layer_id>")
def studio_layers_move_up(layer_id: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    ed = _get_or_init_capcut_state(user["username"])
    layers = ed.get("layers", [])
    for idx, ly in enumerate(layers):
        if ly["id"] == layer_id and idx > 0:
            layers[idx - 1], layers[idx] = layers[idx], layers[idx - 1]
            break

    return redirect(url_for("studio_layers_hub", msg="Orden de capa actualizado."))


@app.post("/studio-layers/delete/<layer_id>")
def studio_layers_delete(layer_id: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    ed = _get_or_init_capcut_state(user["username"])
    ed["layers"] = [ly for ly in ed.get("layers", []) if ly["id"] != layer_id]
    return redirect(url_for("studio_layers_hub", msg="Capa eliminada de la línea de tiempo."))
DOC_EDITOR_TEMPLATES_PRESET = [
    {
        "id": "doc-script-short",
        "title": "Guion de Video Corto (Gancho + Cuerpo + CTA)",
        "doc_type": "Guion de Video",
        "headline": "Cómo abrir un video con impacto real en los primeros 2 segundos",
        "body": (
            "00:00 - 00:02 (Gancho): Muestra la diferencia visual directa o la pregunta clave que resuelve una duda real.\n"
            "00:02 - 00:14 (Desarrollo): Explica el paso principal con frases cortas, ritmo ágil y un ejemplo concreto.\n"
            "00:14 - 00:20 (Cierre): Resume la idea en una frase y deja un llamado a la acción claro y sencillo."
        ),
    },
    {
        "id": "doc-campaign-brief",
        "title": "Brief Operativo de Lanzamiento",
        "doc_type": "Brief de Campaña",
        "headline": "Plan de ejecución y mensaje central de la campaña",
        "body": (
            "Objetivo principal: aumentar alcance calificado y generar guardados o respuestas directas.\n"
            "Audiencia objetivo: creadores, emprendedores o lectores que buscan soluciones prácticas.\n"
            "Entregables clave: pieza vertical principal, variante corta para historias y texto base de apoyo."
        ),
    },
    {
        "id": "doc-copy-pack",
        "title": "Pack de Copy y Variantes de Título",
        "doc_type": "Copys y Titulares",
        "headline": "3 ángulos de titular para probar en tu próxima publicación",
        "body": (
            "Opción A (Directa): Haz esto antes de publicar para que tu mensaje no pase desapercibido.\n"
            "Opción B (Contraste): La mayoría complica el inicio; así se ve una apertura limpia y clara.\n"
            "Opción C (Reto): Prueba este enfoque hoy y compara cómo responde tu audiencia."
        ),
    },
]

DOC_BLOCK_KINDS = [
    {"id": "heading", "label": "Título de Sección"},
    {"id": "paragraph", "label": "Párrafo de Guion"},
    {"id": "callout", "label": "Nota Clave / Gancho"},
    {"id": "checklist", "label": "Punto de Acción"},
]

DOC_EDITOR_STYLES = """
<style>
  .word-hero-banner {
    background: linear-gradient(150deg, #070B14 0%, #0F172A 54%, #1E3A8A 100%);
    color: #FFFFFF;
    border-radius: 24px;
    padding: 20px;
    border: 1px solid rgba(96, 165, 250, 0.28);
    box-shadow: 0 20px 46px rgba(2, 6, 23, 0.36);
    position: relative;
    overflow: hidden;
  }

  .word-hero-banner h1,
  .word-hero-banner h2 {
    color: #FFFFFF;
  }

  .word-hero-banner p {
    color: #CBD5E1;
  }

  .word-telemetry-strip {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 7px;
    margin-top: 14px;
  }

  .word-telemetry-tile {
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 13px;
    padding: 9px 6px;
    text-align: center;
  }

  .word-telemetry-num {
    font-size: 1.05rem;
    font-weight: 900;
    color: #FFFFFF;
  }

  .word-telemetry-lbl {
    font-size: 0.64rem;
    font-weight: 800;
    color: #93C5FD;
    text-transform: uppercase;
    margin-top: 2px;
  }

  .word-sheet-paper {
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 18px;
    padding: 20px 17px;
    box-shadow: 0 12px 30px rgba(15, 23, 42, 0.08);
    transition: max-width 0.25s ease, padding 0.25s ease, box-shadow 0.25s ease;
  }

  .word-sheet-paper.focus-sheet {
    border-color: var(--accent-blue);
    box-shadow: 0 18px 42px rgba(0, 82, 204, 0.14);
    padding: 24px 20px;
  }

  .word-sheet-title {
    font-size: 1.24rem;
    font-weight: 900;
    color: #0F172A;
    line-height: 1.25;
    padding-bottom: 10px;
    border-bottom: 2px solid #E2E8F0;
    margin-bottom: 12px;
  }

  .word-block-item {
    border-radius: 14px;
    padding: 12px 13px;
    margin-top: 10px;
    border: 1px solid #E2E8F0;
    background: #F8FAFC;
    transition: transform 0.2s ease, border-color 0.2s ease;
  }

  .word-block-item:hover {
    transform: translateY(-1px);
    border-color: #93C5FD;
  }

  .word-block-item.kind-heading {
    background: #EFF6FF;
    border-left: 4px solid #0052CC;
  }

  .word-block-item.kind-callout {
    background: #FEF2F2;
    border-left: 4px solid #D92D20;
  }

  .word-block-item.kind-checklist {
    background: #F0FDF4;
    border-left: 4px solid #10B981;
  }

  .word-block-item.kind-paragraph {
    background: #F8FAFC;
    border-left: 4px solid #334155;
  }

  .word-block-meta {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 5px;
    font-size: 0.7rem;
    font-weight: 800;
    color: #475569;
    text-transform: uppercase;
  }

  .word-block-text {
    font-size: 0.9rem;
    line-height: 1.56;
    color: #0F172A;
    white-space: pre-line;
  }

  .word-toolbar-row {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
    margin-top: 10px;
  }

  .word-tool-btn {
    border: 1.5px solid var(--border-soft);
    background: #F8FAFC;
    color: var(--text-main);
    border-radius: 13px;
    padding: 9px 10px;
    font-size: 0.78rem;
    font-weight: 800;
    cursor: pointer;
    transition: all 0.2s ease;
  }

  .word-tool-btn.active {
    background: rgba(0, 82, 204, 0.11);
    border-color: var(--accent-blue);
    color: var(--accent-blue);
  }

  .word-preset-card {
    background: #F8FAFC;
    border: 1px solid var(--border-soft);
    border-radius: 15px;
    padding: 12px 13px;
    margin-top: 10px;
  }
</style>
"""

DOC_EDITOR_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>Redacción y Guiones | C-PRE Marketing</title>
  """ + BASE_STYLES + AUTH_STYLES + HOME_STYLES + NEWS_STYLES + CAMPAIGN_STYLES + STAGE16_STYLES + WORKSPACE_STYLES + DOC_EDITOR_STYLES + """
</head>
<body data-sound-enabled="{{ '1' if stage16_cfg.click_sound else '0' }}"
      data-music-enabled="{{ '1' if stage16_cfg.ambient_music else '0' }}"
      data-track-id="{{ stage16_cfg.track_id }}"
      data-volume="{{ stage16_cfg.volume_pct }}">
  <div class="spark yellow"></div>
  <div class="spark blue"></div>
  <div class="spark red"></div>

  <header class="top-header">
    <div class="brand-title">C-PRE <span>MARKETING</span></div>
    <form class="search-box" action="/search" method="get">
      <input type="search" name="q" placeholder="Buscar..." aria-label="Buscar">
    </form>
  </header>

  <main class="main-stage">
    <section class="word-hero-banner">
      <div class="badge-row">
        <span class="pill-blue">ETAPA 19 · REDACCIÓN LIMPIA</span>
        <span class="pill-red">ESTILO DOCUMENTO</span>
      </div>
      <h1>Editor de Guiones y Redacción</h1>
      <p>
        Redacta guiones, briefs y copys en una hoja limpia por bloques, con conteo de palabras, tiempo estimado de lectura y modo enfoque.
      </p>

      <div class="word-telemetry-strip">
        <div class="word-telemetry-tile">
          <div id="docWordCountVal" class="word-telemetry-num">{{ word_count }}</div>
          <div class="word-telemetry-lbl">Palabras</div>
        </div>
        <div class="word-telemetry-tile">
          <div id="docCharCountVal" class="word-telemetry-num">{{ char_count }}</div>
          <div class="word-telemetry-lbl">Caracteres</div>
        </div>
        <div class="word-telemetry-tile">
          <div id="docReadSecVal" class="word-telemetry-num">{{ read_seconds }}s</div>
          <div class="word-telemetry-lbl">Lectura est.</div>
        </div>
        <div class="word-telemetry-tile">
          <div class="word-telemetry-num">{{ blocks|length }}</div>
          <div class="word-telemetry-lbl">Bloques</div>
        </div>
      </div>

      <div class="welcome-cta-row">
        <a href="/master-launch" class="btn-chip-blue">Ir a Cierre Maestro (Etapa 20) →</a>
        <a href="/studio-layers" class="btn-chip-red">Volver a Capas</a>
      </div>
    </section>

    {% if flash_msg %}
      <div class="flash-banner {{ 'flash-err' if flash_error else 'flash-ok' }}">
        {{ flash_msg }}
      </div>
    {% endif %}

    <section class="floating-panel">
      <h2>Configuración del documento</h2>
      <div class="word-toolbar-row">
        <button type="button" id="wordFocusBtn" class="word-tool-btn" onclick="cpreToggleDocFocus()">
          Modo Enfoque Hoja
        </button>
        <button type="button" class="word-tool-btn" onclick="cpreCopyDocumentText()">
          Copiar texto completo
        </button>
      </div>

      <form class="form-stack" action="/doc-editor/meta" method="post" style="margin-top:12px;">
        <input class="input-field" type="text" name="doc_title" maxlength="100" value="{{ doc_state.doc_title }}" placeholder="Título del documento o guion" required>
        <input class="input-field" type="text" name="doc_category" maxlength="45" value="{{ doc_state.doc_category }}" placeholder="Tipo (ej. Guion 9:16, Brief, Copy)" required>
        <button type="submit" class="btn-primary" style="margin-top:4px;">Actualizar encabezado del documento</button>
      </form>
    </section>

    <section class="floating-panel">
      <h2>Añadir bloque de redacción</h2>
      <form class="form-stack" action="/doc-editor/block/add" method="post" style="margin-top:10px;">
        <select class="select-field" name="block_kind">
          {% for bk in block_kinds %}
            <option value="{{ bk.id }}">Bloque: {{ bk.label }}</option>
          {% endfor %}
        </select>

        <textarea id="newDocBlockText"
                  class="textarea-field"
                  name="content"
                  maxlength="700"
                  placeholder="Escribe aquí un gancho, párrafo de guion, nota estratégica o punto de checklist..."
                  oninput="cpreRecalcLiveCounts()"
                  required></textarea>

        <button type="submit" class="btn-secondary-blue">Insertar bloque en la hoja</button>
      </form>
    </section>

    <section class="floating-panel">
      <div class="badge-row">
        <span class="pill-blue">{{ doc_state.doc_category }}</span>
        <span class="pill-red">HOJA ACTIVA</span>
      </div>
      <h2>Vista de documento</h2>

      <div id="wordSheetPaper" class="word-sheet-paper">
        <div id="wordSheetHeading" class="word-sheet-title">{{ doc_state.doc_title }}</div>

        {% for blk in blocks %}
          <article class="word-block-item kind-{{ blk.kind_id }}">
            <div class="word-block-meta">
              <span>#{{ loop.index }} · {{ blk.kind_label }}</span>
              <span>{{ blk.word_count }} pal.</span>
            </div>
            <div class="word-block-text">{{ blk.content }}</div>

            <div class="news-actions" style="margin-top:10px;">
              <form action="/doc-editor/block/up/{{ blk.id }}" method="post" style="margin:0;">
                <button type="submit" class="react-btn saved">↑ Subir</button>
              </form>
              <form action="/doc-editor/block/send-studio/{{ blk.id }}" method="post" style="margin:0;">
                <button type="submit" class="react-btn">Enviar a Estudio</button>
              </form>
              <form action="/doc-editor/block/delete/{{ blk.id }}" method="post" style="margin:0;">
                <button type="submit" class="react-btn liked">Borrar</button>
              </form>
            </div>
          </article>
        {% else %}
          <p style="margin-top:8px;">Este documento está vacío. Añade un bloque arriba o carga una estructura base abajo.</p>
        {% endfor %}
      </div>
      <span id="docCopyHint" style="display:block; margin-top:8px; font-size:0.76rem; font-weight:800; color:var(--accent-blue);"></span>
    </section>

    <section class="floating-panel">
      <h2>Estructuras rápidas de redacción</h2>
      <p>Carga una estructura lista para empezar a editar en tu hoja:</p>

      {% for pr in preset_docs %}
        <div class="word-preset-card">
          <div class="campaign-card-top">
            <strong style="font-size:0.9rem; color:var(--text-main);">{{ pr.title }}</strong>
            <span class="pill-blue">{{ pr.doc_type }}</span>
          </div>
          <p style="font-size:0.81rem; margin-top:3px;">{{ pr.headline }}</p>
          <form action="/doc-editor/load-preset/{{ pr.id }}" method="post" style="margin-top:8px;">
            <button type="submit" class="react-btn saved">Cargar en la hoja</button>
          </form>
        </div>
      {% endfor %}
    </section>
  </main>

  <nav class="bottom-dock">
    <a href="/home" class="dock-btn"><span>Inicio</span></a>
    <a href="/news" class="dock-btn"><span>Noticias</span></a>
    <a href="/studio" class="dock-btn active"><span>Estudio</span></a>
    <a href="/profe-web" class="dock-btn"><span>Profe Web</span></a>
    <a href="/profile" class="dock-btn"><span>Perfil</span></a>
  </nav>

  """ + STAGE16_RUNTIME_HTML_AND_JS + """

  <script>
  (function() {
    const baseWords = parseInt("{{ word_count }}", 10) || 0;
    const baseChars = parseInt("{{ char_count }}", 10) || 0;

    window.cpreRecalcLiveCounts = function() {
      const ta = document.getElementById("newDocBlockText");
      const draftTxt = ta ? ta.value.trim() : "";
      const extraWords = draftTxt ? draftTxt.split(/\\s+/).filter(Boolean).length : 0;
      const extraChars = draftTxt.length;

      const totalW = baseWords + extraWords;
      const totalC = baseChars + extraChars;
      const estSec = Math.max(3, Math.round((totalW / 145) * 60));

      const wEl = document.getElementById("docWordCountVal");
      const cEl = document.getElementById("docCharCountVal");
      const sEl = document.getElementById("docReadSecVal");
      if (wEl) wEl.textContent = totalW;
      if (cEl) cEl.textContent = totalC;
      if (sEl) sEl.textContent = estSec + "s";
    };

    window.cpreToggleDocFocus = function() {
      const sheet = document.getElementById("wordSheetPaper");
      const btn = document.getElementById("wordFocusBtn");
      if (!sheet) return;
      const active = sheet.classList.toggle("focus-sheet");
      if (btn) btn.classList.toggle("active", active);
    };

    window.cpreCopyDocumentText = function() {
      const heading = document.getElementById("wordSheetHeading");
      const blocks = document.querySelectorAll(".word-block-text");
      const hint = document.getElementById("docCopyHint");
      const parts = [];
      if (heading) parts.push(heading.textContent.trim());
      blocks.forEach(function(b) {
        parts.push(b.textContent.trim());
      });
      const fullText = parts.join("\n\n");
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(fullText).then(function() {
          if (hint) hint.textContent = "Texto completo del documento copiado.";
        }).catch(function() {
          if (hint) hint.textContent = "Selecciona los bloques de la hoja para copiar.";
        });
      } else if (hint) {
        hint.textContent = "Selecciona los bloques de la hoja para copiar.";
      }
    };
  })();
  </script>
</body>
</html>
"""


def _default_doc_editor_state() -> dict:
    return {
        "doc_title": "Guion Principal · Gancho, Valor y Cierre",
        "doc_category": "Guion de Video",
        "blocks": [
            {
                "id": "blk-1",
                "kind_id": "heading",
                "kind_label": "Título de Sección",
                "content": "Apertura directa de 2 segundos",
            },
            {
                "id": "blk-2",
                "kind_id": "callout",
                "kind_label": "Nota Clave / Gancho",
                "content": "Si el primer segundo no muestra por qué importa, la audiencia desliza antes de escuchar el resto.",
            },
            {
                "id": "blk-3",
                "kind_id": "paragraph",
                "kind_label": "Párrafo de Guion",
                "content": "Presenta el cambio o solución en una frase clara, muestra el resultado en pantalla y mantén un ritmo constante sin rodeos.",
            },
            {
                "id": "blk-4",
                "kind_id": "checklist",
                "kind_label": "Punto de Acción",
                "content": "Revisar legibilidad del título, duración del gancho y llamado a la acción final antes de publicar.",
            },
        ],
    }


def _get_or_init_doc_editor_state(username: str) -> dict:
    store = APP_STATE.setdefault("doc_editor_state", {})
    if username not in store:
        store[username] = _default_doc_editor_state()
    return store[username]


@app.get("/doc-editor")
def doc_editor_hub():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub", msg="Inicia sesión para abrir el Editor de Guiones."))

    username = user["username"]
    doc = _get_or_init_doc_editor_state(username)
    raw_blocks = doc.get("blocks", [])

    enriched_blocks = []
    total_words = 0
    total_chars = 0
    for b in raw_blocks:
        txt = str(b.get("content", ""))
        w_cnt = len(txt.split()) if txt.strip() else 0
        c_cnt = len(txt)
        total_words += w_cnt
        total_chars += c_cnt
        cp = dict(b)
        cp["word_count"] = w_cnt
        enriched_blocks.append(cp)

    read_seconds = max(3, int(round((total_words / 145.0) * 60))) if total_words else 0
    stage16_cfg = _get_or_init_stage16_config(username) if "_get_or_init_stage16_config" in globals() else _default_stage16_config()

    return render_template_string(
        DOC_EDITOR_TEMPLATE,
        doc_state=doc,
        blocks=enriched_blocks,
        block_kinds=DOC_BLOCK_KINDS,
        preset_docs=DOC_EDITOR_TEMPLATES_PRESET,
        word_count=total_words,
        char_count=total_chars,
        read_seconds=read_seconds,
        stage16_cfg=stage16_cfg,
        flash_msg=request.args.get("msg", ""),
        flash_error=request.args.get("err", "0") == "1",
    )


@app.post("/doc-editor/meta")
def doc_editor_save_meta():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    title = (request.form.get("doc_title") or "").strip()[:100]
    category = (request.form.get("doc_category") or "").strip()[:45]
    if len(title) < 3:
        return redirect(url_for("doc_editor_hub", msg="Escribe un título válido para el documento.", err=1))

    doc = _get_or_init_doc_editor_state(user["username"])
    doc["doc_title"] = title
    doc["doc_category"] = category or "Guion de Video"
    return redirect(url_for("doc_editor_hub", msg="Encabezado del documento actualizado."))


@app.post("/doc-editor/block/add")
def doc_editor_add_block():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    kind_id = (request.form.get("block_kind") or "paragraph").strip()
    kind_obj = next((k for k in DOC_BLOCK_KINDS if k["id"] == kind_id), DOC_BLOCK_KINDS[1])
    content = (request.form.get("content") or "").strip()[:700]
    if len(content) < 2:
        return redirect(url_for("doc_editor_hub", msg="Escribe contenido antes de insertar el bloque.", err=1))

    doc = _get_or_init_doc_editor_state(user["username"])
    blocks = doc.setdefault("blocks", [])
    blocks.append(
        {
            "id": f"blk-{int(datetime.now(timezone.utc).timestamp() * 1000)}",
            "kind_id": kind_obj["id"],
            "kind_label": kind_obj["label"],
            "content": content,
        }
    )
    doc["blocks"] = blocks[:35]
    return redirect(url_for("doc_editor_hub", msg="Bloque añadido al documento."))


@app.post("/doc-editor/block/up/<block_id>")
def doc_editor_move_block_up(block_id: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    doc = _get_or_init_doc_editor_state(user["username"])
    blocks = doc.get("blocks", [])
    for idx, b in enumerate(blocks):
        if b["id"] == block_id and idx > 0:
            blocks[idx - 1], blocks[idx] = blocks[idx], blocks[idx - 1]
            break
    return redirect(url_for("doc_editor_hub", msg="Orden de bloque actualizado."))


@app.post("/doc-editor/block/send-studio/<block_id>")
def doc_editor_send_block_to_studio(block_id: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    doc = _get_or_init_doc_editor_state(user["username"])
    target = next((b for b in doc.get("blocks", []) if b["id"] == block_id), None)
    if not target:
        return redirect(url_for("doc_editor_hub", msg="Bloque no encontrado.", err=1))

    scene_default = STUDIO_SCENES[0] if "STUDIO_SCENES" in globals() and STUDIO_SCENES else {"id": "sc-1", "name": "Estudio"}
    draft_item = {
        "id": f"draft-doc-{int(datetime.now(timezone.utc).timestamp() * 1000)}",
        "scene_id": scene_default["id"],
        "scene_name": scene_default["name"],
        "format_label": "Vertical 9:16",
        "headline": target["content"][:90],
        "subheadline": doc.get("doc_title", "Guion C-PRE")[:140],
        "cta": "Guarda y comparte",
        "saved_at": datetime.now(timezone.utc).isoformat(),
    }
    user_drafts = APP_STATE.setdefault("studio_drafts", {}).setdefault(user["username"], [])
    user_drafts.insert(0, draft_item)
    APP_STATE["studio_drafts"][user["username"]] = user_drafts[:20]

    return redirect(url_for("studio_workspace", msg="Bloque enviado como borrador al Estudio Visual."))


@app.post("/doc-editor/block/delete/<block_id>")
def doc_editor_delete_block(block_id: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    doc = _get_or_init_doc_editor_state(user["username"])
    doc["blocks"] = [b for b in doc.get("blocks", []) if b["id"] != block_id]
    return redirect(url_for("doc_editor_hub", msg="Bloque eliminado del documento."))


@app.post("/doc-editor/load-preset/<preset_id>")
def doc_editor_load_preset(preset_id: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    chosen = next((p for p in DOC_EDITOR_TEMPLATES_PRESET if p["id"] == preset_id), None)
    if not chosen:
        return redirect(url_for("doc_editor_hub", msg="Estructura no encontrada.", err=1))

    lines = [ln.strip() for ln in chosen["body"].splitlines() if ln.strip()]
    new_blocks = [
        {
            "id": f"blk-pre-head-{int(datetime.now(timezone.utc).timestamp() * 1000)}",
            "kind_id": "heading",
            "kind_label": "Título de Sección",
            "content": chosen["headline"],
        }
    ]
    for idx, line in enumerate(lines):
        new_blocks.append(
            {
                "id": f"blk-pre-{idx}-{int(datetime.now(timezone.utc).timestamp() * 1000)}",
                "kind_id": "checklist" if "cierre" in line.lower() or "reto" in line.lower() else "paragraph",
                "kind_label": "Punto de Acción" if "cierre" in line.lower() or "reto" in line.lower() else "Párrafo de Guion",
                "content": line,
            }
        )

    doc = _get_or_init_doc_editor_state(user["username"])
    doc["doc_title"] = chosen["title"]
    doc["doc_category"] = chosen["doc_type"]
    doc["blocks"] = new_blocks[:35]

    return redirect(url_for("doc_editor_hub", msg=f"Estructura '{chosen['title']}' cargada en la hoja."))
from flask import jsonify

MASTER_STAGE_BLUEPRINT_V2 = [
    {"stage": 1, "name": "Núcleo y Privacidad", "route": "/", "tier": "Base", "module_key": "core"},
    {"stage": 2, "name": "Acceso Federado 3D", "route": "/auth", "tier": "Base", "module_key": "auth"},
    {"stage": 3, "name": "Inicio y Buscador", "route": "/home", "tier": "Base", "module_key": "home"},
    {"stage": 4, "name": "Radar de Noticias 3.5h", "route": "/news", "tier": "Base", "module_key": "news"},
    {"stage": 5, "name": "Estudio Visual", "route": "/studio", "tier": "Base", "module_key": "studio"},
    {"stage": 6, "name": "Ruleta Creativa", "route": "/roulette", "tier": "Base", "module_key": "roulette"},
    {"stage": 7, "name": "Profe Web IA", "route": "/profe-web", "tier": "Base", "module_key": "profe_web"},
    {"stage": 8, "name": "Gestor de Campañas", "route": "/campaigns", "tier": "Base", "module_key": "campaigns"},
    {"stage": 9, "name": "Plantillas y Ganchos", "route": "/templates", "tier": "Base", "module_key": "templates"},
    {"stage": 10, "name": "Calendario Editorial", "route": "/calendar", "tier": "Base", "module_key": "calendar"},
    {"stage": 11, "name": "Analítica y Métricas", "route": "/analytics", "tier": "Base", "module_key": "analytics"},
    {"stage": 12, "name": "Perfil y Portafolio", "route": "/profile", "tier": "Base", "module_key": "profile"},
    {"stage": 13, "name": "Ajustes y Preferencias", "route": "/settings", "tier": "Base", "module_key": "settings"},
    {"stage": 14, "name": "Exportación y Respaldo", "route": "/export", "tier": "Base", "module_key": "export"},
    {"stage": 15, "name": "Centro de Ayuda y Diagnóstico", "route": "/help", "tier": "Base", "module_key": "help"},
    {"stage": 16, "name": "Atmósfera, Giro y Sonido", "route": "/atmosphere", "tier": "Pro", "module_key": "atmosphere"},
    {"stage": 17, "name": "Workspace y Entregas Pro", "route": "/workspace", "tier": "Pro", "module_key": "workspace"},
    {"stage": 18, "name": "Editor de Capas y Formatos", "route": "/studio-layers", "tier": "Pro", "module_key": "layers"},
    {"stage": 19, "name": "Editor de Guiones y Redacción", "route": "/doc-editor", "tier": "Pro", "module_key": "doc_editor"},
    {"stage": 20, "name": "Cierre Maestro y Auditoría", "route": "/master-launch", "tier": "Pro", "module_key": "master"},
]

LAUNCH_READINESS_CHECKLIST_V2 = [
    {
        "id": "chk-flow",
        "code": "AUD-01",
        "weight": 20,
        "title": "Flujo completo de acceso, privacidad y sesión",
        "detail": "Términos, pantalla de entrada, autenticación federada y guardas de sesión conectados sin bloqueos.",
    },
    {
        "id": "chk-creation",
        "code": "AUD-02",
        "weight": 20,
        "title": "Cadena creativa de principio a fin",
        "detail": "Ruleta, Plantillas, Profe Web, Editor de Guiones, Capas y Estudio Visual integrados con borradores.",
    },
    {
        "id": "chk-planning",
        "code": "AUD-03",
        "weight": 20,
        "title": "Planificación, métricas, respaldo y portabilidad",
        "detail": "Campañas, Calendario Editorial, Analítica, Exportación JSON/TXT, Snapshots y Ayuda operativos.",
    },
    {
        "id": "chk-atmosphere",
        "code": "AUD-04",
        "weight": 20,
        "title": "Bienvenida animada, giros, clics e instrumental",
        "detail": "Anillos giratorios, sonidos en botones, base instrumental sintetizada y control flotante activos.",
    },
    {
        "id": "chk-workspace",
        "code": "AUD-05",
        "weight": 20,
        "title": "Workspace Pro, vista de capas y hoja de redacción",
        "detail": "Cajón de inspección, relación de aspecto, filtros, cabezal de tiempo, contador y modo enfoque listos.",
    },
]

RELEASE_NOTES_20_STAGES = [
    {
        "version": "v20.0 · CORE & ACCESS",
        "title": "Etapas 1–3: Privacidad, Acceso 3D e Inicio",
        "note": "Base de sesión, acceso con proveedores, carrusel, filtros y buscador global.",
    },
    {
        "version": "v20.1 · RADAR & STUDIO",
        "title": "Etapas 4–7: Radar 3.5h, Estudio, Ruleta y Profe Web",
        "note": "Ciclo rotativo cada 3.5 horas, composición visual, ruleta de ideas y asistencia estratégica.",
    },
    {
        "version": "v20.2 · OPS & METRICS",
        "title": "Etapas 8–15: Campañas, Plantillas, Calendario, Analítica y Respaldo",
        "note": "Seguimiento de metas, biblioteca de ganchos, agenda semanal, score creativo, JSON/TXT y diagnóstico.",
    },
    {
        "version": "v20.3 · MOTION & PRO SUITE",
        "title": "Etapas 16–20: Atmósfera, Workspace, Capas, Guion y Cierre Maestro",
        "note": "Welcome orbital, sonidos de clic, música ambiental, tablero de entregas, capas, hoja limpia y auditoría.",
    },
]

MASTER_STAGE20_FINALE_STYLES = """
<style>
  .finale-mega-hero {
    background: linear-gradient(148deg, #040711 0%, #0A1020 45%, #0052CC 86%, #D92D20 122%);
    color: #FFFFFF;
    border-radius: 28px;
    padding: 22px 20px;
    border: 1px solid rgba(255, 255, 255, 0.2);
    box-shadow: 0 26px 60px rgba(2, 6, 23, 0.5);
    position: relative;
    overflow: hidden;
  }

  .finale-mega-hero::before {
    content: "";
    position: absolute;
    width: 210px;
    height: 210px;
    right: -52px;
    bottom: -52px;
    border-radius: 50%;
    border: 2px dashed rgba(250, 204, 21, 0.42);
    animation: cpreSpinCW 15s linear infinite;
    pointer-events: none;
  }

  .finale-mega-hero::after {
    content: "";
    position: absolute;
    width: 120px;
    height: 120px;
    left: -34px;
    top: -34px;
    border-radius: 50%;
    border: 2px solid rgba(56, 189, 248, 0.26);
    animation: cpreSpinCCW 11s linear infinite;
    pointer-events: none;
  }

  .finale-mega-hero h1,
  .finale-mega-hero h2 {
    color: #FFFFFF;
    position: relative;
    z-index: 2;
  }

  .finale-mega-hero p {
    color: #E2E8F0;
    position: relative;
    z-index: 2;
  }

  .finale-crest-box {
    display: flex;
    align-items: center;
    gap: 14px;
    margin-top: 14px;
    padding: 14px;
    border-radius: 18px;
    background: rgba(5, 8, 17, 0.62);
    border: 1px solid rgba(255, 255, 255, 0.16);
    position: relative;
    z-index: 2;
  }

  .finale-rotor-assembly {
    position: relative;
    width: 72px;
    height: 72px;
    flex-shrink: 0;
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .finale-ring-a {
    position: absolute;
    inset: 0;
    border-radius: 50%;
    border: 2.5px dashed #38BDF8;
    animation: cpreSpinCW 6s linear infinite;
  }

  .finale-ring-b {
    position: absolute;
    inset: 10px;
    border-radius: 50%;
    border: 2.5px solid rgba(239, 68, 68, 0.72);
    border-top-color: #FACC15;
    animation: cpreSpinCCW 3.8s linear infinite;
  }

  .finale-ring-core {
    position: relative;
    z-index: 2;
    font-size: 0.82rem;
    font-weight: 900;
    color: #FFFFFF;
  }

  .finale-readiness-meter {
    width: 100%;
    height: 11px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.14);
    overflow: hidden;
    margin-top: 12px;
    position: relative;
    z-index: 2;
  }

  .finale-readiness-fill {
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, #38BDF8 0%, #FACC15 55%, #EF4444 100%);
    transition: width 0.35s ease;
  }

  .finale-kpi-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
    margin-top: 12px;
  }

  .finale-kpi-card {
    background: #FFFFFF;
    border: 1px solid var(--border-soft);
    border-radius: 18px;
    padding: 14px;
    box-shadow: 0 10px 24px rgba(15, 23, 42, 0.06);
    transition: transform 0.22s ease, box-shadow 0.22s ease;
  }

  .finale-kpi-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 14px 30px rgba(15, 23, 42, 0.11);
  }

  .finale-kpi-label {
    font-size: 0.7rem;
    font-weight: 800;
    text-transform: uppercase;
    color: var(--text-muted);
    letter-spacing: 0.35px;
  }

  .finale-kpi-val {
    font-size: 1.38rem;
    font-weight: 900;
    color: var(--text-main);
    margin-top: 3px;
  }

  .finale-kpi-sub {
    font-size: 0.74rem;
    font-weight: 700;
    color: var(--accent-blue);
    margin-top: 2px;
  }

  .finale-stage-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin-top: 12px;
  }

  .finale-stage-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 10px 12px;
    border-radius: 14px;
    background: #F8FAFC;
    border: 1px solid var(--border-soft);
    transition: transform 0.2s ease, border-color 0.2s ease;
  }

  .finale-stage-row:hover {
    transform: translateX(2px);
    border-color: var(--accent-blue);
  }

  .finale-stage-pill {
    min-width: 34px;
    height: 26px;
    border-radius: 999px;
    background: #0F172A;
    color: #FFFFFF;
    font-size: 0.74rem;
    font-weight: 900;
    display: inline-flex;
    align-items: center;
    justify-content: center;
  }

  .finale-status-badge {
    font-size: 0.69rem;
    font-weight: 800;
    padding: 4px 9px;
    border-radius: 999px;
    white-space: nowrap;
  }

  .finale-ok {
    background: rgba(16, 185, 129, 0.14);
    color: #065F46;
  }

  .finale-warn {
    background: rgba(217, 45, 32, 0.12);
    color: var(--accent-red);
  }

  .finale-check-card {
    background: #F8FAFC;
    border: 1px solid var(--border-soft);
    border-left: 4px solid var(--accent-blue);
    border-radius: 15px;
    padding: 13px 14px;
    margin-top: 10px;
  }

  .finale-check-card.ok {
    border-left-color: #10B981;
  }

  .finale-release-card {
    background: #F0F6FF;
    border: 1px solid rgba(0, 82, 204, 0.18);
    border-left: 4px solid var(--accent-blue);
    border-radius: 15px;
    padding: 12px 14px;
    margin-top: 10px;
  }

  .finale-console-pre {
    background: #050811;
    color: #E2E8F0;
    border-radius: 16px;
    padding: 14px;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 0.75rem;
    line-height: 1.54;
    max-height: 280px;
    overflow: auto;
    white-space: pre-wrap;
    word-break: break-word;
    border: 1px solid rgba(56, 189, 248, 0.3);
    margin-top: 10px;
  }

  .finale-jump-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 9px;
    margin-top: 12px;
  }

  .finale-jump-tile {
    text-decoration: none;
    background: #F8FAFC;
    border: 1px solid var(--border-soft);
    border-radius: 15px;
    padding: 12px;
    color: var(--text-main);
    display: flex;
    flex-direction: column;
    gap: 3px;
    transition: transform 0.2s ease, border-color 0.2s ease;
  }

  .finale-jump-tile:hover {
    transform: translateY(-2px);
    border-color: var(--accent-blue);
  }
</style>
"""

MASTER_STAGE20_FINALE_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>Cierre Maestro 20 Etapas | C-PRE Marketing</title>
  """ + BASE_STYLES + AUTH_STYLES + HOME_STYLES + NEWS_STYLES + CAMPAIGN_STYLES + STAGE16_STYLES + WORKSPACE_STYLES + MASTER_STAGE20_FINALE_STYLES + """
</head>
<body data-sound-enabled="{{ '1' if stage16_cfg.click_sound else '0' }}"
      data-music-enabled="{{ '1' if stage16_cfg.ambient_music else '0' }}"
      data-track-id="{{ stage16_cfg.track_id }}"
      data-volume="{{ stage16_cfg.volume_pct }}">
  <div class="spark yellow"></div>
  <div class="spark blue"></div>
  <div class="spark red"></div>

  <header class="top-header">
    <div class="brand-title">C-PRE <span>MARKETING</span></div>
    <form class="search-box" action="/search" method="get">
      <input type="search" name="q" placeholder="Buscar..." aria-label="Buscar">
    </form>
  </header>

  <main class="main-stage">
    <section class="finale-mega-hero">
      <div class="badge-row">
        <span class="pill-blue">ETAPA 20 · CIERRE MAESTRO</span>
        <span class="pill-red">SUITE COMPLETA 20/20</span>
      </div>
      <h1>Cierre Maestro y Auditoría Total</h1>
      <p>
        Verificación completa de la arquitectura de 20 etapas de C-PRE Marketing: rutas registradas, telemetría de usuario, checks de cierre, notas de versión y consola de auditoría.
      </p>

      <div class="finale-crest-box">
        <div class="finale-rotor-assembly">
          <div class="finale-ring-a"></div>
          <div class="finale-ring-b"></div>
          <div class="finale-ring-core">20/20</div>
        </div>
        <div>
          <div style="font-size:0.96rem; font-weight:900; color:#FFFFFF;">
            {{ audit_summary.headline }}
          </div>
          <div style="font-size:0.78rem; color:#CBD5E1; margin-top:3px;">
            {{ audit_summary.subline }}
          </div>
        </div>
      </div>

      <div class="finale-readiness-meter">
        <div class="finale-readiness-fill" style="width: {{ readiness_pct }}%;"></div>
      </div>

      <div class="profe-status-strip">
        <span>Cuenta: <strong>@{{ username }}</strong></span>
        <span>Rutas: <strong>{{ active_stages_count }}/20</strong></span>
        <span>Preparación: <strong>{{ readiness_pct }}%</strong></span>
      </div>

      <div class="welcome-cta-row">
        <button type="button" class="btn-chip-blue" onclick="cpreOpenWelcomeModal(); cprePlayClickTone('confirm');">
          Abrir Welcome Animado
        </button>
        <a href="/export" class="btn-chip-red">Exportar Respaldo Final →</a>
      </div>
    </section>

    {% if flash_msg %}
      <div class="flash-banner {{ 'flash-err' if flash_error else 'flash-ok' }}">
        {{ flash_msg }}
      </div>
    {% endif %}

    <section class="finale-kpi-grid">
      <div class="finale-kpi-card">
        <div class="finale-kpi-label">Etapas Activas</div>
        <div class="finale-kpi-val">{{ active_stages_count }} / 20</div>
        <div class="finale-kpi-sub">Cobertura modular completa</div>
      </div>

      <div class="finale-kpi-card">
        <div class="finale-kpi-label">Registros de Usuario</div>
        <div class="finale-kpi-val">{{ total_user_records }}</div>
        <div class="finale-kpi-sub">Campañas, piezas, agenda y notas</div>
      </div>

      <div class="finale-kpi-card">
        <div class="finale-kpi-label">Checks Confirmados</div>
        <div class="finale-kpi-val">{{ verified_checks_count }} / {{ checklist|length }}</div>
        <div class="finale-kpi-sub">Auditoría de lanzamiento</div>
      </div>

      <div class="finale-kpi-card">
        <div class="finale-kpi-label">Índice Global</div>
        <div class="finale-kpi-val">{{ readiness_pct }}%</div>
        <div class="finale-kpi-sub">Estado operativo consolidado</div>
      </div>
    </section>

    <section class="floating-panel">
      <div class="campaign-card-top">
        <h2 style="margin:0;">Checklist de auditoría de cierre</h2>
        <form action="/master-launch/run-audit" method="post" style="margin:0;">
          <button type="submit" class="react-btn saved">Ejecutar auditoría completa</button>
        </form>
      </div>

      {% for chk in checklist %}
        <article class="finale-check-card {{ 'ok' if chk.is_verified else '' }}">
          <div class="guide-module-top">
            <strong style="font-size:0.89rem; color:var(--text-main);">{{ chk.code }} · {{ chk.title }}</strong>
            <span class="finale-status-badge {{ 'finale-ok' if chk.is_verified else 'finale-warn' }}">
              {{ 'VERIFICADO' if chk.is_verified else 'PENDIENTE' }}
            </span>
          </div>
          <p style="font-size:0.81rem; margin-top:4px;">{{ chk.detail }}</p>
          <div style="display:flex; align-items:center; justify-content:space-between; gap:8px; margin-top:8px;">
            <span style="font-size:0.74rem; font-weight:800; color:var(--accent-blue);">Peso: +{{ chk.weight }} pts</span>
            <form action="/master-launch/toggle-check/{{ chk.id }}" method="post" style="margin:0;">
              <button type="submit" class="react-btn">
                {{ 'Marcar pendiente' if chk.is_verified else '✓ Confirmar check' }}
              </button>
            </form>
          </div>
        </article>
      {% endfor %}
    </section>

    <section class="floating-panel">
      <h2>Mapa completo de las 20 etapas</h2>
      <p>Estado de registro de cada ruta dentro de la instancia actual de Flask:</p>

      <div class="finale-stage-list">
        {% for st in stages_matrix %}
          <div class="finale-stage-row">
            <div style="display:flex; align-items:center; gap:9px; min-width:0;">
              <span class="finale-stage-pill">{{ st.stage }}</span>
              <div style="min-width:0;">
                <div style="font-size:0.85rem; font-weight:800; color:var(--text-main);">{{ st.name }}</div>
                <div style="font-size:0.72rem; color:var(--text-muted); font-weight:700;">{{ st.route }} · {{ st.tier }}</div>
              </div>
            </div>
            <span class="finale-status-badge {{ 'finale-ok' if st.registered else 'finale-warn' }}">
              {{ 'ACTIVA' if st.registered else 'NO CARGADA' }}
            </span>
          </div>
        {% endfor %}
      </div>
    </section>

    <section class="floating-panel">
      <h2>Arquitectura por bloques de desarrollo</h2>
      {% for rel in release_notes %}
        <article class="finale-release-card">
          <div class="guide-module-top">
            <strong style="font-size:0.89rem; color:var(--text-main);">{{ rel.title }}</strong>
            <span class="pill-blue">{{ rel.version }}</span>
          </div>
          <p style="font-size:0.81rem; margin-top:4px;">{{ rel.note }}</p>
        </article>
      {% endfor %}
    </section>

    <section class="floating-panel">
      <h2>Accesos directos de toda la aplicación</h2>
      <div class="finale-jump-grid">
        <a href="/home" class="finale-jump-tile">
          <span class="module-jump-title">Inicio</span>
          <span class="module-jump-meta">Dashboard y buscador</span>
        </a>
        <a href="/news" class="finale-jump-tile">
          <span class="module-jump-title">Noticias 3.5h</span>
          <span class="module-jump-meta">Radar rotativo y aportes</span>
        </a>
        <a href="/studio" class="finale-jump-tile">
          <span class="module-jump-title">Estudio Visual</span>
          <span class="module-jump-meta">Escenas y borradores</span>
        </a>
        <a href="/roulette" class="finale-jump-tile">
          <span class="module-jump-title">Ruleta Creativa</span>
          <span class="module-jump-meta">Giros e historial</span>
        </a>
        <a href="/profe-web" class="finale-jump-tile">
          <span class="module-jump-title">Profe Web IA</span>
          <span class="module-jump-meta">Estrategia y guiones</span>
        </a>
        <a href="/campaigns" class="finale-jump-tile">
          <span class="module-jump-title">Campañas</span>
          <span class="module-jump-meta">Metas y avances</span>
        </a>
        <a href="/templates" class="finale-jump-tile">
          <span class="module-jump-title">Plantillas</span>
          <span class="module-jump-meta">Ganchos y favoritos</span>
        </a>
        <a href="/calendar" class="finale-jump-tile">
          <span class="module-jump-title">Calendario</span>
          <span class="module-jump-meta">Agenda semanal</span>
        </a>
        <a href="/analytics" class="finale-jump-tile">
          <span class="module-jump-title">Analítica</span>
          <span class="module-jump-meta">Score y canales</span>
        </a>
        <a href="/settings" class="finale-jump-tile">
          <span class="module-jump-title">Ajustes</span>
          <span class="module-jump-meta">Preferencias generales</span>
        </a>
        <a href="/atmosphere" class="finale-jump-tile">
          <span class="module-jump-title">Atmósfera y Audio</span>
          <span class="module-jump-meta">Welcome, giros y sonido</span>
        </a>
        <a href="/workspace" class="finale-jump-tile">
          <span class="module-jump-title">Workspace Pro</span>
          <span class="module-jump-meta">Entregables y sprints</span>
        </a>
        <a href="/studio-layers" class="finale-jump-tile">
          <span class="module-jump-title">Editor de Capas</span>
          <span class="module-jump-meta">Formatos, filtros y tiempos</span>
        </a>
        <a href="/doc-editor" class="finale-jump-tile">
          <span class="module-jump-title">Redacción y Guion</span>
          <span class="module-jump-meta">Hoja limpia por bloques</span>
        </a>
      </div>
    </section>

    <section class="floating-panel">
      <div class="campaign-card-top">
        <h2 style="margin:0;">Consola de auditoría y reporte JSON</h2>
        <div style="display:flex; gap:6px;">
          <button type="button" class="react-btn saved" onclick="cpreCopyFinaleReport()">Copiar JSON</button>
          <button type="button" class="react-btn" onclick="cpreRefreshLiveTelemetry()">Refrescar JSON</button>
        </div>
      </div>
      <pre id="finaleAuditConsole" class="finale-console-pre">{{ audit_report_json }}</pre>
      <span id="finaleCopyFeedback" style="display:block; margin-top:7px; font-size:0.76rem; font-weight:800; color:var(--accent-blue);"></span>
    </section>

    <section class="floating-panel">
      <div class="badge-row">
        <span class="pill-blue">BITÁCORA DE AUDITORÍAS</span>
        <span class="pill-red">{{ audit_logs|length }} REGISTRO(S)</span>
      </div>
      <h2>Historial de ejecuciones de cierre</h2>

      {% for lg in audit_logs %}
        <div class="finale-check-card ok" style="border-left-color:var(--accent-blue);">
          <div class="guide-module-top">
            <strong style="font-size:0.86rem; color:var(--text-main);">{{ lg.title }}</strong>
            <span class="pill-blue">{{ lg.time_short }}</span>
          </div>
          <p style="font-size:0.8rem; margin-top:3px;">{{ lg.summary }}</p>
        </div>
      {% else %}
        <p style="margin-top:8px;">Pulsa "Ejecutar auditoría completa" arriba para guardar un registro detallado del cierre.</p>
      {% endfor %}
    </section>
  </main>

  <nav class="bottom-dock">
    <a href="/home" class="dock-btn"><span>Inicio</span></a>
    <a href="/news" class="dock-btn"><span>Noticias</span></a>
    <a href="/studio" class="dock-btn"><span>Estudio</span></a>
    <a href="/profe-web" class="dock-btn"><span>Profe Web</span></a>
    <a href="/profile" class="dock-btn active"><span>Perfil</span></a>
  </nav>

  """ + STAGE16_RUNTIME_HTML_AND_JS + """

  <script>
  (function() {
    window.cpreCopyFinaleReport = function() {
      const box = document.getElementById("finaleAuditConsole");
      const fb = document.getElementById("finaleCopyFeedback");
      if (!box) return;
      const txt = box.textContent || "";
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(txt).then(function() {
          if (fb) fb.textContent = "Reporte JSON de auditoría copiado al portapapeles.";
        }).catch(function() {
          if (fb) fb.textContent = "Selecciona el contenido de la consola y cópialo manualmente.";
        });
      } else if (fb) {
        fb.textContent = "Selecciona el contenido de la consola y cópialo manualmente.";
      }
    };

    window.cpreRefreshLiveTelemetry = function() {
      const box = document.getElementById("finaleAuditConsole");
      const fb = document.getElementById("finaleCopyFeedback");
      fetch("/master-launch/telemetry.json")
        .then(function(res) { return res.json(); })
        .then(function(data) {
          if (box) box.textContent = JSON.stringify(data, null, 2);
          if (fb) fb.textContent = "Telemetría actualizada en tiempo real desde Flask.";
        })
        .catch(function() {
          if (fb) fb.textContent = "No se pudo refrescar la telemetría en este momento.";
        });
    };
  })();
  </script>
</body>
</html>
"""


def _get_or_init_master_checks_v2(username: str) -> dict:
    store = APP_STATE.setdefault("master_stage20_checks", {})
    if username not in store:
        store[username] = {item["id"]: True for item in LAUNCH_READINESS_CHECKLIST_V2}
    return store[username]


def _build_master_audit_payload_v2(username: str, provider_label: str) -> dict:
    registered_rules = {rule.rule for rule in app.url_map.iter_rules()}
    matrix = []
    active_cnt = 0
    for item in MASTER_STAGE_BLUEPRINT_V2:
        is_reg = item["route"] in registered_rules
        if is_reg:
            active_cnt += 1
        entry = dict(item)
        entry["registered"] = is_reg
        matrix.append(entry)

    checks_map = _get_or_init_master_checks_v2(username)
    checklist_enriched = []
    verified_cnt = 0
    for chk in LAUNCH_READINESS_CHECKLIST_V2:
        ok = bool(checks_map.get(chk["id"], True))
        if ok:
            verified_cnt += 1
        cp = dict(chk)
        cp["is_verified"] = ok
        checklist_enriched.append(cp)

    counts = {
        "campaigns": len(APP_STATE.get("user_campaigns", {}).get(username, [])),
        "studio_drafts": len(APP_STATE.get("studio_drafts", {}).get(username, [])),
        "calendar_entries": len(APP_STATE.get("editorial_calendar", {}).get(username, [])),
        "custom_templates": len(APP_STATE.get("custom_templates", {}).get(username, [])),
        "workspace_tasks": len(APP_STATE.get("workspace_tasks", {}).get(username, [])),
        "capcut_layers": len(APP_STATE.get("capcut_editor_state", {}).get(username, {}).get("layers", [])),
        "doc_blocks": len(APP_STATE.get("doc_editor_state", {}).get(username, {}).get("blocks", [])),
        "profe_messages": len(APP_STATE.get("profe_web_chats", {}).get(username, [])),
        "roulette_spins": len(APP_STATE.get("roulette_history", {}).get(username, [])),
        "snapshots": len(APP_STATE.get("workspace_snapshots", {}).get(username, [])),
    }
    total_records = sum(counts.values())

    stage_score = int(round((active_cnt / max(1, len(MASTER_STAGE_BLUEPRINT_V2))) * 50))
    check_score = int(round((verified_cnt / max(1, len(LAUNCH_READINESS_CHECKLIST_V2))) * 35))
    activity_score = min(15, total_records)
    readiness_pct = min(100, stage_score + check_score + activity_score)

    if active_cnt == len(MASTER_STAGE_BLUEPRINT_V2) and verified_cnt == len(LAUNCH_READINESS_CHECKLIST_V2):
        headline = "Arquitectura de 20 etapas lista para operar"
        subline = "Todas las etapas principales están conectadas y los checks de cierre están confirmados."
    else:
        headline = f"Cierre en revisión ({active_cnt}/20 rutas activas)"
        subline = "Revisa las rutas o ítems pendientes de verificación en este entorno."

    report_obj = {
        "app": "C-PRE Marketing",
        "stage": 20,
        "audited_at": datetime.now(timezone.utc).isoformat(),
        "account": {
            "username": username,
            "provider": provider_label,
        },
        "summary": {
            "registered_blueprint_routes": active_cnt,
            "total_blueprint_routes": len(MASTER_STAGE_BLUEPRINT_V2),
            "verified_checks": verified_cnt,
            "total_checks": len(LAUNCH_READINESS_CHECKLIST_V2),
            "total_user_records": total_records,
            "readiness_pct": readiness_pct,
        },
        "records": counts,
        "missing_routes": [m["route"] for m in matrix if not m["registered"]],
    }

    return {
        "stages_matrix": matrix,
        "active_stages_count": active_cnt,
        "checklist": checklist_enriched,
        "verified_checks_count": verified_cnt,
        "total_user_records": total_records,
        "readiness_pct": readiness_pct,
        "audit_summary": {"headline": headline, "subline": subline},
        "audit_report_obj": report_obj,
        "audit_report_json": json.dumps(report_obj, ensure_ascii=False, indent=2),
    }


@app.get("/master-launch")
def master_launch_hub():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub", msg="Inicia sesión para ver el Cierre Maestro de la Etapa 20."))

    username = user["username"]
    payload = _build_master_audit_payload_v2(username, user.get("provider", "C-PRE"))
    stage16_cfg = _get_or_init_stage16_config(username) if "_get_or_init_stage16_config" in globals() else _default_stage16_config()
    audit_logs = APP_STATE.setdefault("master_audit_logs", {}).setdefault(username, [])

    return render_template_string(
        MASTER_STAGE20_FINALE_TEMPLATE,
        username=username,
        stage16_cfg=stage16_cfg,
        release_notes=RELEASE_NOTES_20_STAGES,
        audit_logs=audit_logs[:12],
        flash_msg=request.args.get("msg", ""),
        flash_error=request.args.get("err", "0") == "1",
        **payload,
    )


@app.get("/master-launch/telemetry.json")
def master_launch_telemetry_json():
    if not has_accepted_terms():
        return jsonify({"error": "terms_required"}), 403
    user = get_active_session_user()
    if not user:
        return jsonify({"error": "auth_required"}), 401

    payload = _build_master_audit_payload_v2(user["username"], user.get("provider", "C-PRE"))
    return jsonify(payload["audit_report_obj"])


@app.post("/master-launch/toggle-check/<check_id>")
def master_launch_toggle_check(check_id: str):
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    valid_ids = {c["id"] for c in LAUNCH_READINESS_CHECKLIST_V2}
    if check_id not in valid_ids:
        return redirect(url_for("master_launch_hub", msg="Elemento de auditoría no encontrado.", err=1))

    checks_map = _get_or_init_master_checks_v2(user["username"])
    checks_map[check_id] = not bool(checks_map.get(check_id, True))

    return redirect(url_for("master_launch_hub", msg="Estado de verificación actualizado."))


@app.post("/master-launch/run-audit")
def master_launch_run_audit():
    if not has_accepted_terms():
        return redirect(url_for("entry_point"))
    user = get_active_session_user()
    if not user:
        return redirect(url_for("auth_hub"))

    username = user["username"]
    payload = _build_master_audit_payload_v2(username, user.get("provider", "C-PRE"))
    now_dt = datetime.now(timezone.utc)

    log_entry = {
        "id": f"aud-{int(now_dt.timestamp() * 1000)}",
        "title": f"Auditoría 20 Etapas · {payload['readiness_pct']}%",
        "summary": (
            f"{payload['active_stages_count']}/20 rutas activas · "
            f"{payload['verified_checks_count']}/{len(LAUNCH_READINESS_CHECKLIST_V2)} checks · "
            f"{payload['total_user_records']} registro(s)."
        ),
        "time_short": now_dt.strftime("%H:%M:%S"),
    }

    logs = APP_STATE.setdefault("master_audit_logs", {}).setdefault(username, [])
    logs.insert(0, log_entry)
    APP_STATE["master_audit_logs"][username] = logs[:15]

    return redirect(
        url_for(
            "master_launch_hub",
            msg=f"Auditoría completada: {payload['active_stages_count']}/20 rutas activas y {payload['readiness_pct']}% de preparación.",
        )
    )
# ==============================================================================
# ETAPA 1 (STAGE 17) — WELCOME OBSIDIANA FLOTANTE, DESMENUZADO Y PREVIA DE VALOR
# ==============================================================================
import re as _s17_re
from flask import jsonify as _s17_jsonify, request as _s17_request

# Si tienes una ruta exacta para tu foto de welcome (ej. "/static/welcome.jpg"),
# colócala aquí. Si queda vacío, se renderiza el arte visual de estudio C-PRE.
STAGE17_WELCOME_IMAGE_URL = ""
STAGE17_ENABLED = True

STAGE17_CSS = r"""
<style id="cpre-stage17-styles">
  :root {
    --s17-obsidian: #06070a;
    --s17-surface: #0d1016;
    --s17-surface-elevated: #141923;
    --s17-border: rgba(255, 255, 255, 0.11);
    --s17-border-strong: rgba(255, 255, 255, 0.22);
    --s17-text-primary: #f5f7fa;
    --s17-text-secondary: #9aa4b2;
    --s17-text-muted: #687385;
    --s17-accent: #ffffff;
    --s17-accent-ink: #090b10;
    --s17-brand-blue: #2563eb;
    --s17-brand-crimson: #e11d48;
    --s17-ease-out: cubic-bezier(0.22, 1, 0.36, 1);
    --s17-ease-spring: cubic-bezier(0.16, 1, 0.3, 1);
  }

  body.cpre-s17-locked {
    overflow: hidden !important;
    touch-action: none;
  }

  #cpre-s17-overlay {
    position: fixed;
    inset: 0;
    width: 100vw;
    height: 100vh;
    height: 100dvh;
    z-index: 99999;
    background: radial-gradient(circle at 50% 18%, #151a24 0%, #07090d 55%, #030406 100%);
    color: var(--s17-text-primary);
    font-family: "Plus Jakarta Sans", "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
    opacity: 1;
    transition: opacity 0.55s var(--s17-ease-out), visibility 0.55s ease;
    -webkit-font-smoothing: antialiased;
  }

  #cpre-s17-overlay.cpre-s17-hidden {
    opacity: 0;
    visibility: hidden;
    pointer-events: none;
  }

  #cpre-s17-overlay::before {
    content: "";
    position: absolute;
    inset: 0;
    background-image:
      linear-gradient(rgba(255, 255, 255, 0.025) 1px, transparent 1px),
      linear-gradient(90deg, rgba(255, 255, 255, 0.025) 1px, transparent 1px);
    background-size: 36px 36px;
    mask-image: radial-gradient(circle at 50% 45%, black 35%, transparent 85%);
    -webkit-mask-image: radial-gradient(circle at 50% 45%, black 35%, transparent 85%);
    pointer-events: none;
  }

  /* FASE 1: WELCOME NEGRO FLOTANTE A PANTALLA COMPLETA */
  #cpre-s17-welcome-stage {
    position: relative;
    z-index: 3;
    width: 100%;
    height: 100%;
    max-width: 520px;
    padding: 20px 18px 26px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    box-sizing: border-box;
    transition: opacity 0.25s ease, transform 0.35s var(--s17-ease-out);
  }

  #cpre-s17-welcome-stage.cpre-s17-crumbling {
    opacity: 0;
    transform: scale(0.97);
    pointer-events: none;
  }

  .cpre-s17-topbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 4px 2px;
  }

  .cpre-s17-wordmark {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--s17-text-primary);
  }

  .cpre-s17-wordmark-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #ffffff;
    box-shadow: 0 0 12px rgba(255, 255, 255, 0.75);
  }

  .cpre-s17-edition-tag {
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.08em;
    color: var(--s17-text-secondary);
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid var(--s17-border);
    padding: 5px 10px;
    border-radius: 999px;
  }

  .cpre-s17-hero-card {
    position: relative;
    width: 100%;
    background: linear-gradient(165deg, rgba(22, 27, 37, 0.92) 0%, rgba(10, 12, 18, 0.98) 100%);
    border: 1px solid var(--s17-border-strong);
    border-radius: 26px;
    padding: 14px 14px 22px;
    box-sizing: border-box;
    box-shadow:
      0 32px 70px rgba(0, 0, 0, 0.85),
      0 12px 28px rgba(0, 0, 0, 0.65),
      inset 0 1px 0 rgba(255, 255, 255, 0.16);
    animation: cpreS17Float 5.2s ease-in-out infinite;
    transform-style: preserve-3d;
  }

  @keyframes cpreS17Float {
    0%, 100% {
      transform: translateY(0px);
    }
    50% {
      transform: translateY(-9px);
    }
  }

  .cpre-s17-media-shell {
    position: relative;
    width: 100%;
    aspect-ratio: 16 / 10;
    border-radius: 18px;
    overflow: hidden;
    background: #050608;
    border: 1px solid rgba(255, 255, 255, 0.09);
  }

  #cpre-s17-hero-img,
  #cpre-s17-hero-canvas {
    width: 100%;
    height: 100%;
    display: block;
    object-fit: cover;
  }

  .cpre-s17-media-badge {
    position: absolute;
    left: 12px;
    bottom: 12px;
    padding: 5px 11px;
    border-radius: 999px;
    background: rgba(6, 8, 12, 0.78);
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    border: 1px solid rgba(255, 255, 255, 0.14);
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.06em;
    color: #e5eaf2;
  }

  .cpre-s17-hero-copy {
    padding: 18px 6px 4px;
    text-align: left;
  }

  .cpre-s17-kicker {
    display: inline-block;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: #93c5fd;
    margin-bottom: 8px;
  }

  .cpre-s17-title {
    margin: 0 0 8px;
    font-size: 27px;
    line-height: 1.14;
    font-weight: 800;
    letter-spacing: -0.025em;
    color: #ffffff;
  }

  .cpre-s17-subtitle {
    margin: 0;
    font-size: 14px;
    line-height: 1.52;
    color: var(--s17-text-secondary);
  }

  .cpre-s17-welcome-footer {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }

  .cpre-s17-primary-btn {
    width: 100%;
    border: none;
    border-radius: 16px;
    padding: 15px 20px;
    background: #ffffff;
    color: #07090d;
    font-size: 15px;
    font-weight: 700;
    letter-spacing: -0.01em;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 10px;
    box-shadow: 0 14px 30px rgba(255, 255, 255, 0.14);
    transition: transform 0.18s ease, background 0.18s ease, box-shadow 0.18s ease;
  }

  .cpre-s17-primary-btn:active {
    transform: scale(0.98);
  }

  .cpre-s17-hint {
    text-align: center;
    font-size: 11.5px;
    color: var(--s17-text-muted);
    letter-spacing: 0.02em;
  }

  /* MATRIZ DE DESMENUZADO (60 BLOQUES) */
  #cpre-s17-shatter-grid {
    position: absolute;
    inset: 0;
    z-index: 6;
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    grid-template-rows: repeat(10, 1fr);
    pointer-events: none;
    visibility: hidden;
  }

  #cpre-s17-shatter-grid.cpre-s17-active {
    visibility: visible;
  }

  .cpre-s17-tile {
    background: linear-gradient(145deg, #10141d 0%, #050609 100%);
    border: 0.5px solid rgba(255, 255, 255, 0.04);
    opacity: 1;
    will-change: transform, opacity;
  }

  .cpre-s17-tile.cpre-s17-crumble {
    animation: cpreS17TileCrumble 0.88s var(--s17-ease-out) forwards;
  }

  @keyframes cpreS17TileCrumble {
    0% {
      opacity: 1;
      transform: translate3d(0, 0, 0) rotate(0deg) scale(1);
    }
    35% {
      opacity: 0.92;
      transform: translate3d(var(--tx-mid), var(--ty-mid), 0) rotate(var(--rot-mid)) scale(0.92);
    }
    100% {
      opacity: 0;
      transform: translate3d(var(--tx-end), var(--ty-end), 0) rotate(var(--rot-end)) scale(0.35);
    }
  }

  /* FASE 2: PREVIA OBLIGATORIA DE 3 SLIDES (PROPÓSITO, DIFERENCIA, IMPULSO PROPIO) */
  #cpre-s17-showcase {
    position: absolute;
    inset: 0;
    z-index: 4;
    width: 100%;
    height: 100%;
    max-width: 520px;
    margin: 0 auto;
    padding: 20px 18px 26px;
    box-sizing: border-box;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    opacity: 0;
    visibility: hidden;
    transform: translateY(14px);
    transition: opacity 0.45s var(--s17-ease-out), transform 0.45s var(--s17-ease-out), visibility 0.45s ease;
  }

  #cpre-s17-showcase.cpre-s17-visible {
    opacity: 1;
    visibility: visible;
    transform: translateY(0);
  }

  .cpre-s17-progress-row {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
    padding-top: 4px;
  }

  .cpre-s17-step-bar {
    height: 4px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.14);
    overflow: hidden;
  }

  .cpre-s17-step-bar > span {
    display: block;
    height: 100%;
    width: 0%;
    background: #ffffff;
    border-radius: 999px;
    transition: width 0.35s var(--s17-ease-out);
  }

  .cpre-s17-step-bar.is-done > span,
  .cpre-s17-step-bar.is-active > span {
    width: 100%;
  }

  .cpre-s17-slide-viewport {
    position: relative;
    flex: 1;
    display: flex;
    align-items: center;
    margin: 14px 0;
    overflow: hidden;
  }

  .cpre-s17-slide-card {
    display: none;
    width: 100%;
    background: linear-gradient(170deg, #131822 0%, #0b0e14 100%);
    border: 1px solid var(--s17-border-strong);
    border-radius: 26px;
    padding: 16px 16px 22px;
    box-sizing: border-box;
    box-shadow: 0 26px 60px rgba(0, 0, 0, 0.72);
    animation: cpreS17SlideIn 0.38s var(--s17-ease-spring);
  }

  .cpre-s17-slide-card.is-active {
    display: block;
  }

  @keyframes cpreS17SlideIn {
    from {
      opacity: 0;
      transform: translateX(18px) scale(0.985);
    }
    to {
      opacity: 1;
      transform: translateX(0) scale(1);
    }
  }

  .cpre-s17-slide-visual {
    width: 100%;
    aspect-ratio: 16 / 9;
    border-radius: 18px;
    overflow: hidden;
    border: 1px solid rgba(255, 255, 255, 0.09);
    background: #07090e;
    margin-bottom: 16px;
  }

  .cpre-s17-slide-visual svg {
    width: 100%;
    height: 100%;
    display: block;
  }

  .cpre-s17-slide-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #e2e8f0;
    background: rgba(255, 255, 255, 0.07);
    border: 1px solid rgba(255, 255, 255, 0.12);
    padding: 5px 10px;
    border-radius: 999px;
    margin-bottom: 10px;
  }

  .cpre-s17-slide-heading {
    margin: 0 0 8px;
    font-size: 22px;
    line-height: 1.2;
    font-weight: 800;
    letter-spacing: -0.02em;
    color: #ffffff;
  }

  .cpre-s17-slide-body {
    margin: 0 0 14px;
    font-size: 14px;
    line-height: 1.56;
    color: #b4becb;
  }

  .cpre-s17-slide-points {
    display: flex;
    flex-direction: column;
    gap: 7px;
    padding-top: 10px;
    border-top: 1px solid rgba(255, 255, 255, 0.08);
  }

  .cpre-s17-point {
    display: flex;
    align-items: center;
    gap: 9px;
    font-size: 12.5px;
    font-weight: 600;
    color: #e2e8f0;
  }

  .cpre-s17-point-mark {
    width: 18px;
    height: 18px;
    border-radius: 6px;
    background: rgba(255, 255, 255, 0.1);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 11px;
    color: #ffffff;
    flex-shrink: 0;
  }

  .cpre-s17-nav-row {
    display: flex;
    align-items: center;
    gap: 10px;
  }

  .cpre-s17-ghost-btn {
    border: 1px solid var(--s17-border-strong);
    background: rgba(255, 255, 255, 0.05);
    color: #e2e8f0;
    border-radius: 16px;
    padding: 15px 16px;
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
    transition: background 0.18s ease, opacity 0.18s ease;
  }

  .cpre-s17-ghost-btn:disabled {
    opacity: 0.35;
    cursor: default;
  }

  /* PÍLDORA DISCRETA EN INICIO PARA VOLVER A ABRIR LA EXPERIENCIA */
  #cpre-s17-replay-pill {
    position: fixed;
    right: 14px;
    bottom: 74px;
    z-index: 900;
    border: 1px solid rgba(255, 255, 255, 0.16);
    background: #0d1016;
    color: #ffffff;
    border-radius: 999px;
    padding: 8px 14px;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.02em;
    display: inline-flex;
    align-items: center;
    gap: 7px;
    box-shadow: 0 10px 24px rgba(10, 14, 24, 0.28);
    cursor: pointer;
  }

  #cpre-s17-replay-pill .s17-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #38bdf8;
  }
</style>
"""

STAGE17_HTML_AND_JS = r"""
<div id="cpre-s17-overlay" role="dialog" aria-modal="true" aria-label="Bienvenida C-PRE">
  <div id="cpre-s17-shatter-grid" aria-hidden="true"></div>

  <!-- PANTALLA 1: WELCOME NEGRO FLOTANTE -->
  <section id="cpre-s17-welcome-stage">
    <div class="cpre-s17-topbar">
      <span class="cpre-s17-wordmark"><span class="cpre-s17-wordmark-dot"></span>C-PRE STUDIO</span>
      <span class="cpre-s17-edition-tag">STANDARD 2026</span>
    </div>

    <div class="cpre-s17-hero-card">
      <div class="cpre-s17-media-shell">
        <img id="cpre-s17-hero-img" alt="C-PRE Welcome" style="display:none;" />
        <canvas id="cpre-s17-hero-canvas" width="960" height="600"></canvas>
        <span class="cpre-s17-media-badge">WELCOME · SISTEMA ACTIVO</span>
      </div>
      <div class="cpre-s17-hero-copy">
        <span class="cpre-s17-kicker">Plataforma de Crecimiento Comercial</span>
        <h1 class="cpre-s17-title">Bienvenido a C-PRE</h1>
        <p class="cpre-s17-subtitle">
          Arquitectura creativa, dirección visual y estrategia lista para construir presencia de nivel internacional.
        </p>
      </div>
    </div>

    <div class="cpre-s17-welcome-footer">
      <button type="button" id="cpre-s17-enter-btn" class="cpre-s17-primary-btn">
        <span>Explorar plataforma</span>
        <span aria-hidden="true">→</span>
      </button>
      <div class="cpre-s17-hint">Toca para desplegar la vista previa del sistema</div>
    </div>
  </section>

  <!-- PANTALLA 2: PREVIA OBLIGATORIA DE 3 PILARES -->
  <section id="cpre-s17-showcase" aria-label="Vista previa de funciones">
    <div>
      <div class="cpre-s17-topbar" style="margin-bottom:10px;">
        <span class="cpre-s17-wordmark"><span class="cpre-s17-wordmark-dot"></span>VISIÓN DEL SISTEMA</span>
        <span id="cpre-s17-step-counter" class="cpre-s17-edition-tag">01 / 03</span>
      </div>
      <div class="cpre-s17-progress-row">
        <div class="cpre-s17-step-bar is-active" data-step-bar="0"><span></span></div>
        <div class="cpre-s17-step-bar" data-step-bar="1"><span></span></div>
        <div class="cpre-s17-step-bar" data-step-bar="2"><span></span></div>
      </div>
    </div>

    <div class="cpre-s17-slide-viewport" id="cpre-s17-swipe-area">
      <!-- SLIDE 1: PARA QUÉ SIRVE -->
      <article class="cpre-s17-slide-card is-active" data-slide-index="0">
        <div class="cpre-s17-slide-visual">
          <svg viewBox="0 0 640 360" xmlns="http://www.w3.org/2000/svg">
            <defs>
              <linearGradient id="s17g1" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stop-color="#172554"/>
                <stop offset="100%" stop-color="#090d16"/>
              </linearGradient>
            </defs>
            <rect width="640" height="360" fill="url(#s17g1)"/>
            <rect x="44" y="42" width="552" height="276" rx="20" fill="#0d1320" stroke="rgba(255,255,255,0.14)"/>
            <rect x="72" y="72" width="210" height="12" rx="6" fill="#3b82f6"/>
            <rect x="72" y="98" width="320" height="22" rx="8" fill="#ffffff"/>
            <rect x="72" y="132" width="260" height="12" rx="6" fill="rgba(255,255,255,0.28)"/>
            <rect x="72" y="176" width="154" height="110" rx="14" fill="#151e30" stroke="rgba(255,255,255,0.12)"/>
            <rect x="242" y="176" width="154" height="110" rx="14" fill="#151e30" stroke="rgba(255,255,255,0.12)"/>
            <rect x="412" y="176" width="154" height="110" rx="14" fill="#1d4ed8"/>
            <circle cx="102" cy="208" r="12" fill="#38bdf8"/>
            <circle cx="272" cy="208" r="12" fill="#f43f5e"/>
            <circle cx="442" cy="208" r="12" fill="#ffffff"/>
          </svg>
        </div>
        <span class="cpre-s17-slide-pill">01 · PARA QUÉ SIRVE</span>
        <h2 class="cpre-s17-slide-heading">Un centro de mando para crear, ordenar y lanzar</h2>
        <p class="cpre-s17-slide-body">
          C-PRE reúne en un mismo entorno la dirección visual de tus piezas, ideas de retención y guía estratégica para que cada publicación tenga intención comercial real.
        </p>
        <div class="cpre-s17-slide-points">
          <div class="cpre-s17-point"><span class="cpre-s17-point-mark">✓</span><span>Estudio visual para piezas listas con contraste limpio</span></div>
          <div class="cpre-s17-point"><span class="cpre-s17-point-mark">✓</span><span>Estructura de ganchos y planes sin improvisar</span></div>
        </div>
      </article>

      <!-- SLIDE 2: CUÁL ES LA DIFERENCIA -->
      <article class="cpre-s17-slide-card" data-slide-index="1">
        <div class="cpre-s17-slide-visual">
          <svg viewBox="0 0 640 360" xmlns="http://www.w3.org/2000/svg">
            <defs>
              <linearGradient id="s17g2" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stop-color="#1e1b4b"/>
                <stop offset="100%" stop-color="#090b10"/>
              </linearGradient>
            </defs>
            <rect width="640" height="360" fill="url(#s17g2)"/>
            <g stroke="rgba(255,255,255,0.08)" stroke-width="1">
              <line x1="160" y1="0" x2="160" y2="360"/>
              <line x1="320" y1="0" x2="320" y2="360"/>
              <line x1="480" y1="0" x2="480" y2="360"/>
              <line x1="0" y1="120" x2="640" y2="120"/>
              <line x1="0" y1="240" x2="640" y2="240"/>
            </g>
            <rect x="96" y="64" width="448" height="232" rx="22" fill="#0f141f" stroke="rgba(255,255,255,0.2)"/>
            <rect x="128" y="96" width="180" height="168" rx="16" fill="#ffffff"/>
            <rect x="148" y="120" width="96" height="12" rx="6" fill="#090d16"/>
            <rect x="148" y="144" width="136" height="10" rx="5" fill="#64748b"/>
            <rect x="148" y="216" width="110" height="28" rx="8" fill="#0f172a"/>
            <rect x="332" y="96" width="180" height="76" rx="14" fill="#182032" stroke="rgba(255,255,255,0.12)"/>
            <rect x="332" y="188" width="180" height="76" rx="14" fill="#182032" stroke="rgba(255,255,255,0.12)"/>
          </svg>
        </div>
        <span class="cpre-s17-slide-pill">02 · CUÁL ES LA DIFERENCIA</span>
        <h2 class="cpre-s17-slide-heading">Criterio de producto real, no relleno genérico</h2>
        <p class="cpre-s17-slide-body">
          En lugar de entregarte pantallas recargadas que parecen hechas en serie, cada bloque prioriza claridad, jerarquía visual y velocidad de ejecución.
        </p>
        <div class="cpre-s17-slide-points">
          <div class="cpre-s17-point"><span class="cpre-s17-point-mark">✓</span><span>Diseño modular pensado para marcas y creadores serios</span></div>
          <div class="cpre-s17-point"><span class="cpre-s17-point-mark">✓</span><span>Flujo directo desde la idea hasta el borrador guardado</span></div>
        </div>
      </article>

      <!-- SLIDE 3: APOYO Y CRECIMIENTO PROPIO -->
      <article class="cpre-s17-slide-card" data-slide-index="2">
        <div class="cpre-s17-slide-visual">
          <svg viewBox="0 0 640 360" xmlns="http://www.w3.org/2000/svg">
            <defs>
              <linearGradient id="s17g3" x1="0" y1="1" x2="1" y2="0">
                <stop offset="0%" stop-color="#06080d"/>
                <stop offset="100%" stop-color="#172033"/>
              </linearGradient>
            </defs>
            <rect width="640" height="360" fill="url(#s17g3)"/>
            <rect x="130" y="210" width="76" height="96" rx="14" fill="rgba(255,255,255,0.14)"/>
            <rect x="232" y="168" width="76" height="138" rx="14" fill="rgba(255,255,255,0.28)"/>
            <rect x="334" y="120" width="76" height="186" rx="14" fill="rgba(255,255,255,0.52)"/>
            <rect x="436" y="64" width="76" height="242" rx="14" fill="#ffffff"/>
            <path d="M150 185 L268 142 L372 96 L474 44" stroke="#38bdf8" stroke-width="5" fill="none" stroke-linecap="round"/>
            <circle cx="474" cy="44" r="9" fill="#38bdf8"/>
          </svg>
        </div>
        <span class="cpre-s17-slide-pill">03 · IMPULSO PROPIO</span>
        <h2 class="cpre-s17-slide-heading">Apoya esta aplicación por ti mismo</h2>
        <p class="cpre-s17-slide-body">
          Apoya esta aplicación: no lo hagas por compromiso ni por nadie más. Hazlo por ti mismo, para construir disciplina, elevar tu nivel y avanzar con herramientas propias.
        </p>
        <div class="cpre-s17-slide-points">
          <div class="cpre-s17-point"><span class="cpre-s17-point-mark">✓</span><span>Tu progreso y tus piezas quedan guardadas en tu espacio</span></div>
          <div class="cpre-s17-point"><span class="cpre-s17-point-mark">✓</span><span>Evolución continua etapa por etapa</span></div>
        </div>
      </article>
    </div>

    <div class="cpre-s17-nav-row">
      <button type="button" id="cpre-s17-prev-btn" class="cpre-s17-ghost-btn" disabled>Anterior</button>
      <button type="button" id="cpre-s17-next-btn" class="cpre-s17-primary-btn" style="flex:1;">
        <span id="cpre-s17-next-label">Siguiente</span>
        <span aria-hidden="true">→</span>
      </button>
    </div>
  </section>
</div>

<script id="cpre-stage17-runtime">
(function () {
  if (window.__cpreStage17Booted) return;
  window.__cpreStage17Booted = true;

  var CUSTOM_WELCOME_IMG = __STAGE17_IMG_JSON__;
  var SESSION_KEY = "cpre_s17_completed_v1";
  var currentSlide = 0;
  var totalSlides = 3;
  var isTransitioning = false;

  // Neutraliza el modal anterior genérico si existe para evitar choques visuales
  window.cpreOpenWelcomeModal = function () {
    if (window.cpreLaunchStage17Experience) {
      window.cpreLaunchStage17Experience(true);
    }
  };

  function drawStudioWelcomeCanvas() {
    var canvas = document.getElementById("cpre-s17-hero-canvas");
    var imgEl = document.getElementById("cpre-s17-hero-img");
    if (!canvas) return;

    if (CUSTOM_WELCOME_IMG && imgEl) {
      imgEl.src = CUSTOM_WELCOME_IMG;
      imgEl.style.display = "block";
      canvas.style.display = "none";
      return;
    }

    var ctx = canvas.getContext("2d");
    if (!ctx) return;
    var w = canvas.width;
    var h = canvas.height;

    var bg = ctx.createLinearGradient(0, 0, w, h);
    bg.addColorStop(0, "#05070c");
    bg.addColorStop(0.55, "#0d1322");
    bg.addColorStop(1, "#050609");
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, w, h);

    // Resplandor arquitectónico controlado
    var glow = ctx.createRadialGradient(w * 0.5, h * 0.42, 20, w * 0.5, h * 0.42, 340);
    glow.addColorStop(0, "rgba(59, 130, 246, 0.28)");
    glow.addColorStop(0.6, "rgba(15, 23, 42, 0.08)");
    glow.addColorStop(1, "rgba(0, 0, 0, 0)");
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, w, h);

    // Cuadrícula técnica sutil
    ctx.strokeStyle = "rgba(255, 255, 255, 0.06)";
    ctx.lineWidth = 1;
    for (var x = 60; x < w; x += 60) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, h);
      ctx.stroke();
    }
    for (var y = 60; y < h; y += 60) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
      ctx.stroke();
    }

    // Tarjetas flotantes de estudio en perspectiva limpia
    ctx.fillStyle = "rgba(255, 255, 255, 0.05)";
    ctx.strokeStyle = "rgba(255, 255, 255, 0.16)";
    ctx.lineWidth = 1.5;
    roundRect(ctx, 130, 125, 230, 310, 24, true, true);
    roundRect(ctx, 600, 145, 230, 290, 24, true, true);

    // Monolito central C-PRE
    var coreGrad = ctx.createLinearGradient(310, 80, 650, 490);
    coreGrad.addColorStop(0, "#182236");
    coreGrad.addColorStop(1, "#090d16");
    ctx.fillStyle = coreGrad;
    ctx.strokeStyle = "rgba(255, 255, 255, 0.32)";
    ctx.lineWidth = 2;
    roundRect(ctx, 305, 88, 350, 390, 30, true, true);

    // Emblema tipográfico central
    ctx.fillStyle = "#ffffff";
    ctx.font = "800 58px 'Plus Jakarta Sans', 'Inter', sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("C-PRE", w * 0.5, 268);

    ctx.fillStyle = "#93c5fd";
    ctx.font = "700 17px 'Plus Jakarta Sans', 'Inter', sans-serif";
    ctx.fillText("MARKETING & CREATIVE OS", w * 0.5, 306);

    // Barra inferior de métricas simuladas
    ctx.fillStyle = "rgba(255, 255, 255, 0.12)";
    roundRect(ctx, 355, 352, 250, 12, 6, true, false);
    ctx.fillStyle = "#38bdf8";
    roundRect(ctx, 355, 352, 178, 12, 6, true, false);
  }

  function roundRect(ctx, x, y, width, height, radius, fill, stroke) {
    ctx.beginPath();
    ctx.moveTo(x + radius, y);
    ctx.lineTo(x + width - radius, y);
    ctx.quadraticCurveTo(x + width, y, x + width, y + radius);
    ctx.lineTo(x + width, y + height - radius);
    ctx.quadraticCurveTo(x + width, y + height, x + width - radius, y + height);
    ctx.lineTo(x + radius, y + height);
    ctx.quadraticCurveTo(x, y + height, x, y + height - radius);
    ctx.lineTo(x, y + radius);
    ctx.quadraticCurveTo(x, y, x + radius, y);
    ctx.closePath();
    if (fill) ctx.fill();
    if (stroke) ctx.stroke();
  }

  function buildShatterGrid() {
    var grid = document.getElementById("cpre-s17-shatter-grid");
    if (!grid) return;
    grid.innerHTML = "";
    var cols = 6;
    var rows = 10;
    for (var r = 0; r < rows; r++) {
      for (var c = 0; c < cols; c++) {
        var tile = document.createElement("div");
        tile.className = "cpre-s17-tile";
        var distFromCenter = Math.hypot(c - (cols - 1) / 2, r - (rows - 1) / 2);
        var delay = (distFromCenter * 0.032) + (Math.random() * 0.08);
        var dirX = (c - (cols - 1) / 2) * (16 + Math.random() * 18);
        var dirY = 45 + r * 14 + Math.random() * 40;
        var rot = (Math.random() - 0.5) * 48;

        tile.style.animationDelay = delay.toFixed(3) + "s";
        tile.style.setProperty("--tx-mid", (dirX * 0.35).toFixed(1) + "px");
        tile.style.setProperty("--ty-mid", (dirY * 0.25).toFixed(1) + "px");
        tile.style.setProperty("--rot-mid", (rot * 0.35).toFixed(1) + "deg");
        tile.style.setProperty("--tx-end", dirX.toFixed(1) + "px");
        tile.style.setProperty("--ty-end", dirY.toFixed(1) + "px");
        tile.style.setProperty("--rot-end", rot.toFixed(1) + "deg");
        grid.appendChild(tile);
      }
    }
  }

  function triggerWelcomeCrumble() {
    if (isTransitioning) return;
    isTransitioning = true;

    var welcomeStage = document.getElementById("cpre-s17-welcome-stage");
    var grid = document.getElementById("cpre-s17-shatter-grid");
    var showcase = document.getElementById("cpre-s17-showcase");

    buildShatterGrid();
    if (grid) {
      grid.classList.add("cpre-s17-active");
      var tiles = grid.querySelectorAll(".cpre-s17-tile");
      for (var i = 0; i < tiles.length; i++) {
        tiles[i].classList.add("cpre-s17-crumble");
      }
    }

    if (welcomeStage) {
      welcomeStage.classList.add("cpre-s17-crumbling");
    }

    setTimeout(function () {
      if (welcomeStage) welcomeStage.style.display = "none";
      setSlide(0);
      if (showcase) showcase.classList.add("cpre-s17-visible");
    }, 340);

    setTimeout(function () {
      if (grid) grid.classList.remove("cpre-s17-active");
      isTransitioning = false;
    }, 1050);
  }

  function setSlide(index) {
    currentSlide = Math.max(0, Math.min(totalSlides - 1, index));
    var cards = document.querySelectorAll(".cpre-s17-slide-card");
    var bars = document.querySelectorAll("[data-step-bar]");
    var counter = document.getElementById("cpre-s17-step-counter");
    var prevBtn = document.getElementById("cpre-s17-prev-btn");
    var nextLabel = document.getElementById("cpre-s17-next-label");

    for (var i = 0; i < cards.length; i++) {
      cards[i].classList.toggle("is-active", i === currentSlide);
    }
    for (var j = 0; j < bars.length; j++) {
      bars[j].classList.toggle("is-done", j < currentSlide);
      bars[j].classList.toggle("is-active", j === currentSlide);
    }
    if (counter) {
      counter.textContent = "0" + (currentSlide + 1) + " / 0" + totalSlides;
    }
    if (prevBtn) {
      prevBtn.disabled = currentSlide === 0;
    }
    if (nextLabel) {
      nextLabel.textContent = currentSlide === totalSlides - 1 ? "Entrar al espacio" : "Siguiente";
    }
  }

  function finishExperience() {
    var overlay = document.getElementById("cpre-s17-overlay");
    if (overlay) overlay.classList.add("cpre-s17-hidden");
    document.body.classList.remove("cpre-s17-locked");
    try {
      sessionStorage.setItem(SESSION_KEY, "1");
    } catch (e) {}
    ensureReplayPill();
  }

  window.cpreLaunchStage17Experience = function (forceRestart) {
    var overlay = document.getElementById("cpre-s17-overlay");
    var welcomeStage = document.getElementById("cpre-s17-welcome-stage");
    var showcase = document.getElementById("cpre-s17-showcase");
    if (!overlay) return;

    if (forceRestart) {
      if (welcomeStage) {
        welcomeStage.style.display = "flex";
        welcomeStage.classList.remove("cpre-s17-crumbling");
      }
      if (showcase) showcase.classList.remove("cpre-s17-visible");
      setSlide(0);
    }

    drawStudioWelcomeCanvas();
    overlay.classList.remove("cpre-s17-hidden");
    document.body.classList.add("cpre-s17-locked");
  };

  function ensureReplayPill() {
    var isHome = window.location.pathname === "/" || window.location.pathname === "/inicio";
    if (!isHome) return;
    if (document.getElementById("cpre-s17-replay-pill")) return;

    var pill = document.createElement("button");
    pill.id = "cpre-s17-replay-pill";
    pill.type = "button";
    pill.innerHTML = '<span class="s17-dot"></span><span>Welcome C-PRE</span>';
    pill.addEventListener("click", function () {
      window.cpreLaunchStage17Experience(true);
    });
    document.body.appendChild(pill);
  }

  function initStage17() {
    var enterBtn = document.getElementById("cpre-s17-enter-btn");
    var prevBtn = document.getElementById("cpre-s17-prev-btn");
    var nextBtn = document.getElementById("cpre-s17-next-btn");
    var swipeArea = document.getElementById("cpre-s17-swipe-area");

    if (enterBtn) enterBtn.addEventListener("click", triggerWelcomeCrumble);
    if (prevBtn) {
      prevBtn.addEventListener("click", function () {
        if (currentSlide > 0) setSlide(currentSlide - 1);
      });
    }
    if (nextBtn) {
      nextBtn.addEventListener("click", function () {
        if (currentSlide < totalSlides - 1) {
          setSlide(currentSlide + 1);
        } else {
          finishExperience();
        }
      });
    }

    // Soporte táctil para deslizar las tarjetas con el pulgar
    var touchStartX = 0;
    if (swipeArea) {
      swipeArea.addEventListener("touchstart", function (e) {
        if (e.touches && e.touches[0]) touchStartX = e.touches[0].clientX;
      }, { passive: true });

      swipeArea.addEventListener("touchend", function (e) {
        if (!e.changedTouches || !e.changedTouches[0]) return;
        var deltaX = e.changedTouches[0].clientX - touchStartX;
        if (deltaX < -42 && currentSlide < totalSlides - 1) {
          setSlide(currentSlide + 1);
        } else if (deltaX > 42 && currentSlide > 0) {
          setSlide(currentSlide - 1);
        }
      }, { passive: true });
    }

    var alreadyCompleted = false;
    try {
      alreadyCompleted = sessionStorage.getItem(SESSION_KEY) === "1";
    } catch (e) {}

    var isHomeRoute = window.location.pathname === "/" || window.location.pathname === "/inicio";
    if (isHomeRoute && !alreadyCompleted) {
      window.cpreLaunchStage17Experience(true);
    } else {
      var overlay = document.getElementById("cpre-s17-overlay");
      if (overlay) overlay.classList.add("cpre-s17-hidden");
      ensureReplayPill();
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initStage17);
  } else {
    initStage17();
  }
})();
</script>
"""


def _stage17_render_bundle() -> str:
    import json as _s17_json
    img_json = _s17_json.dumps(STAGE17_WELCOME_IMAGE_URL or "")
    return STAGE17_CSS + "\n" + STAGE17_HTML_AND_JS.replace("__STAGE17_IMG_JSON__", img_json)


@app.route("/api/stage17/status", methods=["GET"])
def _stage17_status_endpoint():
    return _s17_jsonify({
        "ok": True,
        "stage": 17,
        "feature": "obsidian_floating_welcome_shatter_preview",
        "enabled": STAGE17_ENABLED,
    })


@app.after_request
def _stage17_inject_welcome_experience(response):
    if not STAGE17_ENABLED:
        return response
    try:
        if (
            response.status_code == 200
            and not response.direct_passthrough
            and "text/html" in (response.content_type or "")
            and not _s17_request.path.startswith("/api/")
        ):
            html = response.get_data(as_text=True)
            if "cpre-stage17-styles" not in html and "</body>" in html:
                bundle = _stage17_render_bundle()
                html = _s17_re.sub(r"</body>", lambda _: bundle + "\n</body>", html, count=1, flags=_s17_re.IGNORECASE)
                response.set_data(html)
    except Exception:
        pass
    return response
# --- RESPALDO DE SESIÓN EN CACHÉ DEL NAVEGADOR (LOCALSTORAGE) ---
import re as _re_ls
from flask import request as _req_ls

_SESSION_CACHE_JS = r"""
<script id="cpre-session-cache-guard">
(function () {
  if (window.__cpreSessionCacheInstalled) return;
  window.__cpreSessionCacheInstalled = true;

  var STORAGE_KEY = "cpre_auth_session_cache_v1";

  function readCache() {
    try {
      var raw = localStorage.getItem(STORAGE_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch (e) {
      return null;
    }
  }

  function writeCache(payload) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
    } catch (e) {}
  }

  // Detecta si la página ya está autenticada (por sesión activa o elementos del panel)
  function isAuthenticatedNow() {
    var bodyText = (document.body && document.body.innerText) || "";
    var hasLogout = /cerrar\s*sesi[oó]n|salir|mi\s*cuenta|perfil/i.test(bodyText)
      && !/iniciar\s*sesi[oó]n\s*para\s*continuar|contrase[ñn]a\s*requerida/i.test(bodyText);
    return Boolean(window.__CPRE_USER__ || window.CPRE_USER || hasLogout);
  }

  // Guarda en caché cuando hay sesión activa
  function syncSessionCache() {
    if (isAuthenticatedNow()) {
      writeCache({
        savedAt: Date.now(),
        path: window.location.pathname,
        user: window.__CPRE_USER__ || window.CPRE_USER || true
      });
    }
  }

  // Si cae en una vista de login teniendo caché guardada, intenta restaurar/enviar sesión
  function tryRestoreIfOnLogin() {
    var cached = readCache();
    if (!cached || !cached.user) return;

    var path = window.location.pathname.toLowerCase();
    var isLoginPage = path.indexOf("login") !== -1 || path.indexOf("iniciar") !== -1;
    if (!isLoginPage) return;

    // Si hay un formulario con campos guardados por el navegador o token, lo apoya
    var form = document.querySelector("form");
    if (!form) return;

    var userInput = form.querySelector('input[type="text"], input[type="email"], input[name*="user"], input[name*="email"]');
    var passInput = form.querySelector('input[type="password"]');
    if (userInput && passInput && userInput.value && passInput.value && !form.dataset.cpreAutoSubmitted) {
      form.dataset.cpreAutoSubmitted = "1";
      setTimeout(function () {
        try { form.submit(); } catch (e) {}
      }, 250);
    }
  }

  function boot() {
    syncSessionCache();
    tryRestoreIfOnLogin();
    setTimeout(syncSessionCache, 800);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
</script>
"""

@app.after_request
def _inyectar_cache_sesion(response):
    try:
        if (
            response.status_code == 200
            and not response.direct_passthrough
            and "text/html" in (response.content_type or "")
            and not _req_ls.path.startswith("/api/")
        ):
            html = response.get_data(as_text=True)
            if "cpre-session-cache-guard" not in html and "</body>" in html:
                html = _re_ls.sub(
                    r"</body>",
                    lambda _: _SESSION_CACHE_JS + "\n</body>",
                    html,
                    count=1,
                    flags=_re_ls.IGNORECASE,
                )
                response.set_data(html)
    except Exception:
        pass
    return response
# ==============================================================================
# ETAPA 2 (STAGE 18) — ESTILO KAKAO, SUPERFICIES LIMPIAS Y PROFUNDIDAD FLOTANTE
# ==============================================================================
import re as _s18_re
from flask import jsonify as _s18_jsonify, request as _s18_request

STAGE18_ENABLED = True

STAGE18_CSS = r"""
<style id="cpre-stage18-kakao-depth">
  :root {
    --s18-bg-canvas: #f4f5f7;
    --s18-bg-surface: #ffffff;
    --s18-bg-subtle: #eef1f5;
    --s18-ink-primary: #191919;
    --s18-ink-secondary: #5c6470;
    --s18-ink-muted: #8b95a1;
    --s18-kakao-yellow: #fee500;
    --s18-kakao-yellow-press: #f5dc00;
    --s18-kakao-brown: #3c1e1e;
    --s18-border-hairline: rgba(25, 25, 25, 0.08);
    --s18-border-card: rgba(25, 25, 25, 0.11);
    --s18-shadow-float-sm: 0 6px 18px rgba(15, 23, 42, 0.06), 0 1px 3px rgba(15, 23, 42, 0.04);
    --s18-shadow-float-md: 0 16px 36px rgba(15, 23, 42, 0.10), 0 4px 10px rgba(15, 23, 42, 0.05);
    --s18-shadow-float-lg: 0 24px 54px rgba(15, 23, 42, 0.15), 0 8px 18px rgba(15, 23, 42, 0.07);
    --s18-radius-card: 22px;
    --s18-radius-control: 14px;
    --s18-radius-pill: 999px;
    --s18-ease: cubic-bezier(0.22, 1, 0.36, 1);
  }

  /* Base limpia estilo producto internacional / Kakao */
  body:not(.cpre-s17-locked) {
    background-color: var(--s18-bg-canvas) !important;
    color: var(--s18-ink-primary) !important;
    font-family: "Plus Jakarta Sans", "Pretendard", "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
    letter-spacing: -0.012em;
    -webkit-font-smoothing: antialiased;
  }

  /* Contenedores principales y secciones con aire y orden */
  body:not(.cpre-s17-locked) main,
  body:not(.cpre-s17-locked) .container,
  body:not(.cpre-s17-locked) .main-content,
  body:not(.cpre-s17-locked) [class*="content"],
  body:not(.cpre-s17-locked) [class*="section"] {
    max-width: 100%;
    box-sizing: border-box;
  }

  /* Tarjetas flotantes con elevación limpia y borde sutil */
  body:not(.cpre-s17-locked) .card,
  body:not(.cpre-s17-locked) [class*="card"],
  body:not(.cpre-s17-locked) [class*="panel"],
  body:not(.cpre-s17-locked) [class*="box"],
  body:not(.cpre-s17-locked) [class*="tile"] {
    background-color: var(--s18-bg-surface);
    border: 1px solid var(--s18-border-card);
    border-radius: var(--s18-radius-card);
    box-shadow: var(--s18-shadow-float-sm);
    transition: transform 0.24s var(--s18-ease), box-shadow 0.24s var(--s18-ease), border-color 0.24s ease;
  }

  /* Evita aplicar sombra flotante blanca encima de nuestra escena oscura de Stage 17 */
  #cpre-s17-overlay,
  #cpre-s17-overlay * {
    box-shadow: none;
  }
  #cpre-s17-overlay .cpre-s17-hero-card,
  #cpre-s17-overlay .cpre-s17-slide-card {
    box-shadow: 0 28px 64px rgba(0, 0, 0, 0.78);
  }

  /* Elevación flotante al tocar o pasar por encima en tarjetas interactivas */
  @media (hover: hover) {
    body:not(.cpre-s17-locked) .card:hover,
    body:not(.cpre-s17-locked) [class*="card"]:hover {
      transform: translateY(-3px);
      box-shadow: var(--s18-shadow-float-md);
      border-color: rgba(25, 25, 25, 0.18);
    }
  }

  body:not(.cpre-s17-locked) .card:active,
  body:not(.cpre-s17-locked) [class*="card"]:active {
    transform: translateY(-1px) scale(0.992);
  }

  /* Encabezados y barras superiores estilo Kakao (limpios, definidos y firmes) */
  body:not(.cpre-s17-locked) header,
  body:not(.cpre-s17-locked) nav,
  body:not(.cpre-s17-locked) [class*="header"],
  body:not(.cpre-s17-locked) [class*="navbar"],
  body:not(.cpre-s17-locked) [class*="topbar"] {
    background: rgba(255, 255, 255, 0.92);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border-bottom: 1px solid var(--s18-border-hairline);
    box-shadow: 0 4px 18px rgba(15, 23, 42, 0.04);
  }

  /* Barra inferior flotante tipo app nativa */
  body:not(.cpre-s17-locked) [class*="bottom-nav"],
  body:not(.cpre-s17-locked) [class*="tab-bar"],
  body:not(.cpre-s17-locked) footer[class*="nav"] {
    background: rgba(255, 255, 255, 0.95);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border-top: 1px solid var(--s18-border-hairline);
    box-shadow: 0 -8px 28px rgba(15, 23, 42, 0.08);
  }

  /* Botones principales con peso táctil Kakao + profundidad */
  body:not(.cpre-s17-locked) button,
  body:not(.cpre-s17-locked) .btn,
  body:not(.cpre-s17-locked) [role="button"] {
    border-radius: var(--s18-radius-control);
    font-weight: 700;
    letter-spacing: -0.01em;
    transition: transform 0.16s var(--s18-ease), box-shadow 0.2s var(--s18-ease), background-color 0.18s ease;
  }

  body:not(.cpre-s17-locked) button:active,
  body:not(.cpre-s17-locked) .btn:active,
  body:not(.cpre-s17-locked) [role="button"]:active {
    transform: scale(0.97);
  }

  /* Botón de acción destacado estilo Kakao */
  .cpre-s18-btn-kakao {
    background: var(--s18-kakao-yellow) !important;
    color: var(--s18-kakao-brown) !important;
    border: 1px solid rgba(60, 30, 30, 0.12) !important;
    box-shadow: 0 8px 20px rgba(254, 229, 0, 0.28) !important;
  }

  .cpre-s18-btn-kakao:hover {
    background: var(--s18-kakao-yellow-press) !important;
    box-shadow: 0 12px 24px rgba(254, 229, 0, 0.36) !important;
  }

  /* Campos de entrada limpios y legibles */
  body:not(.cpre-s17-locked) input,
  body:not(.cpre-s17-locked) textarea,
  body:not(.cpre-s17-locked) select {
    background-color: var(--s18-bg-surface);
    color: var(--s18-ink-primary);
    border: 1px solid var(--s18-border-card);
    border-radius: var(--s18-radius-control);
    box-shadow: inset 0 1px 2px rgba(15, 23, 42, 0.04);
    transition: border-color 0.18s ease, box-shadow 0.18s ease;
  }

  body:not(.cpre-s17-locked) input:focus,
  body:not(.cpre-s17-locked) textarea:focus,
  body:not(.cpre-s17-locked) select:focus {
    outline: none;
    border-color: #191919;
    box-shadow: 0 0 0 3px rgba(25, 25, 25, 0.09);
  }

  /* Micro-widget flotante de estado de arquitectura Kakao / Comercial */
  #cpre-s18-float-badge {
    position: fixed;
    left: 14px;
    bottom: 74px;
    z-index: 890;
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 7px 12px;
    border-radius: var(--s18-radius-pill);
    background: #ffffff;
    color: var(--s18-ink-primary);
    border: 1px solid var(--s18-border-card);
    box-shadow: var(--s18-shadow-float-md);
    font-size: 11.5px;
    font-weight: 700;
    cursor: pointer;
    user-select: none;
    transition: transform 0.2s var(--s18-ease), box-shadow 0.2s var(--s18-ease);
  }

  #cpre-s18-float-badge:hover {
    transform: translateY(-2px);
    box-shadow: var(--s18-shadow-float-lg);
  }

  #cpre-s18-float-badge .s18-badge-chip {
    background: var(--s18-kakao-yellow);
    color: var(--s18-kakao-brown);
    font-size: 10px;
    font-weight: 800;
    padding: 2px 7px;
    border-radius: var(--s18-radius-pill);
    letter-spacing: 0.04em;
  }

  /* Panel flotante limpio para inspeccionar niveles de profundidad y estilo */
  #cpre-s18-depth-drawer {
    position: fixed;
    left: 14px;
    right: 14px;
    bottom: 124px;
    max-width: 440px;
    z-index: 950;
    background: var(--s18-bg-surface);
    color: var(--s18-ink-primary);
    border: 1px solid var(--s18-border-card);
    border-radius: var(--s18-radius-card);
    box-shadow: var(--s18-shadow-float-lg);
    padding: 16px;
    display: none;
    animation: cpreS18PopUp 0.24s var(--s18-ease);
  }

  #cpre-s18-depth-drawer.is-open {
    display: block;
  }

  @keyframes cpreS18PopUp {
    from {
      opacity: 0;
      transform: translateY(10px) scale(0.98);
    }
    to {
      opacity: 1;
      transform: translateY(0) scale(1);
    }
  }

  .cpre-s18-drawer-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 10px;
  }

  .cpre-s18-drawer-title {
    margin: 0;
    font-size: 14px;
    font-weight: 800;
    color: var(--s18-ink-primary);
  }

  .cpre-s18-drawer-close {
    border: 1px solid var(--s18-border-card);
    background: var(--s18-bg-subtle);
    color: var(--s18-ink-primary);
    width: 28px;
    height: 28px;
    border-radius: 999px;
    font-size: 13px;
    font-weight: 700;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
  }

  .cpre-s18-drawer-desc {
    margin: 0 0 12px;
    font-size: 12.5px;
    line-height: 1.48;
    color: var(--s18-ink-secondary);
  }

  .cpre-s18-depth-options {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
  }

  .cpre-s18-depth-opt {
    padding: 9px 8px;
    border-radius: 12px;
    border: 1px solid var(--s18-border-card);
    background: var(--s18-bg-subtle);
    color: var(--s18-ink-primary);
    font-size: 11.5px;
    font-weight: 700;
    cursor: pointer;
    text-align: center;
  }

  .cpre-s18-depth-opt.is-selected {
    background: var(--s18-kakao-yellow);
    color: var(--s18-kakao-brown);
    border-color: rgba(60, 30, 30, 0.22);
  }

  body.s18-depth-suave [class*="card"],
  body.s18-depth-suave .card {
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.04) !important;
  }

  body.s18-depth-intensa [class*="card"],
  body.s18-depth-intensa .card {
    box-shadow: 0 20px 44px rgba(15, 23, 42, 0.14), 0 6px 14px rgba(15, 23, 42, 0.06) !important;
  }
</style>
"""

STAGE18_HTML_AND_JS = r"""
<div id="cpre-s18-depth-drawer" role="dialog" aria-label="Profundidad flotante Kakao UI">
  <div class="cpre-s18-drawer-head">
    <h3 class="cpre-s18-drawer-title">Estilo Kakao · Profundidad Flotante</h3>
    <button type="button" id="cpre-s18-close-drawer" class="cpre-s18-drawer-close" aria-label="Cerrar">✕</button>
  </div>
  <p class="cpre-s18-drawer-desc">
    Ajusta el nivel de elevación flotante de las tarjetas y superficies para mantener un acabado limpio y comercial.
  </p>
  <div class="cpre-s18-depth-options">
    <button type="button" class="cpre-s18-depth-opt" data-depth="suave">Flote Suave</button>
    <button type="button" class="cpre-s18-depth-opt is-selected" data-depth="equilibrado">Kakao Base</button>
    <button type="button" class="cpre-s18-depth-opt" data-depth="intensa">Flote Alto</button>
  </div>
</div>

<script id="cpre-stage18-runtime">
(function () {
  if (window.__cpreStage18Booted) return;
  window.__cpreStage18Booted = true;

  var DEPTH_KEY = "cpre_s18_kakao_depth_v1";

  function applyDepthMode(mode) {
    var clean = (mode === "suave" || mode === "intensa") ? mode : "equilibrado";
    document.body.classList.remove("s18-depth-suave", "s18-depth-intensa");
    if (clean === "suave") document.body.classList.add("s18-depth-suave");
    if (clean === "intensa") document.body.classList.add("s18-depth-intensa");

    var opts = document.querySelectorAll(".cpre-s18-depth-opt");
    for (var i = 0; i < opts.length; i++) {
      opts[i].classList.toggle("is-selected", opts[i].getAttribute("data-depth") === clean);
    }

    try {
      localStorage.setItem(DEPTH_KEY, clean);
    } catch (e) {}
  }

  function decoratePrimaryButtons() {
    var btns = document.querySelectorAll("button, .btn, [role='button']");
    for (var i = 0; i < btns.length; i++) {
      var el = btns[i];
      if (el.closest("#cpre-s17-overlay") || el.id === "cpre-s18-float-badge" || el.id === "cpre-s17-replay-pill") {
        continue;
      }
      var txt = (el.innerText || "").trim().toLowerCase();
      if (/crear|guardar|generar|explorar|continuar|lanzar|publicar|iniciar/.test(txt)) {
        el.classList.add("cpre-s18-btn-kakao");
      }
    }
  }

  function ensureFloatBadge() {
    if (document.getElementById("cpre-s18-float-badge")) return;
    var badge = document.createElement("button");
    badge.id = "cpre-s18-float-badge";
    badge.type = "button";
    badge.innerHTML = '<span class="s18-badge-chip">KAKAO UI</span><span>Flote</span>';
    badge.addEventListener("click", function () {
      var drawer = document.getElementById("cpre-s18-depth-drawer");
      if (drawer) drawer.classList.toggle("is-open");
    });
    document.body.appendChild(badge);
  }

  function initStage18() {
    var savedDepth = "equilibrado";
    try {
      savedDepth = localStorage.getItem(DEPTH_KEY) || "equilibrado";
    } catch (e) {}

    applyDepthMode(savedDepth);
    decoratePrimaryButtons();
    ensureFloatBadge();

    var closeBtn = document.getElementById("cpre-s18-close-drawer");
    if (closeBtn) {
      closeBtn.addEventListener("click", function () {
        var drawer = document.getElementById("cpre-s18-depth-drawer");
        if (drawer) drawer.classList.remove("is-open");
      });
    }

    var opts = document.querySelectorAll(".cpre-s18-depth-opt");
    for (var i = 0; i < opts.length; i++) {
      opts[i].addEventListener("click", function () {
        applyDepthMode(this.getAttribute("data-depth"));
      });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initStage18);
  } else {
    initStage18();
  }
})();
</script>
"""


def _stage18_render_bundle() -> str:
    return STAGE18_CSS + "\n" + STAGE18_HTML_AND_JS


@app.route("/api/stage18/status", methods=["GET"])
def _stage18_status_endpoint():
    return _s18_jsonify({
        "ok": True,
        "stage": 18,
        "feature": "kakao_clean_ui_and_floating_depth",
        "enabled": STAGE18_ENABLED,
    })


@app.after_request
def _stage18_inject_kakao_ui(response):
    if not STAGE18_ENABLED:
        return response
    try:
        if (
            response.status_code == 200
            and not response.direct_passthrough
            and "text/html" in (response.content_type or "")
            and not _s18_request.path.startswith("/api/")
        ):
            html = response.get_data(as_text=True)
            if "cpre-stage18-kakao-depth" not in html and "</body>" in html:
                bundle = _stage18_render_bundle()
                html = _s18_re.sub(r"</body>", lambda _: bundle + "\n</body>", html, count=1, flags=_s18_re.IGNORECASE)
                response.set_data(html)
    except Exception:
        pass
    return response
# ==============================================================================
# FIX DE ACTIVACIÓN AUTOMÁTICA DE INICIO AL ENTRAR / INICIAR SESIÓN
# ==============================================================================
import re as _s18_boot_re
from flask import request as _s18_boot_req

_BOOT_INICIO_JS = r"""
<script id="cpre-force-inicio-boot">
(function () {
  if (window.__cpreForceInicioBooted) return;
  window.__cpreForceInicioBooted = true;

  function findInicioTab() {
    var candidates = document.querySelectorAll(
      "[data-target='#inicio'], [data-tab='inicio'], #tab-inicio, [href='#inicio'], button, a, [role='tab'], [role='button']"
    );
    for (var i = 0; i < candidates.length; i++) {
      var el = candidates[i];
      if (el.closest("#cpre-s17-overlay") || el.id === "cpre-s17-replay-pill" || el.id === "cpre-s18-float-badge") {
        continue;
      }
      var targetAttr = (el.getAttribute("data-target") || el.getAttribute("data-tab") || el.getAttribute("href") || "").toLowerCase();
      var label = (el.innerText || el.textContent || "").trim().toLowerCase();
      if (targetAttr.indexOf("inicio") !== -1 || label === "inicio") {
        return el;
      }
    }
    return null;
  }

  function hasVisibleMainView() {
    var views = document.querySelectorAll("[id*='inicio'], [id*='ruleta'], [id*='estudio'], [id*='profe'], [id*='perfil'], .tab-pane, [data-view]");
    for (var i = 0; i < views.length; i++) {
      var v = views[i];
      if (v.closest("#cpre-s17-overlay")) continue;
      var style = window.getComputedStyle(v);
      if (v.classList.contains("active") || (style.display !== "none" && style.visibility !== "hidden" && v.offsetHeight > 40)) {
        return true;
      }
    }
    return false;
  }

  function forceBootInicio(attempt) {
    var path = window.location.pathname.toLowerCase();
    if (path.indexOf("login") !== -1 || path.indexOf("iniciar") !== -1) return;

    var inicioTab = findInicioTab();
    var inicioPane = document.querySelector("#inicio, [data-view='inicio'], [data-pane='inicio']");

    if (inicioTab && (!hasVisibleMainView() || (inicioPane && window.getComputedStyle(inicioPane).display === "none"))) {
      try {
        inicioTab.click();
      } catch (e) {}
    }

    if (inicioPane && window.getComputedStyle(inicioPane).display === "none") {
      inicioPane.style.display = "block";
      inicioPane.classList.add("active");
    }

    if (attempt < 5) {
      setTimeout(function () {
        forceBootInicio(attempt + 1);
      }, 220 * attempt);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () {
      forceBootInicio(1);
    });
  } else {
    forceBootInicio(1);
  }
})();
</script>
"""


@app.after_request
def _cpre_inject_inicio_boot(response):
    try:
        if (
            response.status_code == 200
            and not response.direct_passthrough
            and "text/html" in (response.content_type or "")
            and not _s18_boot_req.path.startswith("/api/")
        ):
            html = response.get_data(as_text=True)
            if "cpre-force-inicio-boot" not in html and "</body>" in html:
                html = _s18_boot_re.sub(
                    r"</body>",
                    lambda _: _BOOT_INICIO_JS + "\n</body>",
                    html,
                    count=1,
                    flags=_s18_boot_re.IGNORECASE,
                )
                response.set_data(html)
    except Exception:
        pass
    return response
# ==============================================================================
# PARCHE DE ESTABILIDAD: WELCOME LIMPIO, SIN CHOQUES DE PANTALLA NI SOLAPES
# ==============================================================================
import re as _s19_re
from flask import request as _s19_req

_STABILITY_PATCH_JS = r"""
<script id="cpre-stability-patch-v1">
(function () {
  if (window.__cpreStabilityPatchV1) return;
  window.__cpreStabilityPatchV1 = true;

  var S17_KEY = "cpre_s17_completed_v1";

  function isLoginViewActive() {
    var path = (window.location.pathname || "").toLowerCase();
    var hash = (window.location.hash || "").toLowerCase();
    if (path.indexOf("login") !== -1 || path.indexOf("iniciar") !== -1 || hash.indexOf("login") !== -1) {
      return true;
    }
    var passInput = document.querySelector('input[type="password"]');
    if (passInput && passInput.offsetParent !== null) {
      return true;
    }
    var txt = (document.body && document.body.innerText) || "";
    return /iniciar\s*sesi[oó]n|crear\s*cuenta|contrase[ñn]a/i.test(txt) && !/cerrar\s*sesi[oó]n/i.test(txt);
  }

  function renderCleanWelcomeArt() {
    var canvas = document.getElementById("cpre-s17-hero-canvas");
    var imgEl = document.getElementById("cpre-s17-hero-img");
    if (!canvas) return;
    if (imgEl && imgEl.getAttribute("src")) return;

    var ctx = canvas.getContext("2d");
    if (!ctx) return;
    var w = canvas.width = 960;
    var h = canvas.height = 600;

    var g = ctx.createLinearGradient(0, 0, w, h);
    g.addColorStop(0, "#090d16");
    g.addColorStop(0.5, "#111827");
    g.addColorStop(1, "#05070c");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, h);

    var rad = ctx.createRadialGradient(w * 0.5, h * 0.45, 20, w * 0.5, h * 0.45, 360);
    rad.addColorStop(0, "rgba(56, 189, 248, 0.24)");
    rad.addColorStop(0.55, "rgba(37, 99, 235, 0.12)");
    rad.addColorStop(1, "rgba(0, 0, 0, 0)");
    ctx.fillStyle = rad;
    ctx.fillRect(0, 0, w, h);

    // Marco arquitectónico y tarjetas de estudio
    ctx.strokeStyle = "rgba(255, 255, 255, 0.14)";
    ctx.lineWidth = 2;
    ctx.strokeRect(48, 42, w - 96, h - 84);

    ctx.fillStyle = "rgba(255, 255, 255, 0.05)";
    ctx.fillRect(110, 130, 210, 320);
    ctx.fillRect(640, 150, 210, 280);

    ctx.fillStyle = "rgba(15, 23, 42, 0.92)";
    ctx.strokeStyle = "rgba(255, 255, 255, 0.35)";
    ctx.lineWidth = 2.5;
    ctx.fillRect(310, 100, 340, 390);
    ctx.strokeRect(310, 100, 340, 390);

    ctx.fillStyle = "#ffffff";
    ctx.font = "800 62px 'Plus Jakarta Sans', 'Inter', sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("C-PRE", w * 0.5, 275);

    ctx.fillStyle = "#7dd3fc";
    ctx.font = "700 18px 'Plus Jakarta Sans', 'Inter', sans-serif";
    ctx.fillText("STUDIO · SISTEMA LISTO", w * 0.5, 318);

    ctx.fillStyle = "#fee500";
    ctx.fillRect(370, 365, 220, 10);
  }

  function guardOverlayState() {
    var overlay = document.getElementById("cpre-s17-overlay");
    if (!overlay) return;

    // Nunca mostrar la capa de bienvenida encima del formulario de login
    if (isLoginViewActive() && !overlay.dataset.manualOpen) {
      overlay.classList.add("cpre-s17-hidden");
      document.body.classList.remove("cpre-s17-locked");
      return;
    }

    if (!overlay.classList.contains("cpre-s17-hidden")) {
      renderCleanWelcomeArt();
    }
  }

  function positionFloatingControlsCleanly() {
    var kakaoBadge = document.getElementById("cpre-s18-float-badge");
    var replayPill = document.getElementById("cpre-s17-replay-pill");

    if (kakaoBadge) {
      kakaoBadge.style.left = "12px";
      kakaoBadge.style.right = "auto";
      kakaoBadge.style.bottom = "14px";
      kakaoBadge.style.zIndex = "880";
    }
    if (replayPill) {
      replayPill.style.right = "12px";
      replayPill.style.left = "auto";
      replayPill.style.bottom = "14px";
      replayPill.style.zIndex = "880";
    }
  }

  var origLaunch = window.cpreLaunchStage17Experience;
  window.cpreLaunchStage17Experience = function (forceRestart) {
    var overlay = document.getElementById("cpre-s17-overlay");
    if (overlay) {
      overlay.dataset.manualOpen = "1";
    }
    if (typeof origLaunch === "function") {
      origLaunch(forceRestart);
    }
    renderCleanWelcomeArt();
    setTimeout(renderCleanWelcomeArt, 120);
    setTimeout(renderCleanWelcomeArt, 400);
  };

  function runStabilityPass() {
    guardOverlayState();
    positionFloatingControlsCleanly();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () {
      runStabilityPass();
      setTimeout(runStabilityPass, 250);
      setTimeout(runStabilityPass, 800);
    });
  } else {
    runStabilityPass();
    setTimeout(runStabilityPass, 250);
    setTimeout(runStabilityPass, 800);
  }

  window.addEventListener("hashchange", runStabilityPass);
  window.addEventListener("popstate", runStabilityPass);
})();
</script>
"""


@app.after_request
def _cpre_stability_patch_after_request(response):
    try:
        if (
            response.status_code == 200
            and not response.direct_passthrough
            and "text/html" in (response.content_type or "")
            and not _s19_req.path.startswith("/api/")
        ):
            html = response.get_data(as_text=True)
            if "cpre-stability-patch-v1" not in html and "</body>" in html:
                html = _s19_re.sub(
                    r"</body>",
                    lambda _: _STABILITY_PATCH_JS + "\n</body>",
                    html,
                    count=1,
                    flags=_s19_re.IGNORECASE,
                )
                response.set_data(html)
    except Exception:
        pass
    return response
# ==============================================================================
# ORDEN DE FLUJO: 1) ACCESO -> 2) BIENVENIDO -> 3) INICIO (SIN PARPADEO)
# ==============================================================================
import re as _s20_re
from flask import request as _s20_req

_FLOW_ORDER_JS = r"""
<script id="cpre-flow-order-v1">
(function () {
  if (window.__cpreFlowOrderInstalled) return;
  window.__cpreFlowOrderInstalled = true;

  var SEEN_WELCOME_KEY = "cpre_flow_welcome_seen_v1";
  var LAST_USER_KEY = "cpre_flow_last_user_v1";
  var transitioningToHome = false;

  function getCurrentUserLabel() {
    var txt = (document.body && document.body.innerText) || "";
    var match = txt.match(/Sesi[oó]n iniciada como\s+([^\s\n.]+)/i) || txt.match(/Hola,\s*([^\s\n,!]+)/i);
    return match ? match[1].trim() : "";
  }

  function isOnAccessScreen() {
    var txt = (document.body && document.body.innerText) || "";
    var hasAccessTitle = /ETAPA\s*2\s*·\s*ACCESO|Conecta o inicia sesi[oó]n/i.test(txt);
    var passVisible = false;
    var passInputs = document.querySelectorAll('input[type="password"]');
    for (var i = 0; i < passInputs.length; i++) {
      if (passInputs[i].offsetParent !== null) {
        passVisible = true;
        break;
      }
    }
    return hasAccessTitle && passVisible;
  }

  function clickInicioTab() {
    var candidates = document.querySelectorAll("button, a, [role='tab'], [role='button'], [data-target], [data-tab]");
    for (var i = 0; i < candidates.length; i++) {
      var el = candidates[i];
      if (el.closest("#cpre-s17-overlay")) continue;
      var label = (el.innerText || el.textContent || "").trim().toLowerCase();
      var target = (el.getAttribute("data-target") || el.getAttribute("data-tab") || el.getAttribute("href") || "").toLowerCase();
      if (label === "inicio" || target === "#inicio" || target === "inicio") {
        try { el.click(); } catch (e) {}
        return true;
      }
    }
    return false;
  }

  function hideWelcomeAndGoInicio() {
    transitioningToHome = true;
    try { sessionStorage.setItem(SEEN_WELCOME_KEY, "1"); } catch (e) {}

    var overlay = document.getElementById("cpre-s17-overlay");
    if (overlay) {
      overlay.classList.add("cpre-s17-hidden");
      overlay.style.display = "none";
      overlay.style.opacity = "0";
      overlay.style.pointerEvents = "none";
      delete overlay.dataset.manualOpen;
    }
    document.body.classList.remove("cpre-s17-locked");

    setTimeout(function () {
      clickInicioTab();
      transitioningToHome = false;
    }, 120);
  }

  function showWelcomeCleanly() {
    var overlay = document.getElementById("cpre-s17-overlay");
    if (!overlay) return;
    overlay.classList.remove("cpre-s17-hidden");
    overlay.style.display = "";
    overlay.style.opacity = "1";
    overlay.style.pointerEvents = "auto";
    document.body.classList.add("cpre-s17-locked");
  }

  function hookWelcomeActions() {
    var overlay = document.getElementById("cpre-s17-overlay");
    if (!overlay || overlay.dataset.flowHooked) return;
    overlay.dataset.flowHooked = "1";

    overlay.addEventListener("click", function (ev) {
      var target = ev.target;
      if (!target) return;
      var btn = target.closest("button, a, [role='button']");
      if (!btn) return;
      var txt = (btn.innerText || btn.textContent || "").trim().toLowerCase();
      if (/explorar|continuar|entrar|comenzar|inicio|cerrar|omitir|saltar/.test(txt) || btn.id.indexOf("close") !== -1 || btn.id.indexOf("skip") !== -1) {
        ev.preventDefault();
        ev.stopPropagation();
        hideWelcomeAndGoInicio();
      }
    }, true);
  }

  function enforceOrder() {
    hookWelcomeActions();
    if (transitioningToHome) return;

    var overlay = document.getElementById("cpre-s17-overlay");
    if (!overlay) return;

    var userLabel = getCurrentUserLabel();
    var prevUser = "";
    try { prevUser = sessionStorage.getItem(LAST_USER_KEY) || ""; } catch (e) {}

    if (userLabel && userLabel !== prevUser) {
      try {
        sessionStorage.setItem(LAST_USER_KEY, userLabel);
        sessionStorage.removeItem(SEEN_WELCOME_KEY);
      } catch (e) {}
    }

    var seenWelcome = false;
    try { seenWelcome = sessionStorage.getItem(SEEN_WELCOME_KEY) === "1"; } catch (e) {}

    // 1) Si está en la pantalla de Acceso/Login, nunca mostrar Bienvenido encima
    if (isOnAccessScreen() && !overlay.dataset.manualOpen) {
      overlay.classList.add("cpre-s17-hidden");
      overlay.style.display = "none";
      document.body.classList.remove("cpre-s17-locked");
      return;
    }

    // 2) Si ya hay sesión iniciada y aún no se ha visto el Bienvenido en esta sesión, mostrarlo
    if (userLabel && !seenWelcome && !overlay.dataset.manualOpen) {
      showWelcomeCleanly();
      return;
    }

    // 3) Si ya se vio el Bienvenido, mantenerlo oculto para que quede en Inicio
    if (seenWelcome && !overlay.dataset.manualOpen) {
      overlay.classList.add("cpre-s17-hidden");
      overlay.style.display = "none";
      document.body.classList.remove("cpre-s17-locked");
    }
  }

  var origLaunch = window.cpreLaunchStage17Experience;
  window.cpreLaunchStage17Experience = function (forceRestart) {
    var overlay = document.getElementById("cpre-s17-overlay");
    if (overlay) {
      overlay.dataset.manualOpen = "1";
    }
    if (typeof origLaunch === "function") {
      origLaunch(forceRestart);
    }
    showWelcomeCleanly();
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () {
      enforceOrder();
      setTimeout(enforceOrder, 300);
      setTimeout(enforceOrder, 900);
    });
  } else {
    enforceOrder();
    setTimeout(enforceOrder, 300);
    setTimeout(enforceOrder, 900);
  }

  setInterval(enforceOrder, 1200);
})();
</script>
"""


@app.after_request
def _cpre_flow_order_after_request(response):
    try:
        if (
            response.status_code == 200
            and not response.direct_passthrough
            and "text/html" in (response.content_type or "")
            and not _s20_req.path.startswith("/api/")
        ):
            html = response.get_data(as_text=True)
            if "cpre-flow-order-v1" not in html and "</body>" in html:
                html = _s20_re.sub(
                    r"</body>",
                    lambda _: _FLOW_ORDER_JS + "\n</body>",
                    html,
                    count=1,
                    flags=_s20_re.IGNORECASE,
                )
                response.set_data(html)
    except Exception:
        pass
    return response

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
