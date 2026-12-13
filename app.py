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


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
