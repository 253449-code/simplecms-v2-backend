import html
import json
import os
from datetime import datetime, timezone

from app.config import settings


def _esc(value: object) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def _fmt_date(iso_str: str | None) -> str:
    if not iso_str:
        return "2026"
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        months = [
            "ene", "feb", "mar", "abr", "may", "jun",
            "jul", "ago", "sep", "oct", "nov", "dic",
        ]
        return f"{dt.day:02d} {months[dt.month - 1]} {dt.year}"
    except Exception:
        return iso_str[:10]


def _metrics_script(site_name: str, metrics_url: str) -> str:
    endpoint = f"{metrics_url.rstrip('/')}/api/v1/events" if metrics_url else ""
    return f"""<script>
(function(){{
  var ENDPOINT = {json.dumps(endpoint)};
  var SITE = {json.dumps(site_name)};
  function sendMetric(payload){{
    if(!ENDPOINT) return;
    try {{
      var body = JSON.stringify(Object.assign({{
        site: SITE,
        path: window.location.pathname || "/",
        referrer: document.referrer || null
      }}, payload));
      if(navigator.sendBeacon){{
        var blob = new Blob([body], {{type: "text/plain;charset=UTF-8"}});
        if(navigator.sendBeacon(ENDPOINT, blob)) return;
      }}
      if(window.fetch){{
        fetch(ENDPOINT, {{
          method: "POST",
          headers: {{"Content-Type": "text/plain;charset=UTF-8"}},
          body: body,
          keepalive: true,
          mode: "cors"
        }}).catch(function(){{}});
      }}
    }} catch(_e) {{}}
  }}
  window.__cmsTrack = sendMetric;
  if(document.readyState === "complete"){{ sendMetric({{event_type: "pageview"}}); }}
  else {{ window.addEventListener("load", function(){{ sendMetric({{event_type: "pageview"}}); }}); }}
  document.addEventListener("click", function(e){{
    var el = e.target && e.target.closest ? e.target.closest("[data-cta]") : null;
    if(el){{
      sendMetric({{event_type: "cta_click", cta_name: el.getAttribute("data-cta")}});
    }}
  }});
}})();
</script>"""


SHARED_CSS = """
:root{
  --cream:#FFF7EE; --cream2:#FFF2E5; --navy:#2B2E4A; --navy2:#23263E;
  --coral:#FF5A36; --coral-d:#E54927; --muted:#666A86; --cardlight:#FAF0E6;
  --line:rgba(43,46,74,.12); --radius:18px;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;font-family:'Inter',system-ui,sans-serif;background:var(--cream);color:var(--navy);line-height:1.6}
h1,h2,h3,h4{font-family:'Poppins',sans-serif;line-height:1.2;margin:0}
a{color:inherit}
.mono{font-family:'JetBrains Mono',monospace}
.wrap{max-width:1180px;margin:0 auto;padding:0 20px}
.site-header{background:var(--cream);border-bottom:1px solid var(--line);position:sticky;top:0;z-index:40}
.site-header-in{max-width:1180px;margin:0 auto;padding:14px 20px;display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap}
.logo-text{font-family:'Poppins',sans-serif;font-weight:800;font-size:1.35rem;text-decoration:none}
.logo-text .dot{color:var(--coral)}
.nav-links{display:flex;gap:18px;flex-wrap:wrap;align-items:center}
.nav-links a{text-decoration:none;font-weight:600;font-size:.92rem}
.nav-links a:hover{color:var(--coral)}
.nav-links a.cta{color:var(--coral)}
.hero-band{background:linear-gradient(180deg,var(--cream) 0%,var(--cream2) 100%);border-bottom:1px solid var(--line);padding:44px 20px 36px;text-align:center}
.kicker{display:inline-block;background:var(--navy);color:#fff;font-size:.72rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase;padding:5px 12px;border-radius:999px}
.hero-band h1{font-size:clamp(1.9rem,4.5vw,3rem);font-weight:800;color:var(--coral);letter-spacing:-.5px;margin:14px auto 10px;max-width:840px}
.hero-band p{color:var(--muted);font-size:1.05rem;max-width:760px;margin:0 auto}
.live-pill{display:inline-flex;align-items:center;gap:7px;font-size:.76rem;font-weight:600;color:#0C5B3C;background:#D9F5E7;border-radius:999px;padding:4px 12px;margin-top:16px}
.live-pill i{width:7px;height:7px;border-radius:50%;background:#12B76A;display:inline-block}
.btn{display:inline-block;padding:12px 24px;background:var(--coral);color:#fff;text-decoration:none;border-radius:9px;font-weight:600;border:0;cursor:pointer;font-size:.95rem}
.btn:hover{background:var(--coral-d)}
.btn.navy{background:var(--navy)}
.btn.navy:hover{background:#1d1f33}
.btn.ghost{background:transparent;color:var(--navy);border:2px solid var(--navy)}
.btn.small{padding:9px 18px;font-size:.86rem}
.section{padding:48px 0}
.section.alt{background:var(--cream2);border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.section-title{font-size:1.85rem;font-weight:800;text-align:center;margin-bottom:8px}
.section-sub{text-align:center;color:var(--muted);max-width:700px;margin:0 auto 30px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:22px}
.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:22px}
.card{padding:26px 24px;border-radius:var(--radius)}
.card h3{font-size:1.22rem;font-weight:700;margin-bottom:7px}
.card p{font-size:.92rem;line-height:1.55;margin:0}
.card-dark{background:var(--navy);color:#fff}.card-dark p{color:#D1D5DB}
.card-light{border:2px solid var(--navy);background:transparent}.card-light p{opacity:.88}
.card-soft{background:var(--cardlight);color:var(--navy)}.card-soft p{color:#55587A}
.tags{display:flex;gap:7px;flex-wrap:wrap;margin-top:14px}
.tags span{background:var(--navy);color:#fff;padding:3px 11px;border-radius:10px;font-size:.76rem;font-weight:500}
.card-dark .tags span{background:var(--coral)}
.center-card{grid-column:1/-1;max-width:520px;margin:0 auto;width:100%}
.post-card{background:#fff;border:1px solid var(--line);border-radius:var(--radius);padding:24px;display:flex;flex-direction:column;gap:9px;box-shadow:0 6px 18px rgba(43,46,74,.05)}
.post-card .meta{font-size:.76rem;color:var(--muted);font-weight:600;letter-spacing:.02em;text-transform:uppercase}
.post-card h3{font-size:1.18rem}
.post-card p{color:var(--muted);font-size:.92rem;margin:0;flex:1}
.post-card button{align-self:flex-start;background:none;border:0;color:var(--coral);font-weight:700;cursor:pointer;padding:6px 0;font-size:.9rem}
.site-footer{background:var(--navy);color:#D1D5DB;text-align:center;padding:28px 20px;font-size:.86rem}
.site-footer strong{color:#fff}
.overlay{position:fixed;inset:0;z-index:90;background:rgba(2,6,23,.72);display:none;align-items:center;justify-content:center;padding:20px;overflow-y:auto}
.overlay.show{display:flex}
.modal{width:100%;max-width:660px;background:#fff;color:var(--navy);border-radius:18px;box-shadow:0 30px 60px rgba(0,0,0,.4);overflow:hidden}
.modal-head{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;padding:20px 24px;border-bottom:1px solid var(--line)}
.modal-head p{font-size:.8rem;color:var(--muted);margin:4px 0 0}
.modal-body{padding:22px 24px;white-space:pre-wrap;font-size:.96rem;line-height:1.75;color:#3C3F5E}
.close-btn{background:none;border:0;font-size:1.15rem;cursor:pointer;color:var(--muted);padding:6px 10px}
@media(max-width:960px){.grid3,.grid2{grid-template-columns:1fr}.center-card{max-width:100%}}
"""


def _section_map(sections: list[dict]) -> dict[str, dict]:
    return {s["key_name"]: s for s in sections if s.get("is_active", True)}


def render_dev_blog(
    posts: list[dict],
    sections: list[dict],
    metrics_url: str,
    admin_console_url: str,
    cms_landing_url: str,
    product_landing_url: str,
    built_at: str,
) -> str:
    sec = _section_map(sections)
    hero = sec.get("hero", {"title": "Tu próxima gran idea empieza aquí", "content": "Presenta tu proyecto con un mensaje claro y atractivo."})
    about = sec.get("about", {
        "title": "Sobre Aaron Santos",
        "content": "Mi enfoque abarca el desarrollo de aplicaciones web con diseño moderno, estructuras de datos avanzadas en Java, análisis y arquitectura de software, así como prototipado de soluciones monetizables.",
    })
    contact = sec.get("contact", {"title": "Contacto", "content": "Invita a tus visitantes a ponerse en contacto contigo."})

    published_posts = [p for p in posts if p.get("status") == "PUBLICADO" or p.get("is_published")]

    post_cards_html = []
    for idx, p in enumerate(published_posts):
        summary = p.get("summary") or (p["content"][:150] + ("…" if len(p["content"]) > 150 else ""))
        category = p.get("category") or "Artículo"
        post_cards_html.append(
            f"""<article class="post-card">
  <span class="meta">{_esc(category)} · {_esc(p["author"])} · {_esc(_fmt_date(p.get("published_at") or p.get("created_at")))}</span>
  <h3>{_esc(p["title"])}</h3>
  <p>{_esc(summary)}</p>
  <button type="button" data-read-idx="{idx}">Leer publicación →</button>
</article>"""
        )

    posts_grid = (
        "\n".join(post_cards_html)
        if post_cards_html
        else '<div class="card card-soft" style="grid-column:1/-1;text-align:center">Todavía no hay publicaciones visibles. Entra al Panel y publica la primera.</div>'
    )

    posts_json = json.dumps(
        [
            {
                "title": p["title"],
                "slug": p["slug"],
                "author": p["author"],
                "category": p.get("category") or "General",
                "content": p["content"],
                "date": _fmt_date(p.get("published_at") or p.get("created_at")),
            }
            for p in published_posts
        ],
        ensure_ascii=False,
    )

    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<link rel="icon" href="data:," />
<title>Aaron Santos.dev — DevBlog Estático · SimpleCMS</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700;800&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500&display=swap" rel="stylesheet">
<style>
{SHARED_CSS}
.about-section{{padding:52px 0 30px}}
.about-grid{{display:grid;grid-template-columns:230px 1fr 310px;gap:28px;align-items:center}}
.avatar-card{{aspect-ratio:1;border-radius:var(--radius);background:linear-gradient(135deg,#2B2E4A,#FF5A36);display:flex;flex-direction:column;align-items:center;justify-content:center;color:#fff;box-shadow:0 14px 34px rgba(43,46,74,.2);padding:20px;text-align:center}}
.avatar-initials{{width:92px;height:92px;border-radius:50%;background:rgba(255,255,255,.15);border:3px solid rgba(255,255,255,.5);display:flex;align-items:center;justify-content:center;font-family:'Poppins',sans-serif;font-weight:800;font-size:2rem;margin-bottom:10px}}
.about-info h2{{font-size:1.9rem;margin-bottom:14px}}
.about-info p{{color:var(--muted);margin:0 0 12px}}
.skills-list{{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}}
.skills-list span{{background:var(--navy);color:#fff;padding:4px 12px;border-radius:8px;font-size:.78rem;font-weight:500}}
.dev-card{{background:var(--navy);color:#fff;padding:28px;border-radius:var(--radius);box-shadow:0 12px 30px rgba(43,46,74,.2)}}
.dev-card h3{{font-size:1.22rem;margin-bottom:5px}}
.dev-card .role{{color:var(--coral);font-weight:600;margin:0 0 14px}}
.dev-card .loc{{font-size:.9rem;color:#D1D5DB;margin:0 0 6px}}
@media(max-width:1020px){{.about-grid{{grid-template-columns:1fr;text-align:center}}.avatar-card{{max-width:230px;margin:0 auto;width:100%}}.skills-list{{justify-content:center}}}}
</style>
</head>
<body>
<header class="site-header">
  <div class="site-header-in">
    <a class="logo-text" href="#top">Aaron Santos<span class="dot">.dev</span></a>
    <nav class="nav-links">
      <a href="#sobre-mi">Sobre mí</a>
      <a href="#proyectos">Proyectos</a>
      <a href="#galeria">Galería</a>
      <a href="#publicaciones">Publicaciones</a>
      <a href="{_esc(cms_landing_url)}" data-cta="nav-cms-landing">Plataforma</a>
      <a href="{_esc(product_landing_url)}" data-cta="nav-product-landing">Producto</a>
      <a class="cta" href="{_esc(admin_console_url)}" data-cta="nav-admin-console">Acceder al panel →</a>
    </nav>
  </div>
</header>

<section class="hero-band" id="top">
  <span class="kicker">Sección · hero</span>
  <h1>{_esc(hero.get("title"))}</h1>
  <p>{_esc(hero.get("content") or "")}</p>
  <div><span class="live-pill"><i></i> Sitio estático SSG · CDN autónomo · Compilado {_esc(_fmt_date(built_at))}</span></div>
</section>

<div class="wrap">
  <section class="about-section" id="sobre-mi">
    <div class="about-grid">
      <div class="avatar-card">
        <div class="avatar-initials">AS</div>
        <strong>Aaron Santos</strong>
        <span style="font-size:.82rem;opacity:.88">IT2iD · UPChiapas</span>
      </div>
      <div class="about-info">
        <h2>{_esc(about.get("title"))}</h2>
        <p>Soy estudiante de <strong>Ingeniería en Tecnologías de la Información e Innovación Digital</strong> en la Universidad Politécnica de Chiapas.</p>
        <p>{_esc(about.get("content") or "")}</p>
        <div class="skills-list">
          <span>Java / OOP</span><span>HTML5 / CSS3 / JS ES6</span><span>AWS Cloud</span><span>Estructura de Datos</span><span>UI/UX Design</span><span>PostgreSQL / BD</span>
        </div>
        <div style="margin-top:20px"><a class="btn" href="#proyectos" data-cta="ver-proyectos">Ver mis proyectos</a></div>
      </div>
      <div class="dev-card">
        <h3>Aaron Enrique Santos Jiménez</h3>
        <p class="role">Software Engineer Student</p>
        <p class="loc">Suchiapa, Chiapas, México</p>
        <p class="loc">UPChiapas (IT2iD)</p>
        <a class="btn small" href="#galeria" style="margin-top:12px" data-cta="ver-galeria">Ver galería de proyectos</a>
      </div>
    </div>
  </section>
</div>

<section class="section" id="proyectos" style="padding-top:10px">
  <div class="wrap">
    <h2 class="section-title">Cursos que he completado</h2>
    <p class="section-sub">La base de este portafolio: lo aprendido en clase, publicado con SimpleCMS.</p>
    <div class="grid2">
      <div class="card card-light"><h3>Básico de Kotlin</h3><p>Lo básico del lenguaje. Aquí aprendí cómo armar pantallas y darle lógica a los botones para hacer apps sencillas en Android Studio.</p></div>
      <div class="card card-dark"><h3>Redes con Cisco</h3><p>Todo lo de configurar routers, switches y entender cómo se comunican las computadoras. Hicimos mucha práctica en simuladores.</p></div>
      <div class="card card-light center-card"><h3>Fundamentos de AWS</h3><p>Para entender cómo funciona la nube de Amazon, cómo levantar servidores virtuales y guardar cosas en bases de datos por internet.</p></div>
    </div>

    <h2 class="section-title" style="margin-top:52px">Lo que he hecho</h2>
    <p class="section-sub">Proyectos reales del DevBlog de Aaron.</p>
    <div class="grid3">
      <div class="card card-soft"><h3>Proyecto “Sofi”</h3><p>Es un sistema que armamos para gestionar la venta de lotes y terrenos. Sirve para llevar el registro de qué terrenos ya se vendieron, cuáles están libres y guardar la info de los clientes.</p><div class="tags"><span>Web</span><span>Base de Datos</span></div></div>
      <div class="card card-dark"><h3>App: Número Mágico</h3><p>Una app para celular bien sencilla que hicimos en clase. La app escoge un número al azar y tú tienes que adivinarlo. Sirvió para entender botones, textos y la lógica detrás en el celular.</p><div class="tags"><span>Móvil</span><span>Android</span></div></div>
      <div class="card card-soft"><h3>Gestión y Venta de Proyectos</h3><p>En la carrera no todo es tirar código. También hemos practicado cómo ir con un cliente, preguntarle qué necesita realmente (levantamiento de requerimientos) y cómo venderle la idea del proyecto.</p><div class="tags"><span>Análisis</span><span>Requerimientos</span></div></div>
    </div>
  </div>
</section>

<section class="section alt" id="galeria">
  <div class="wrap">
    <h2 class="section-title">Galería &amp; demos de proyectos</h2>
    <p class="section-sub">Prototipos y prácticas realizadas en la Universidad Politécnica de Chiapas.</p>
    <div class="grid3">
      <div class="card card-light"><h3>EditorConDeshacer.java</h3><p>Implementación de pila (Stack) para deshacer acciones en un editor de texto, con exportación a TXT/CSV.</p><div class="tags"><span>Java</span><span>Estructura</span><span>Stack</span></div></div>
      <div class="card card-dark"><h3>SoporteTecnico.java</h3><p>Simulación de tickets FIFO con ArrayDeque y tiempos estimados de atención.</p><div class="tags"><span>Java</span><span>Cola FIFO</span></div></div>
      <div class="card card-light"><h3>Propuesta Pizzería Local</h3><p>Análisis de requerimientos y prototipo monetizable para clientes locales.</p><div class="tags"><span>Análisis</span><span>UI/UX</span></div></div>
    </div>
  </div>
</section>

<section class="section" id="publicaciones">
  <div class="wrap">
    <h2 class="section-title">Publicaciones recientes</h2>
    <p class="section-sub">Artículos generados estáticamente desde SimpleCMS Core API mediante ssg-page-builder.</p>
    <div class="grid3" id="blogPosts">
      {posts_grid}
    </div>
  </div>
</section>

<section class="section alt" id="contacto">
  <div class="wrap" style="text-align:center">
    <h2 class="section-title">{_esc(contact.get("title"))}</h2>
    <p class="section-sub" style="margin-bottom:22px">{_esc(contact.get("content") or "")}</p>
    <a class="btn navy" href="{_esc(admin_console_url)}" data-cta="contacto-panel">Soy del equipo — entrar al Panel</a>
  </div>
</section>

<footer class="site-footer">© 2026 <strong>Aaron Enrique Santos Jiménez</strong> — DevBlog Personal · UPChiapas · Generado por <strong>SimpleCMS SSG</strong></footer>

<div class="overlay" id="readOverlay">
  <div class="modal" role="dialog" aria-modal="true">
    <div class="modal-head">
      <div><h3 id="readTitle">Publicación</h3><p id="readMeta"></p></div>
      <button class="close-btn" type="button" id="closeModal" aria-label="Cerrar">✕</button>
    </div>
    <div class="modal-body" id="readBody"></div>
  </div>
</div>

{_metrics_script("dev-blog", metrics_url)}
<script>
(function(){{
  var POSTS = {posts_json};
  var overlay = document.getElementById("readOverlay");
  document.querySelectorAll("[data-read-idx]").forEach(function(btn){{
    btn.addEventListener("click", function(){{
      var p = POSTS[Number(btn.getAttribute("data-read-idx"))];
      if(!p) return;
      document.getElementById("readTitle").textContent = p.title;
      document.getElementById("readMeta").textContent = p.category + " · " + p.author + " · " + p.date + " · /" + p.slug;
      document.getElementById("readBody").textContent = p.content;
      overlay.classList.add("show");
      if(window.__cmsTrack) window.__cmsTrack({{event_type: "post_read", post_slug: p.slug, path: "/posts/" + p.slug}});
    }});
  }});
  document.getElementById("closeModal").addEventListener("click", function(){{ overlay.classList.remove("show"); }});
  overlay.addEventListener("mousedown", function(e){{ if(e.target === overlay) overlay.classList.remove("show"); }});
}})();
</script>
</body>
</html>"""


def render_cms_landing(
    posts: list[dict],
    sections: list[dict],
    metrics_url: str,
    admin_console_url: str,
    dev_blog_url: str,
    product_landing_url: str,
    built_at: str,
) -> str:
    sec = _section_map(sections)
    hero = sec.get(
        "cms_landing_hero",
        {
            "title": "SimpleCMS v2: Contenido editorial con generación estática real",
            "content": "Administra publicaciones con roles, compila páginas estáticas en segundos y mide el impacto desde CDN.",
        },
    )
    published_count = sum(1 for p in posts if p.get("status") == "PUBLICADO" or p.get("is_published"))

    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<link rel="icon" href="data:," />
<title>SimpleCMS v2 — Plataforma CMS + SSG + Métricas</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700;800&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500&display=swap" rel="stylesheet">
<style>{SHARED_CSS}</style>
</head>
<body>
<header class="site-header">
  <div class="site-header-in">
    <a class="logo-text" href="#top">SimpleCMS<span class="dot">.v2</span></a>
    <nav class="nav-links">
      <a href="#flujo">Flujo en 3 pasos</a>
      <a href="#arquitectura">Arquitectura</a>
      <a href="{_esc(dev_blog_url)}" data-cta="nav-dev-blog">DevBlog</a>
      <a href="{_esc(product_landing_url)}" data-cta="nav-product">Producto</a>
      <a class="cta" href="{_esc(admin_console_url)}" data-cta="nav-console">Abrir Consola CMS →</a>
    </nav>
  </div>
</header>

<section class="hero-band" id="top">
  <span class="kicker">Plataforma CMS + SSG + Métricas</span>
  <h1>{_esc(hero.get("title"))}</h1>
  <p>{_esc(hero.get("content") or "")}</p>
  <div style="margin-top:22px;display:flex;gap:12px;justify-content:center;flex-wrap:wrap">
    <a class="btn" href="{_esc(admin_console_url)}" data-cta="hero-open-console">Entrar a la Consola CMS</a>
    <a class="btn ghost" href="{_esc(dev_blog_url)}" data-cta="hero-open-blog">Ver DevBlog ({published_count} posts)</a>
  </div>
  <div><span class="live-pill"><i></i> 100% Estático en CDN · Compilado {_esc(_fmt_date(built_at))}</span></div>
</section>

<section class="section" id="flujo">
  <div class="wrap">
    <h2 class="section-title">Un flujo editorial limpio en 3 pasos</h2>
    <p class="section-sub">Separación estricta entre control editorial, generación estática y entrega global en CDN.</p>
    <div class="grid3">
      <div class="card card-light">
        <h3>1. Acceso con roles</h3>
        <p>Autenticación JWT para <strong>Administrador</strong>, <strong>Editor</strong> y <strong>Lector</strong>. Cada rol visualiza y ejecuta únicamente sus permisos autorizados.</p>
        <div class="tags"><span>JWT</span><span>RBAC</span></div>
      </div>
      <div class="card card-dark">
        <h3>2. Panel editorial &amp; API</h3>
        <p>Gestión de publicaciones (<span class="mono">BORRADOR</span>, <span class="mono">PUBLICADO</span>, <span class="mono">ARCHIVADO</span>), secciones de landing, idempotencia y reglas HTTP 204/409.</p>
        <div class="tags"><span>FastAPI</span><span>PostgreSQL</span></div>
      </div>
      <div class="card card-soft">
        <h3>3. Publicación SSG en CDN</h3>
        <p>Al publicar cambios, <span class="mono">ssg-page-builder</span> compila HTML/CSS/JS puro hacia CDN. Los sitios siguen en línea incluso si las APIs se apagan.</p>
        <div class="tags"><span>SSG</span><span>Vercel CDN</span></div>
      </div>
    </div>
  </div>
</section>

<section class="section alt" id="arquitectura">
  <div class="wrap">
    <h2 class="section-title">Ecosistema de servicios desplegados</h2>
    <p class="section-sub">Tres repositorios independientes y desacoplados para escalar cada capa por separado.</p>
    <div class="grid3">
      <div class="card card-light">
        <h3>Core API (`cms-core-api`)</h3>
        <p>RESTful API en FastAPI con Gunicorn + Uvicorn workers, Swagger OpenAPI en <span class="mono">/docs</span> y base de datos gestionada en Neon PostgreSQL.</p>
      </div>
      <div class="card card-light">
        <h3>SSG &amp; Métricas (`cms-backend`)</h3>
        <p>Microservicios contenerizados en Docker multi-stage para compilación estática y recolección no bloqueante con <span class="mono">sendBeacon</span>.</p>
      </div>
      <div class="card card-light">
        <h3>Sitios Estáticos en CDN</h3>
        <p>Este sitio (<span class="mono">cms-landing</span>), <a href="{_esc(dev_blog_url)}" style="color:var(--coral);font-weight:700">DevBlog</a> y <a href="{_esc(product_landing_url)}" style="color:var(--coral);font-weight:700">Landing de Producto</a> servidos desde CDN global.</p>
      </div>
    </div>
  </div>
</section>

<footer class="site-footer">© 2026 <strong>SimpleCMS v2</strong> — Arquitectura CMS + SSG + Métricas · Aaron Enrique Santos Jiménez</footer>
{_metrics_script("cms-landing", metrics_url)}
</body>
</html>"""


def render_product_landing(
    posts: list[dict],
    sections: list[dict],
    metrics_url: str,
    admin_console_url: str,
    dev_blog_url: str,
    cms_landing_url: str,
    built_at: str,
) -> str:
    sec = _section_map(sections)
    hero = sec.get(
        "product_hero",
        {
            "title": "SimpleCMS Cloud — Publica sitios estáticos a velocidad CDN",
            "content": "Administra tu contenido con control de roles, compila HTML estático seguro y mide cada visita sin bloquear el render.",
        },
    )
    features = sec.get(
        "product_features",
        {
            "title": "Arquitectura desacoplada lista para producción",
            "content": "API REST idempotente en FastAPI + PostgreSQL, generador estático autónomo, telemetría con sendBeacon y CDN global.",
        },
    )
    contact = sec.get("contact", {"title": "Contacto", "content": "Invita a tus visitantes a ponerse en contacto contigo."})

    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<link rel="icon" href="data:," />
<title>SimpleCMS Cloud — Landing de Producto</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700;800&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500&display=swap" rel="stylesheet">
<style>{SHARED_CSS}</style>
</head>
<body>
<header class="site-header">
  <div class="site-header-in">
    <a class="logo-text" href="#top">SimpleCMS<span class="dot">.cloud</span></a>
    <nav class="nav-links">
      <a href="#capacidades">Capacidades</a>
      <a href="#planes">Ediciones</a>
      <a href="{_esc(cms_landing_url)}" data-cta="nav-cms-landing">Plataforma</a>
      <a href="{_esc(dev_blog_url)}" data-cta="nav-dev-blog">DevBlog</a>
      <a class="cta" href="{_esc(admin_console_url)}" data-cta="nav-console">Probar Consola →</a>
    </nav>
  </div>
</header>

<section class="hero-band" id="top">
  <span class="kicker">Sección CMS · product_hero</span>
  <h1>{_esc(hero.get("title"))}</h1>
  <p>{_esc(hero.get("content") or "")}</p>
  <div style="margin-top:22px;display:flex;gap:12px;justify-content:center;flex-wrap:wrap">
    <a class="btn" href="{_esc(admin_console_url)}" data-cta="product-start-console">Comenzar con SimpleCMS</a>
    <a class="btn navy" href="{_esc(dev_blog_url)}" data-cta="product-view-demo">Ver sitio generado</a>
  </div>
  <div><span class="live-pill"><i></i> Contenido gestionado por CMS · Build {_esc(_fmt_date(built_at))}</span></div>
</section>

<section class="section" id="capacidades">
  <div class="wrap">
    <h2 class="section-title">{_esc(features.get("title"))}</h2>
    <p class="section-sub">{_esc(features.get("content") or "")}</p>
    <div class="grid3">
      <div class="card card-soft">
        <h3>Idempotencia Garantizada</h3>
        <p>Cabecera <span class="mono">Idempotency-Key</span> en mutaciones críticas para evitar duplicados ante reintentos de red.</p>
        <div class="tags"><span>HTTP 201</span><span>Replay Safe</span></div>
      </div>
      <div class="card card-dark">
        <h3>Integridad Editorial</h3>
        <p>Protección contra borrado accidental: solo los borradores devuelven <span class="mono">204 No Content</span>; los publicados responden <span class="mono">409 Conflict</span>.</p>
        <div class="tags"><span>204</span><span>409 Conflict</span></div>
      </div>
      <div class="card card-light">
        <h3>Telemetría Silenciosa</h3>
        <p>Captura visitas y clics en CTAs hacia <span class="mono">metrics-service</span> usando <span class="mono">sendBeacon</span> sin afectar la velocidad de carga.</p>
        <div class="tags"><span>sendBeacon</span><span>Zero-Block</span></div>
      </div>
    </div>
  </div>
</section>

<section class="section alt" id="planes">
  <div class="wrap">
    <h2 class="section-title">Roles listos para tu equipo</h2>
    <p class="section-sub">Control de acceso granular desde el primer día.</p>
    <div class="grid3">
      <div class="card card-light">
        <h3>Administrador</h3>
        <p>Publica, archiva, elimina borradores, actualiza secciones de landing y dispara compilaciones SSG.</p>
        <div style="margin-top:16px"><a class="btn small" href="{_esc(admin_console_url)}" data-cta="plan-admin">Acceder como Admin</a></div>
      </div>
      <div class="card card-dark">
        <h3>Editor</h3>
        <p>Redacta y prepara borradores sin riesgo de alterar secciones en vivo ni eliminar artículos publicados.</p>
        <div style="margin-top:16px"><a class="btn small" href="{_esc(admin_console_url)}" data-cta="plan-editor">Acceder como Editor</a></div>
      </div>
      <div class="card card-soft">
        <h3>Lector</h3>
        <p>Disfruta sitios estáticos ultrarrápidos desde CDN con disponibilidad permanente.</p>
        <div style="margin-top:16px"><a class="btn small navy" href="{_esc(dev_blog_url)}" data-cta="plan-lector">Explorar DevBlog</a></div>
      </div>
    </div>
  </div>
</section>

<section class="section" id="contacto">
  <div class="wrap" style="text-align:center">
    <h2 class="section-title">{_esc(contact.get("title"))}</h2>
    <p class="section-sub" style="margin-bottom:22px">{_esc(contact.get("content") or "")}</p>
    <a class="btn" href="{_esc(admin_console_url)}" data-cta="product-contact-cta">Ir a la Consola de Administración</a>
  </div>
</section>

<footer class="site-footer">© 2026 <strong>SimpleCMS Cloud</strong> — Producto Jamstack · Servido estáticamente desde CDN</footer>
{_metrics_script("product-landing", metrics_url)}
</body>
</html>"""


def render_all_sites(posts: list[dict], sections: list[dict]) -> dict[str, str]:
    built_at = datetime.now(timezone.utc).isoformat()
    metrics_url = os.getenv("METRICS_API_URL", settings.metrics_api_url)
    admin_url = os.getenv("ADMIN_CONSOLE_URL", settings.admin_console_url)
    cms_landing_url = os.getenv("CMS_LANDING_URL", settings.cms_landing_url)
    dev_blog_url = os.getenv("DEV_BLOG_URL", settings.dev_blog_url)
    product_landing_url = os.getenv("PRODUCT_LANDING_URL", settings.product_landing_url)

    published_posts = [p for p in posts if p.get("status") == "PUBLICADO" or p.get("is_published")]

    return {
        "static-sites/dev-blog/index.html": render_dev_blog(
            posts,
            sections,
            metrics_url,
            admin_url,
            cms_landing_url,
            product_landing_url,
            built_at,
        ),
        "static-sites/dev-blog/data/content.json": json.dumps(
            {
                "generated_at": built_at,
                "posts": published_posts,
                "sections": sections,
            },
            ensure_ascii=False,
            indent=2,
        ),
        "static-sites/cms-landing/index.html": render_cms_landing(
            posts,
            sections,
            metrics_url,
            admin_url,
            dev_blog_url,
            product_landing_url,
            built_at,
        ),
        "static-sites/product-landing/index.html": render_product_landing(
            posts,
            sections,
            metrics_url,
            admin_url,
            dev_blog_url,
            cms_landing_url,
            built_at,
        ),
    }
