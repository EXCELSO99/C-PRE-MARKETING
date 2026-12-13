import os
from datetime import datetime, timezone
from flask import Flask, jsonify, make_response, redirect, render_template_string, request, url_for

app = Flask(__name__)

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


@app.route("/")
def entry_point():
    if not has_accepted_terms():
        return render_template_string(
            PRIVACY_GATE_TEMPLATE,
            terms_version=app.config["TERMS_VERSION"],
        )
    return redirect(url_for("auth_hub"))


@app.post("/accept-terms")
def accept_terms():
    if not request.form.get("accept_terms"):
        return redirect(url_for("entry_point"))
    APP_STATE["accepted_sessions"].add(get_client_token())
    resp = make_response(redirect(url_for("auth_hub")))
    resp.set_cookie(
        "cpre_terms_ok",
        app.config["TERMS_VERSION"],
        max_age=60 * 60 * 24 * 30,
        httponly=True,
        samesite="Lax",
    )
    return resp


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


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
