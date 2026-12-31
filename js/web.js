/* juanradomenech.com · comportamiento (sin dependencias) */
(function () {
  "use strict";
  var doc = document.documentElement;
  doc.classList.add("js");

  /* Cabecera con fondo al bajar */
  var cabecera = document.querySelector(".cabecera");
  function fondo() { if (cabecera) cabecera.classList.toggle("con-fondo", window.scrollY > 40); }
  window.addEventListener("scroll", fondo, { passive: true });
  fondo();

  /* Menú móvil */
  var boton = document.querySelector(".menu-boton");
  if (boton) {
    var cerrar = function () { document.body.classList.remove("menu-abierto"); boton.setAttribute("aria-expanded", "false"); };
    boton.addEventListener("click", function () {
      var abierto = document.body.classList.toggle("menu-abierto");
      boton.setAttribute("aria-expanded", abierto ? "true" : "false");
    });
    document.querySelectorAll(".menu-movil a").forEach(function (a) { a.addEventListener("click", cerrar); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") cerrar(); });
  }

  /* Submenú «Apps»: clic o teclado (en ordenador también al pasar el ratón) */
  var apps = document.querySelector(".menu-apps");
  if (apps) {
    var bApps = apps.querySelector(".menu-apps-boton");
    var cerrarApps = function () { apps.classList.remove("abierto"); bApps.setAttribute("aria-expanded", "false"); };
    bApps.addEventListener("click", function (e) {
      e.stopPropagation();
      var ab = apps.classList.toggle("abierto");
      bApps.setAttribute("aria-expanded", ab ? "true" : "false");
    });
    document.addEventListener("click", function (e) { if (!apps.contains(e.target)) cerrarApps(); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") cerrarApps(); });
    apps.addEventListener("focusout", function (e) { if (!apps.contains(e.relatedTarget)) cerrarApps(); });
  }

  /* Menú activo según la sección visible */
  var enlaces = document.querySelectorAll(".menu a[href^='#']");
  if ("IntersectionObserver" in window && enlaces.length) {
    var mapa = {};
    enlaces.forEach(function (a) { mapa[a.getAttribute("href").slice(1)] = a; });
    var obs = new IntersectionObserver(function (entradas) {
      entradas.forEach(function (en) {
        if (en.isIntersecting && mapa[en.target.id]) {
          enlaces.forEach(function (a) { a.classList.remove("activo"); });
          mapa[en.target.id].classList.add("activo");
        }
      });
    }, { rootMargin: "-45% 0px -50% 0px" });
    Object.keys(mapa).forEach(function (id) { var s = document.getElementById(id); if (s) obs.observe(s); });
  }

  /* Aparición suave */
  var reducir = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var aparecen = document.querySelectorAll(".aparece");
  if (!reducir && "IntersectionObserver" in window) {
    var obs2 = new IntersectionObserver(function (entradas) {
      entradas.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add("visto"); obs2.unobserve(en.target); } });
    }, { rootMargin: "0px 0px -10% 0px" });
    aparecen.forEach(function (el) { obs2.observe(el); });
  } else {
    aparecen.forEach(function (el) { el.classList.add("visto"); });
  }

  /* Carruseles: puntos, flechas, teclado y arrastre con ratón */
  document.querySelectorAll(".carrusel").forEach(function (car) {
    var pista = car.querySelector(".pista");
    var tarjetas = pista.querySelectorAll(".tarjeta");
    var puntos = car.querySelector(".puntos");
    var ant = car.querySelector("[data-ant]");
    var sig = car.querySelector("[data-sig]");
    if (!tarjetas.length) return;

    function paso() { return tarjetas.length > 1 ? tarjetas[1].offsetLeft - tarjetas[0].offsetLeft : pista.clientWidth; }
    function actual() { return Math.round(pista.scrollLeft / paso()); }
    function ir(i) { pista.scrollTo({ left: i * paso(), behavior: reducir ? "auto" : "smooth" }); }

    var botones = [];
    tarjetas.forEach(function (t, i) {
      var b = document.createElement("button");
      b.type = "button";
      b.setAttribute("aria-label", "Ir a " + (t.querySelector("h3") ? t.querySelector("h3").textContent : "tarjeta " + (i + 1)));
      b.addEventListener("click", function () { ir(i); });
      puntos.appendChild(b);
      botones.push(b);
    });

    function pintar() {
      var max = pista.scrollWidth - pista.clientWidth - 2;
      var i = pista.scrollLeft >= max ? tarjetas.length - 1 : actual();
      botones.forEach(function (b, j) { b.setAttribute("aria-current", j === i ? "true" : "false"); });
      if (ant) ant.disabled = pista.scrollLeft <= 2;
      if (sig) sig.disabled = pista.scrollLeft >= max;
    }
    pista.addEventListener("scroll", function () { window.requestAnimationFrame(pintar); }, { passive: true });
    window.addEventListener("resize", pintar);
    if (ant) ant.addEventListener("click", function () { ir(Math.max(0, actual() - 1)); });
    if (sig) sig.addEventListener("click", function () { ir(Math.min(tarjetas.length - 1, actual() + 1)); });
    pista.addEventListener("keydown", function (e) {
      if (e.key === "ArrowRight") { e.preventDefault(); ir(Math.min(tarjetas.length - 1, actual() + 1)); }
      if (e.key === "ArrowLeft") { e.preventDefault(); ir(Math.max(0, actual() - 1)); }
    });

    /* Arrastre con ratón (en táctil ya desliza solo) */
    var x0 = 0, s0 = 0, abajo = false, movido = false;
    pista.addEventListener("pointerdown", function (e) {
      if (e.pointerType !== "mouse") return;
      abajo = true; movido = false; x0 = e.clientX; s0 = pista.scrollLeft;
    });
    window.addEventListener("pointermove", function (e) {
      if (!abajo) return;
      var dx = e.clientX - x0;
      if (Math.abs(dx) > 4) { movido = true; pista.classList.add("arrastrando"); }
      pista.scrollLeft = s0 - dx;
    });
    window.addEventListener("pointerup", function () {
      if (!abajo) return;
      abajo = false;
      if (movido) { pista.classList.remove("arrastrando"); ir(actual()); }
    });
    pintar();
  });
})();

/* Asistente de la web (respuestas preparadas, sin servidor) */
(function () {
  var raiz = document.querySelector(".bot"), datosEl = document.getElementById("bot-datos");
  if (!raiz || !datosEl) return;
  var D; try { D = JSON.parse(datosEl.textContent); } catch (e) { return; }
  var panel = raiz.querySelector(".bot-panel"), boton = raiz.querySelector(".bot-boton");
  var msgs = raiz.querySelector(".bot-msgs"), form = raiz.querySelector(".bot-form"), input = raiz.querySelector("#bot-texto");
  var temas = {}, historial = [], empezado = false;
  D.temas.forEach(function (t) { temas[t.id] = t; });
  function norm(s) { return (s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9ñ ]/g, " ").replace(/\s+/g, " ").trim(); }
  function bajar() { msgs.scrollTop = msgs.scrollHeight; }
  function burbuja(txt, quien) {
    var p = document.createElement("div"); p.className = "bot-m bot-m--" + quien; p.textContent = txt;
    msgs.appendChild(p); bajar(); return p;
  }
  function correoUrl() {
    var cuerpo = "Hola Juanra,\n\n" + (historial.length ? "Te escribo desde tu web. Te preguntaba:\n- " + historial.join("\n- ") + "\n\n" : "") + "Mi nombre y empresa: \n";
    return "mailto:" + D.correo + "?subject=" + encodeURIComponent(D.correo_asunto || "Consulta") + "&body=" + encodeURIComponent(cuerpo);
  }
  function opciones(ids, conCorreo) {
    var c = document.createElement("div"); c.className = "bot-ops";
    (ids || []).forEach(function (id) {
      var t = temas[id]; if (!t || !t.boton) return;
      var b = document.createElement("button"); b.type = "button"; b.className = "bot-op"; b.textContent = t.boton;
      b.addEventListener("click", function () { burbuja(t.boton, "yo"); responder(t); });
      c.appendChild(b);
    });
    if (conCorreo && D.agenda) {
      var ag = document.createElement("a"); ag.className = "bot-op bot-op--correo"; ag.href = D.agenda; ag.target = "_blank"; ag.rel = "noopener"; ag.textContent = "Reservar una reunión";
      c.appendChild(ag);
    }
    if (conCorreo) {
      var a = document.createElement("a"); a.className = "bot-op bot-op--correo"; a.href = correoUrl(); a.textContent = "Escribir a Juanra";
      c.appendChild(a);
    }
    if (c.children.length) { msgs.appendChild(c); bajar(); }
  }
  function responder(t) {
    setTimeout(function () {
      var p = burbuja(t.texto, "bot");
      if (t.enlace) {
        var a = document.createElement("a"); a.className = "bot-link"; a.href = t.enlace.url; a.textContent = t.enlace.texto + " →";
        if (/^https?:/.test(t.enlace.url)) { a.target = "_blank"; a.rel = "noopener"; }
        p.appendChild(document.createElement("br")); p.appendChild(a);
      }
      opciones(t.siguientes, t.accion === "correo" || !(t.siguientes || []).length || t.siguientes.indexOf("contacto") < 0);
    }, 350);
  }
  function buscar(q) {
    var n = " " + norm(q) + " ", mejor = null, max = 0;
    D.temas.forEach(function (t) {
      var p = 0;
      (t.claves || []).forEach(function (k) {
        var kk = norm(k); if (!kk) return;
        if (n.indexOf(" " + kk + " ") >= 0) p += 3 + kk.split(" ").length;
        else if (kk.length > 4 && n.indexOf(kk.slice(0, -1)) >= 0) p += 1;
      });
      if (p > max) { max = p; mejor = t; }
    });
    return max >= 2 ? mejor : null;
  }
  function empezar() {
    if (empezado) return; empezado = true;
    burbuja(D.saludo, "bot"); opciones(D.inicio, false);
  }
  function abrir(si) {
    panel.hidden = !si; boton.setAttribute("aria-expanded", si ? "true" : "false"); raiz.classList.toggle("abierto", si);
    if (si) { empezar(); setTimeout(function () { input.focus(); }, 50); }
  }
  boton.addEventListener("click", function () { abrir(panel.hidden); });
  raiz.querySelector(".bot-cerrar").addEventListener("click", function () { abrir(false); boton.focus(); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && !panel.hidden) abrir(false); });
  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var q = input.value.trim(); if (!q) return;
    input.value = ""; burbuja(q, "yo"); historial.push(q);
    var t = buscar(q);
    if (t) responder(t);
    else setTimeout(function () { burbuja(D.no_entiendo, "bot"); opciones(["servicios", "formacion-equipos"], true); }, 350);
  });
})();

/* «Hablemos» de Ciclista: el sonido del vídeo suena cuando el vídeo está en pantalla y se apaga al salir.
   Los navegadores solo dejan poner sonido después de que la persona haya tocado o pulsado algo en la página,
   así que el sonido se activa con la primera interacción (o con el botón) y queda el botón para silenciarlo. */
(function () {
  var sec = document.querySelector(".cierre--video");
  if (!sec) return;
  var v = sec.querySelector(".cierre-video");
  var b = sec.querySelector(".cierre-sonido");
  if (!v || !b) return;
  if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) { b.hidden = true; return; }
  var guardado = null;
  try { guardado = sessionStorage.getItem("jd-sonido"); } catch (e) {}
  var permitido = false, silenciado = guardado === "no", visible = false, temporizador = null;

  function fundido(destino, alAcabar) {
    clearInterval(temporizador);
    var pasos = 12, i = 0, inicio = v.muted ? 0 : v.volume;
    temporizador = setInterval(function () {
      i++;
      try { v.volume = Math.max(0, Math.min(1, inicio + (destino - inicio) * (i / pasos))); } catch (e) {}
      if (i >= pasos) { clearInterval(temporizador); if (alAcabar) alAcabar(); }
    }, 35);
  }
  function boton() {
    var on = permitido && !silenciado;
    b.setAttribute("aria-pressed", on ? "true" : "false");
    b.classList.toggle("activo", on);
    b.querySelector(".cierre-sonido-texto").textContent = on ? "Silenciar" : "Activar sonido";
  }
  function aplicar() {
    if (permitido && !silenciado && visible) {
      try { v.volume = 0; } catch (e) {}
      v.muted = false;
      var p = v.play();
      if (p && p.catch) p.catch(function () { v.muted = true; v.play(); permitido = false; boton(); });
      if (v.paused) { v.muted = true; v.play(); }
      fundido(1);
    } else if (!v.muted) {
      fundido(0, function () { v.muted = true; });
    }
    boton();
  }
  function primeraInteraccion(e) {
    if (b.contains(e.target)) return;
    if (!permitido) { permitido = true; aplicar(); }
    ["pointerdown", "keydown", "touchend"].forEach(function (t) { document.removeEventListener(t, primeraInteraccion, true); });
  }
  ["pointerdown", "keydown", "touchend"].forEach(function (t) { document.addEventListener(t, primeraInteraccion, true); });

  b.addEventListener("click", function () {
    if (permitido && !silenciado) { silenciado = true; } else { permitido = true; silenciado = false; }
    try { sessionStorage.setItem("jd-sonido", silenciado ? "no" : "si"); } catch (e) {}
    aplicar();
  });
  if ("IntersectionObserver" in window) {
    new IntersectionObserver(function (entradas) {
      visible = entradas[0].isIntersecting;
      aplicar();
    }, { threshold: 0.5 }).observe(sec);
  }
  document.addEventListener("visibilitychange", function () { if (document.hidden && !v.muted) { v.muted = true; } else if (!document.hidden) { aplicar(); } });
  boton();
})();

/* Navidad: copos de nieve y «Merry Christmas» hasta el 1 de enero incluido (se quita solo) */
(function () {
  var hoy = new Date(), m = hoy.getMonth(), d = hoy.getDate();
  if (!((m === 11 && d >= 1) || (m === 0 && d <= 1))) return;
  var quieto = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* Rótulo bajo la cabecera */
  var r = document.createElement("div");
  r.setAttribute("role", "note");
  r.style.cssText = "position:fixed;top:calc(var(--header-h) + 10px);left:50%;transform:translateX(-50%);z-index:45;display:flex;align-items:center;gap:12px;padding:8px 10px 8px 18px;background:rgba(0,0,0,.72);border:1px solid rgba(255,255,255,.14);border-radius:999px;backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);font-family:var(--font-condensed);font-weight:700;font-size:14px;letter-spacing:5px;text-transform:uppercase;color:#fff;white-space:nowrap;opacity:0;transition:opacity .8s;pointer-events:auto";
  r.innerHTML = '<span aria-hidden="true" style="color:var(--orange);font-size:16px;letter-spacing:0">❄</span>Merry Christmas'
    + '<button type="button" aria-label="Cerrar" style="border:0;background:none;color:rgba(255,255,255,.5);font-size:18px;line-height:1;cursor:pointer;padding:0 4px">×</button>';
  var cerrado = false;
  try { cerrado = sessionStorage.getItem("jd-navidad") === "1"; } catch (e) {}
  if (!cerrado) {
    document.body.appendChild(r);
    requestAnimationFrame(function () { r.style.opacity = "1"; });
    r.querySelector("button").addEventListener("click", function () {
      r.style.opacity = "0";
      setTimeout(function () { r.remove(); }, 800);
      try { sessionStorage.setItem("jd-navidad", "1"); } catch (e) {}
    });
  }

  /* Copos de nieve */
  if (quieto) return;
  var c = document.createElement("canvas");
  c.setAttribute("aria-hidden", "true");
  c.style.cssText = "position:fixed;inset:0;width:100%;height:100%;z-index:44;pointer-events:none";
  document.body.appendChild(c);
  var ctx = c.getContext("2d"), dpr = Math.min(window.devicePixelRatio || 1, 2), W, H, copos = [];
  function medir() {
    W = window.innerWidth; H = window.innerHeight;
    c.width = W * dpr; c.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    var n = Math.round(Math.min(110, W * H / 14000));
    while (copos.length < n) copos.push(nuevo(true));
    copos.length = n;
  }
  function nuevo(enPantalla) {
    var r = 0.8 + Math.pow(Math.random(), 2) * 3;
    return { x: Math.random() * W, y: enPantalla ? Math.random() * H : -10, r: r, v: 0.3 + r * 0.25, f: Math.random() * 6.28, a: 0.35 + Math.random() * 0.55 };
  }
  var antes = performance.now();
  function paso(t) {
    var dt = Math.min(50, t - antes) / 16.7; antes = t;
    ctx.clearRect(0, 0, W, H);
    for (var i = 0; i < copos.length; i++) {
      var p = copos[i];
      p.f += 0.01 * dt; p.y += p.v * dt; p.x += Math.sin(p.f) * 0.35 * dt;
      if (p.y > H + 10) copos[i] = p = nuevo(false);
      ctx.globalAlpha = p.a; ctx.fillStyle = "#fff";
      ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, 6.2832); ctx.fill();
    }
    if (!document.hidden) requestAnimationFrame(paso);
  }
  medir();
  window.addEventListener("resize", medir);
  document.addEventListener("visibilitychange", function () { if (!document.hidden) { antes = performance.now(); requestAnimationFrame(paso); } });
  requestAnimationFrame(paso);
})();

/* Año nuevo en la portada: globos dorados «2027» que se inflan, confeti y el logo que salta (31 dic – 3 ene) */
(function () {
  var portada = document.querySelector(".portada");
  if (!portada) return;
  var hoy = new Date(), m = hoy.getMonth(), d = hoy.getDate();
  if (!((m === 11 && d >= 31) || (m === 0 && d <= 3)) && !/[?&]anonuevo/.test(location.search)) return;
  var ano = m === 11 ? hoy.getFullYear() + 1 : hoy.getFullYear();
  var quieto = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  var css = document.createElement("style");
  css.textContent =
    ".globos{position:absolute;left:50%;top:50%;z-index:6;display:flex;gap:clamp(2px,.6vw,8px);transform:translate(-50%,-62%);cursor:pointer;-webkit-tap-highlight-color:transparent;filter:drop-shadow(0 18px 24px rgba(0,0,0,.55))}" +
    ".globo{width:clamp(50px,7.4vw,104px);transform-origin:50% 92%;transform:scale(.08) translateY(80px);opacity:0}" +
    ".globo svg{display:block;width:100%;height:auto;overflow:visible}" +
    ".globos.vivo .globo{animation:globo-inflar .9s cubic-bezier(.34,1.56,.64,1) forwards,globo-flotar 3.2s ease-in-out infinite;animation-delay:var(--r),calc(var(--r) + .9s)}" +
    ".globos.desinflar .globo{animation:globo-desinflar .35s ease-in forwards;animation-delay:calc(var(--r) / 3)}" +
    "@keyframes globo-inflar{0%{transform:scale(.08) translateY(80px) rotate(var(--g));opacity:0}35%{opacity:1}100%{transform:scale(1) translateY(0) rotate(var(--g));opacity:1}}" +
    "@keyframes globo-flotar{0%,100%{transform:translateY(0) rotate(var(--g))}50%{transform:translateY(-9px) rotate(calc(var(--g) * -1))}}" +
    "@keyframes globo-desinflar{to{transform:scale(.06) translateY(60px) rotate(var(--g));opacity:0}}" +
    ".globos-rotulo{position:absolute;left:50%;top:calc(100% + 14px);transform:translateX(-50%);white-space:nowrap;font-family:var(--font-condensed);font-weight:700;font-size:clamp(13px,1.2vw,16px);letter-spacing:6px;text-transform:uppercase;color:#fff;opacity:0;transition:opacity .6s .9s;text-shadow:0 2px 12px rgba(0,0,0,.8)}" +
    ".globos.vivo .globos-rotulo{opacity:1}" +
    ".logo-nombre .salta{font-weight:inherit;display:inline-block;transition:transform .5s cubic-bezier(.34,1.56,.64,1)}" +
    "@media (max-width:760px){.globos{top:calc(var(--header-h) + 118px);transform:translate(-50%,0)}.globo{width:12vw}.globos-rotulo{top:calc(100% + 8px)}}";
  document.head.appendChild(css);

  /* Números en forma de globo de papel dorado: trazo grueso redondeado + brillo */
  var trazos = {
    "0": "M50 22 C22 22 20 52 20 70 C20 90 24 118 50 118 C76 118 80 90 80 70 C80 52 78 22 50 22 Z",
    "1": "M32 40 L56 22 L56 118",
    "2": "M20 46 C20 16 80 14 80 44 C80 68 42 86 22 118 L82 118",
    "3": "M22 32 C40 14 80 18 78 46 C76 66 52 68 46 68 C60 68 82 74 80 96 C78 122 36 124 20 106",
    "4": "M64 118 L64 22 L18 88 L86 88",
    "5": "M78 22 L28 22 L24 64 C44 54 80 56 80 88 C80 120 36 124 20 104",
    "6": "M74 26 C40 16 20 46 20 80 C20 106 34 118 50 118 C70 118 80 104 80 86 C80 66 66 56 50 56 C36 56 24 64 21 78",
    "7": "M18 22 L84 22 L44 118",
    "8": "M50 68 C30 68 24 56 24 44 C24 28 36 20 50 20 C64 20 76 28 76 44 C76 56 70 68 50 68 C30 68 20 80 20 94 C20 110 34 120 50 120 C66 120 80 110 80 94 C80 80 70 68 50 68 Z",
    "9": "M79 62 C76 76 64 84 50 84 C34 84 20 74 20 54 C20 34 34 22 50 22 C68 22 80 36 80 58 C80 92 62 118 26 114"
  };
  var n = 0;
  function globo(c) {
    var id = "gl" + (n++), p = trazos[c];
    return '<svg viewBox="0 0 100 140" aria-hidden="true"><defs>' +
      '<linearGradient id="' + id + '" x1="0" y1="0" x2=".35" y2="1">' +
      '<stop offset="0" stop-color="#fff3c4"/><stop offset=".22" stop-color="#f3c75a"/><stop offset=".5" stop-color="#c98d1e"/>' +
      '<stop offset=".72" stop-color="#f1c45a"/><stop offset="1" stop-color="#8d5a0c"/></linearGradient></defs>' +
      '<path d="' + p + '" fill="none" stroke="#6f4608" stroke-width="35" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<path d="' + p + '" fill="none" stroke="url(#' + id + ')" stroke-width="31" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<path d="' + p + '" fill="none" stroke="#fff" stroke-opacity=".22" stroke-width="16" stroke-linecap="round" stroke-linejoin="round" transform="translate(-3 -4)"/>' +
      '<path d="' + p + '" fill="none" stroke="#fff" stroke-opacity=".75" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="14 26" transform="translate(-7 -8)"/>' +
      '</svg>';
  }

  var caja = document.createElement("div");
  caja.className = "globos";
  caja.setAttribute("role", "img");
  caja.setAttribute("aria-label", "Feliz " + ano);
  String(ano).split("").forEach(function (c, i) {
    var g = document.createElement("div");
    g.className = "globo";
    g.style.setProperty("--r", (i * 0.12) + "s");
    g.style.setProperty("--g", ([-6, 4, -3, 7][i % 4]) + "deg");
    g.innerHTML = globo(c);
    caja.appendChild(g);
  });
  var rot = document.createElement("div");
  rot.className = "globos-rotulo";
  rot.textContent = "Feliz " + ano;
  caja.appendChild(rot);
  if (getComputedStyle(portada).position === "static") portada.style.position = "relative";
  portada.appendChild(caja);

  /* Letras del logo, para que salten */
  var nombre = document.querySelector(".logo-nombre"), letras = [];
  if (nombre && !quieto) {
    (function envolver(nodo) {
      Array.prototype.slice.call(nodo.childNodes).forEach(function (h) {
        if (h.nodeType === 3) {
          var f = document.createDocumentFragment();
          h.textContent.split("").forEach(function (ch) {
            var s = document.createElement("span");
            s.className = "salta"; s.textContent = ch;
            if (ch === " ") s.style.width = ".28em";
            f.appendChild(s); letras.push(s);
          });
          nodo.replaceChild(f, h);
        } else if (h.nodeType === 1) envolver(h);
      });
    })(nombre);
  }
  function saltar() {
    letras.forEach(function (s, i) {
      setTimeout(function () {
        s.style.transform = "translateY(-" + (4 + Math.random() * 6) + "px) rotate(" + (Math.random() * 24 - 12) + "deg)";
        setTimeout(function () { s.style.transform = ""; }, 380);
      }, i * 35);
    });
  }

  /* Confeti */
  var lienzo = document.createElement("canvas"), ctx = lienzo.getContext("2d"), trozos = [], corriendo = false;
  lienzo.setAttribute("aria-hidden", "true");
  lienzo.style.cssText = "position:fixed;inset:0;width:100%;height:100%;z-index:46;pointer-events:none";
  document.body.appendChild(lienzo);
  function medir() {
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    lienzo.width = innerWidth * dpr; lienzo.height = innerHeight * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  medir(); addEventListener("resize", medir);
  var colores = ["#FF671F", "#ffffff", "#f3c75a", "#c98d1e", "#ffd9c2"];
  function estallar() {
    if (quieto) return;
    var r = caja.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height * 0.4;
    for (var i = 0; i < 140; i++) {
      var a = Math.random() * Math.PI * 2, v = 3 + Math.random() * 9;
      trozos.push({ x: cx + (Math.random() - .5) * r.width * .8, y: cy, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 5,
        w: 4 + Math.random() * 6, h: 3 + Math.random() * 4, g: Math.random() * 6, vg: (Math.random() - .5) * .4,
        c: colores[i % colores.length], vida: 1 });
    }
    if (!corriendo) { corriendo = true; requestAnimationFrame(paso); }
  }
  function paso() {
    ctx.clearRect(0, 0, innerWidth, innerHeight);
    trozos = trozos.filter(function (t) { return t.vida > 0 && t.y < innerHeight + 20; });
    trozos.forEach(function (t) {
      t.vx *= .985; t.vy = t.vy * .985 + .22; t.x += t.vx; t.y += t.vy; t.g += t.vg; t.vida -= .006;
      ctx.save(); ctx.globalAlpha = Math.max(0, Math.min(1, t.vida * 2)); ctx.translate(t.x, t.y); ctx.rotate(t.g);
      ctx.fillStyle = t.c; ctx.fillRect(-t.w / 2, -t.h / 2, t.w, t.h * Math.abs(Math.cos(t.g * 2))); ctx.restore();
    });
    if (trozos.length) requestAnimationFrame(paso); else { corriendo = false; ctx.clearRect(0, 0, innerWidth, innerHeight); }
  }

  /* Secuencia: se inflan al entrar; al pasar el ratón por el logo o al tocar los globos, otra vez */
  var ocupado = false;
  function fiesta() {
    if (ocupado) return;
    ocupado = true;
    caja.classList.remove("vivo", "desinflar");
    void caja.offsetWidth;
    caja.classList.add("vivo");
    setTimeout(function () { estallar(); saltar(); }, 650);
    setTimeout(function () { ocupado = false; }, 1600);
  }
  function repetir() {
    if (ocupado) return;
    caja.classList.add("desinflar");
    setTimeout(fiesta, 420);
  }
  if (quieto) { caja.querySelectorAll(".globo").forEach(function (g) { g.style.transform = "none"; g.style.opacity = "1"; }); rot.style.opacity = "1"; }
  else setTimeout(fiesta, 700);
  caja.addEventListener("click", repetir);
  var logo = document.querySelector(".logo");
  if (logo) logo.addEventListener("mouseenter", repetir);
})();

/* Reyes en la portada: la estrella de Oriente cruza el cielo, tres coronas doradas y lluvia de regalos (4 al 6 de enero) */
(function () {
  var portada = document.querySelector(".portada");
  if (!portada) return;
  var hoy = new Date(), m = hoy.getMonth(), d = hoy.getDate();
  if (!(m === 0 && d >= 4 && d <= 6) && !/[?&]reyes/.test(location.search)) return;
  var quieto = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  var css = document.createElement("style");
  css.textContent =
    ".reyes{position:absolute;left:50%;top:50%;z-index:6;transform:translate(-50%,-58%);display:flex;flex-direction:column;align-items:center;cursor:pointer;-webkit-tap-highlight-color:transparent}" +
    ".reyes-coronas{display:flex;align-items:flex-end;gap:clamp(6px,1.2vw,18px);filter:drop-shadow(0 16px 22px rgba(0,0,0,.6))}" +
    ".corona{width:clamp(70px,9vw,124px);transform-origin:50% 100%;transform:scale(.1) translateY(70px);opacity:0}" +
    ".corona:nth-child(2){width:clamp(84px,10.8vw,148px)}" +
    ".corona svg{display:block;width:100%;height:auto;overflow:visible}" +
    ".reyes.vivo .corona{animation:corona-sale .85s cubic-bezier(.34,1.56,.64,1) forwards,corona-flota 3.4s ease-in-out infinite;animation-delay:var(--r),calc(var(--r) + .85s)}" +
    ".reyes.guardar .corona{animation:corona-baja .3s ease-in forwards;animation-delay:calc(var(--r) / 3)}" +
    "@keyframes corona-sale{0%{transform:scale(.1) translateY(70px) rotate(var(--g));opacity:0}35%{opacity:1}100%{transform:scale(1) translateY(0) rotate(var(--g));opacity:1}}" +
    "@keyframes corona-flota{0%,100%{transform:translateY(0) rotate(var(--g))}50%{transform:translateY(-8px) rotate(calc(var(--g) * -1))}}" +
    "@keyframes corona-baja{to{transform:scale(.08) translateY(50px) rotate(var(--g));opacity:0}}" +
    ".reyes-rotulo{margin-top:16px;white-space:nowrap;font-family:var(--font-condensed);font-weight:700;font-size:clamp(13px,1.2vw,16px);letter-spacing:6px;text-transform:uppercase;color:#fff;opacity:0;transition:opacity .6s 1s;text-shadow:0 2px 12px rgba(0,0,0,.8)}" +
    ".reyes.vivo .reyes-rotulo{opacity:1}" +
    ".logo-nombre .salta{font-weight:inherit;display:inline-block;transition:transform .5s cubic-bezier(.34,1.56,.64,1)}" +
    "@media (max-width:760px){.reyes{top:calc(var(--header-h) + 118px);transform:translate(-50%,0)}.corona{width:17vw}.corona:nth-child(2){width:21vw}.reyes-rotulo{margin-top:10px}}";
  document.head.appendChild(css);

  /* Tres coronas distintas, de oro con joyas */
  var n = 0;
  function oro(id) {
    return '<linearGradient id="' + id + '" x1="0" y1="0" x2=".3" y2="1">' +
      '<stop offset="0" stop-color="#fff3c4"/><stop offset=".25" stop-color="#f3c75a"/><stop offset=".55" stop-color="#c98d1e"/>' +
      '<stop offset=".78" stop-color="#f1c45a"/><stop offset="1" stop-color="#8d5a0c"/></linearGradient>';
  }
  function joya(x, y, r, c) {
    return '<circle cx="' + x + '" cy="' + y + '" r="' + r + '" fill="' + c + '" stroke="#6f4608" stroke-width="1.5"/>' +
      '<circle cx="' + (x - r * .35) + '" cy="' + (y - r * .35) + '" r="' + (r * .32) + '" fill="#fff" opacity=".8"/>';
  }
  var formas = [
    /* 1: cinco puntas con perlas */
    function (g) {
      return '<path d="M10 100 L6 34 L30 62 L42 22 L60 58 L78 22 L90 62 L114 34 L110 100 Z" fill="url(#' + g + ')" stroke="#6f4608" stroke-width="3" stroke-linejoin="round"/>' +
        '<rect x="8" y="96" width="104" height="22" rx="4" fill="url(#' + g + ')" stroke="#6f4608" stroke-width="3"/>' +
        ['<circle cx="6" cy="32" r="6"/>', '<circle cx="42" cy="20" r="6"/>', '<circle cx="78" cy="20" r="6"/>', '<circle cx="114" cy="32" r="6"/>'].join("").replace(/<circle/g, '<circle fill="#fff8e6" stroke="#6f4608" stroke-width="1.5"') +
        joya(30, 107, 5.5, "#d6402e") + joya(60, 107, 6.5, "#2f6fd6") + joya(90, 107, 5.5, "#2e9e5b") + joya(60, 72, 6, "#d6402e");
    },
    /* 2: la del centro, alta, con cruz y arco */
    function (g) {
      return '<path d="M14 104 C10 70 18 44 36 30 C44 54 50 60 60 40 C70 60 76 54 84 30 C102 44 110 70 106 104 Z" fill="url(#' + g + ')" stroke="#6f4608" stroke-width="3" stroke-linejoin="round"/>' +
        '<path d="M60 40 L60 8 M50 18 L70 18" stroke="url(#' + g + ')" stroke-width="7" stroke-linecap="round"/>' +
        '<path d="M60 40 L60 8 M50 18 L70 18" stroke="#6f4608" stroke-width="1.5" stroke-linecap="round" opacity=".5"/>' +
        '<rect x="10" y="100" width="100" height="24" rx="4" fill="url(#' + g + ')" stroke="#6f4608" stroke-width="3"/>' +
        joya(28, 112, 6, "#2e9e5b") + joya(60, 112, 8, "#d6402e") + joya(92, 112, 6, "#2f6fd6") + joya(60, 74, 7, "#2f6fd6") + joya(36, 80, 4.5, "#d6402e") + joya(84, 80, 4.5, "#d6402e");
    },
    /* 3: tres puntas redondeadas */
    function (g) {
      return '<path d="M12 100 L10 46 C24 52 30 60 34 70 C40 48 50 34 60 26 C70 34 80 48 86 70 C90 60 96 52 110 46 L108 100 Z" fill="url(#' + g + ')" stroke="#6f4608" stroke-width="3" stroke-linejoin="round"/>' +
        '<rect x="8" y="96" width="104" height="22" rx="4" fill="url(#' + g + ')" stroke="#6f4608" stroke-width="3"/>' +
        joya(10, 44, 6.5, "#d6402e") + joya(60, 24, 7.5, "#2e9e5b") + joya(110, 44, 6.5, "#2f6fd6") +
        joya(34, 107, 5, "#2f6fd6") + joya(60, 107, 6, "#2e9e5b") + joya(86, 107, 5, "#d6402e");
    }
  ];
  function corona(i) {
    var g = "or" + (n++);
    return '<svg viewBox="0 0 120 128" aria-hidden="true"><defs>' + oro(g) + '</defs>' + formas[i](g) +
      '<path d="M18 92 C40 86 80 86 102 92" stroke="#fff" stroke-opacity=".45" stroke-width="3" fill="none" stroke-linecap="round"/></svg>';
  }

  var caja = document.createElement("div");
  caja.className = "reyes";
  caja.setAttribute("role", "img");
  caja.setAttribute("aria-label", "Felices Reyes");
  var fila = document.createElement("div");
  fila.className = "reyes-coronas";
  [0, 1, 2].forEach(function (i) {
    var c = document.createElement("div");
    c.className = "corona";
    c.style.setProperty("--r", [0.15, 0, 0.3][i] + "s");
    c.style.setProperty("--g", [-8, 0, 8][i] + "deg");
    c.innerHTML = corona(i);
    fila.appendChild(c);
  });
  caja.appendChild(fila);
  var rot = document.createElement("div");
  rot.className = "reyes-rotulo";
  rot.textContent = "Felices Reyes";
  caja.appendChild(rot);
  if (getComputedStyle(portada).position === "static") portada.style.position = "relative";
  portada.appendChild(caja);

  /* Letras del logo */
  var nombre = document.querySelector(".logo-nombre"), letras = [];
  if (nombre && !quieto) {
    (function envolver(nodo) {
      Array.prototype.slice.call(nodo.childNodes).forEach(function (h) {
        if (h.nodeType === 3) {
          var f = document.createDocumentFragment();
          h.textContent.split("").forEach(function (ch) {
            var s = document.createElement("span");
            s.className = "salta"; s.textContent = ch;
            if (ch === " ") s.style.width = ".28em";
            f.appendChild(s); letras.push(s);
          });
          nodo.replaceChild(f, h);
        } else if (h.nodeType === 1) envolver(h);
      });
    })(nombre);
  }
  function saltar() {
    letras.forEach(function (s, i) {
      setTimeout(function () {
        s.style.transform = "translateY(-" + (4 + Math.random() * 6) + "px) rotate(" + (Math.random() * 24 - 12) + "deg)";
        setTimeout(function () { s.style.transform = ""; }, 380);
      }, i * 35);
    });
  }

  /* Cielo: estrella de Oriente con estela, polvo dorado y regalos que caen */
  var lienzo = document.createElement("canvas"), ctx = lienzo.getContext("2d");
  lienzo.setAttribute("aria-hidden", "true");
  lienzo.style.cssText = "position:fixed;inset:0;width:100%;height:100%;z-index:46;pointer-events:none";
  document.body.appendChild(lienzo);
  function medir() {
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    lienzo.width = innerWidth * dpr; lienzo.height = innerHeight * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  medir(); addEventListener("resize", medir);

  var estrella = null, polvo = [], regalos = [], corriendo = false;
  var colRegalo = [["#FF671F", "#fff"], ["#d6402e", "#f3c75a"], ["#2f6fd6", "#f3c75a"], ["#2e9e5b", "#fff"], ["#ffffff", "#FF671F"]];
  function destino() {
    var r = fila.getBoundingClientRect();
    return { x: r.left + r.width / 2, y: Math.max(r.top - Math.min(70, innerHeight * .08), 90) };
  }
  function lanzarEstrella() {
    var fin = destino();
    estrella = { x0: -60, y0: innerHeight * .12, x1: fin.x, y1: fin.y, t: 0 };
    arrancar();
  }
  function lluvia() {
    var r = fila.getBoundingClientRect();
    for (var i = 0; i < 26; i++) {
      var c = colRegalo[i % colRegalo.length];
      regalos.push({ x: r.left + Math.random() * r.width, y: r.top + r.height * .3, vx: (Math.random() - .5) * 10, vy: -4 - Math.random() * 7,
        s: 9 + Math.random() * 9, g: Math.random() * 6, vg: (Math.random() - .5) * .2, c: c[0], l: c[1], vida: 1 });
    }
    for (var j = 0; j < 90; j++) {
      var a = Math.random() * Math.PI * 2, v = 2 + Math.random() * 7;
      polvo.push({ x: r.left + r.width / 2, y: r.top + r.height * .4, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 3, r: 1 + Math.random() * 2, vida: 1, cae: .12 });
    }
    arrancar();
  }
  function arrancar() { if (!corriendo && !quieto) { corriendo = true; requestAnimationFrame(paso); } }
  function dibujarEstrella(x, y, R, brillo) {
    var grad = ctx.createRadialGradient(x, y, 0, x, y, R * 4);
    grad.addColorStop(0, "rgba(255,240,190," + (.55 * brillo) + ")"); grad.addColorStop(1, "rgba(255,200,80,0)");
    ctx.fillStyle = grad; ctx.beginPath(); ctx.arc(x, y, R * 4, 0, 6.2832); ctx.fill();
    ctx.fillStyle = "#fff6d8"; ctx.beginPath();
    for (var k = 0; k < 16; k++) {
      var ang = k * Math.PI / 8 - Math.PI / 2, rr = k % 4 === 0 ? R * 1.9 : (k % 2 === 0 ? R * .9 : R * .38);
      ctx.lineTo(x + Math.cos(ang) * rr, y + Math.sin(ang) * rr);
    }
    ctx.closePath(); ctx.fill();
  }
  var antes = performance.now();
  function paso(t) {
    var dt = Math.min(50, t - antes) / 16.7; antes = t;
    ctx.clearRect(0, 0, innerWidth, innerHeight);
    if (estrella) {
      var e = estrella;
      if (e.t < 1) {
        e.t = Math.min(1, e.t + .011 * dt);
        var k = 1 - Math.pow(1 - e.t, 3);
        e.x = e.x0 + (e.x1 - e.x0) * k;
        e.y = e.y0 + (e.y1 - e.y0) * k - Math.sin(k * Math.PI) * innerHeight * .1;
        for (var q = 0; q < 3; q++) polvo.push({ x: e.x, y: e.y, vx: (Math.random() - .5) * 1.2 - 1.2, vy: (Math.random() - .5) * 1.2, r: .8 + Math.random() * 2, vida: 1, cae: .03 });
        if (e.t === 1) { lluvia(); saltar(); }
      }
      var R = Math.min(16, innerWidth * .02) * (1 + .12 * Math.sin(t / 220));
      dibujarEstrella(e.x, e.y, R, 1);
    }
    polvo = polvo.filter(function (p) { return p.vida > 0; });
    polvo.forEach(function (p) {
      p.vx *= .97; p.vy = p.vy * .97 + p.cae; p.x += p.vx * dt; p.y += p.vy * dt; p.vida -= .012 * dt;
      ctx.globalAlpha = Math.max(0, p.vida); ctx.fillStyle = p.r > 2 ? "#fff3c4" : "#f3c75a";
      ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, 6.2832); ctx.fill();
    });
    ctx.globalAlpha = 1;
    regalos = regalos.filter(function (g) { return g.vida > 0 && g.y < innerHeight + 30; });
    regalos.forEach(function (g) {
      g.vx *= .99; g.vy += .2 * dt; g.x += g.vx * dt; g.y += g.vy * dt; g.g += g.vg * dt; g.vida -= .004 * dt;
      ctx.save(); ctx.globalAlpha = Math.max(0, Math.min(1, g.vida * 2)); ctx.translate(g.x, g.y); ctx.rotate(g.g);
      var s = g.s;
      ctx.fillStyle = g.c; ctx.fillRect(-s / 2, -s / 2, s, s);
      ctx.fillStyle = g.l; ctx.fillRect(-s * .1, -s / 2, s * .2, s); ctx.fillRect(-s / 2, -s * .1, s, s * .2);
      ctx.beginPath(); ctx.ellipse(-s * .18, -s * .62, s * .18, s * .12, -.5, 0, 6.2832); ctx.ellipse(s * .18, -s * .62, s * .18, s * .12, .5, 0, 6.2832); ctx.fill();
      ctx.restore();
    });
    if (estrella || polvo.length || regalos.length) requestAnimationFrame(paso);
    else corriendo = false;
  }

  /* Secuencia: la estrella cruza, salen las coronas y llueven regalos; al pasar por el logo o tocar las coronas, otra vez */
  var ocupado = false;
  function fiesta() {
    if (ocupado) return;
    ocupado = true;
    caja.classList.remove("vivo", "guardar");
    void caja.offsetWidth;
    caja.classList.add("vivo");
    setTimeout(lanzarEstrella, 250);
    setTimeout(function () { ocupado = false; }, 2200);
  }
  function repetir() {
    if (ocupado) return;
    caja.classList.add("guardar");
    estrella = null;
    setTimeout(fiesta, 380);
  }
  if (quieto) { caja.querySelectorAll(".corona").forEach(function (c) { c.style.transform = "none"; c.style.opacity = "1"; }); rot.style.opacity = "1"; }
  else setTimeout(fiesta, 700);
  caja.addEventListener("click", repetir);
  var logo = document.querySelector(".logo");
  if (logo) logo.addEventListener("mouseenter", repetir);
})();
