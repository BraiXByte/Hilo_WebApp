/* Hilo — frontend.
 * La API KEY nunca está aquí: el frontend solo habla con /api/* del
 * backend Flask, y es el backend quien llama a Gemini.
 * Memoria: localStorage (perfil, chat, tutoriales) + SQLite en el backend.
 */
(function () {
  "use strict";

  var LS = { profile: "hilo_profile", chat: "hilo_chat", tutorials: "hilo_tutorials", theme: "hilo_theme", onboarded: "hilo_onboarded" };

  var DEFAULT_PROFILE = {
    name: "Juan", trato: "Juan", age: 68,
    escolaridad: "No registrado aún", city: "CDMX", pension: "INAPAM",
    preference: "Quieres que te hable de manera sencilla y directa, te busque soluciones faciles de cumplir por tu cuenta y cerca de tu domicilio.",
    important: "Tienes una cuenta en Banco Bienestar donde recibes tu pension, tienes problemas para caminar distancias largas y sueles tomarte la presion cada tercer dia."
  };

  var state = { profile: DEFAULT_PROFILE, chat: [], tutorials: [], lastAnswer: null, status: null };

  function $(id) { return document.getElementById(id); }
  function loadLS(key, fallback) {
    try { var v = JSON.parse(localStorage.getItem(key)); return v == null ? fallback : v; } catch (e) { return fallback; }
  }
  function saveLS(key, value) { try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) {} }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function api(path, opts) {
    return fetch(path, Object.assign({ headers: { "Content-Type": "application/json" } }, opts || {}))
      .then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(j.error || ("Error " + r.status)); return j; }); });
  }

  /* ---- Tema claro / oscuro ---- */
  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    $("theme-btn").textContent = theme === "dark" ? "☀️ Modo Claro" : "🌙 Modo Oscuro";
    saveLS(LS.theme, theme);
  }
  $("theme-btn").addEventListener("click", function () {
    var cur = document.documentElement.getAttribute("data-theme");
    applyTheme(cur === "dark" ? "light" : "dark");
  });
  applyTheme(loadLS(LS.theme, "light"));

  /* ---- Navegación entre vistas ---- */
  function showView(name) {
    document.querySelectorAll(".view").forEach(function (v) { v.classList.remove("active"); });
    var el = $("view-" + name);
    if (el) el.classList.add("active");
    document.querySelectorAll(".bottom-nav button").forEach(function (b) {
      b.classList.toggle("active", b.getAttribute("data-nav") === name);
    });
    closeDrawer();
    window.scrollTo(0, 0);
    if (name === "tutorials") renderTutorials();
    if (name === "options") renderProfile();
  }
  document.querySelectorAll("[data-nav]").forEach(function (el) {
    el.addEventListener("click", function () { showView(el.getAttribute("data-nav")); });
  });

  /* ---- Drawer (pantalla 6) ---- */
  function openDrawer() { $("drawer").classList.add("open"); $("drawer-backdrop").classList.add("open"); }
  function closeDrawer() { $("drawer").classList.remove("open"); $("drawer-backdrop").classList.remove("open"); }
  $("menu-btn").addEventListener("click", openDrawer);
  $("drawer-close").addEventListener("click", closeDrawer);
  $("drawer-backdrop").addEventListener("click", closeDrawer);

  /* ---- Estado / perfil ---- */
  function renderProfile() {
    var p = state.profile;
    $("home-name").textContent = p.trato || p.name;
    $("opt-name").textContent = p.name;
    $("opt-trato").textContent = p.trato || p.name;
    $("opt-age").textContent = p.age;
    $("opt-city").textContent = p.city;
    $("opt-escolaridad").textContent = p.escolaridad;
    $("opt-pension").textContent = p.pension;
    $("opt-preference").textContent = p.preference;
    $("opt-important").textContent = p.important;
    ["name", "trato", "age", "escolaridad", "city", "preference", "important"].forEach(function (k) {
      var f = $("f-" + k); if (f) f.value = p[k] == null ? "" : p[k];
    });
  }

  $("profile-form").addEventListener("submit", function (e) {
    e.preventDefault();
    var data = {
      name: $("f-name").value.trim() || state.profile.name,
      trato: $("f-trato").value.trim(),
      age: parseInt($("f-age").value, 10) || state.profile.age,
      escolaridad: $("f-escolaridad").value.trim() || state.profile.escolaridad,
      city: $("f-city").value.trim() || state.profile.city,
      preference: $("f-preference").value.trim(),
      important: $("f-important").value.trim()
    };
    api("/api/profile", { method: "POST", body: JSON.stringify(data) })
      .then(function (p) {
        state.profile = p; saveLS(LS.profile, p); renderProfile();
        $("profile-saved").textContent = "Guardado. Ya me acuerdo de ti así.";
      })
      .catch(function (err) { $("profile-saved").textContent = "No se pudo guardar: " + err.message; });
  });

  /* ---- Chat ---- */
  function renderChat() {
    var log = $("chat-log");
    log.innerHTML = state.chat.map(function (m) {
      var steps = "";
      if (m.steps && m.steps.length) {
        var tag = m.numbered ? "ol" : "ul";
        steps = "<" + tag + ">" + m.steps.map(function (s) { return "<li>" + esc(s) + "</li>"; }).join("") + "</" + tag + ">";
      }
      var closing = m.closing ? '<div class="closing">' + esc(m.closing) + "</div>" : "";
      return '<div class="msg ' + (m.role === "user" ? "user" : "bot") + '"><div>' + esc(m.text) + "</div>" + steps + closing + "</div>";
    }).join("");
    log.scrollTop = log.scrollHeight;
  }

  function sendMessage(text) {
    text = (text || "").trim();
    if (!text) return;
    state.chat.push({ role: "user", text: text, steps: [], closing: "" });
    saveLS(LS.chat, state.chat); renderChat();
    showView("chat");
    var typing = { role: "assistant", text: "Estoy pensando, dame un momento…", steps: [] };
    state.chat.push(typing); renderChat();
    api("/api/chat", { method: "POST", body: JSON.stringify({ message: text }) })
      .then(function (ans) {
        state.chat.pop();
        state.chat.push({ role: "assistant", text: ans.intro, steps: ans.steps || [], numbered: !!ans.numbered, closing: ans.closing || "" });
        state.lastAnswer = ans;
        saveLS(LS.chat, state.chat); renderChat();
      })
      .catch(function (err) {
        state.chat.pop();
        state.chat.push({ role: "assistant", text: "No pude conectar con el servidor. Revisa que python app.py esté corriendo. (" + err.message + ")", steps: [] });
        saveLS(LS.chat, state.chat); renderChat();
      });
  }

  $("chat-send").addEventListener("click", function () { var v = $("chat-input").value; $("chat-input").value = ""; sendMessage(v); });
  $("chat-input").addEventListener("keydown", function (e) { if (e.key === "Enter") { var v = e.target.value; e.target.value = ""; sendMessage(v); } });
  $("home-send").addEventListener("click", function () { var v = $("home-input").value; $("home-input").value = ""; sendMessage(v); });
  $("home-input").addEventListener("keydown", function (e) { if (e.key === "Enter") { var v = e.target.value; e.target.value = ""; sendMessage(v); } });
  document.querySelectorAll("[data-example]").forEach(function (b) {
    b.addEventListener("click", function () { sendMessage(b.getAttribute("data-example")); });
  });

  $("save-last").addEventListener("click", function () {
    var a = state.lastAnswer;
    if (!a) { alert("Primero pregúntame algo para tener una respuesta que guardar."); return; }
    api("/api/tutorials", { method: "POST", body: JSON.stringify({ title: a.tutorialTitle || "Tutorial guardado", question: a.tutorialTitle || "", steps: [a.intro].concat(a.steps || []), numbered: !!a.numbered }) })
      .then(function () { return loadTutorials(); })
      .then(function () { alert("Guardado en Tutoriales."); showView("tutorials"); })
      .catch(function (err) { alert("No se pudo guardar: " + err.message); });
  });

  /* ---- Tutoriales ---- */
  function renderTutorials() {
    var grid = $("tut-grid");
    if (!state.tutorials.length) { grid.innerHTML = "<p>Todavía no tienes tutoriales guardados.</p>"; return; }
    grid.innerHTML = state.tutorials.map(function (t, i) {
      return '<button class="tut-card" data-tut="' + i + '"><h3>' + esc(t.title) + '</h3><p>' + esc((t.steps || []).length) + ' pasos · Toca para verlo</p></button>';
    }).join("");
    grid.querySelectorAll("[data-tut]").forEach(function (b) {
      b.addEventListener("click", function () { showTutorial(state.tutorials[parseInt(b.getAttribute("data-tut"), 10)]); });
    });
  }
  function showTutorial(t) {
    var d = $("tut-detail");
    d.style.display = "block";
    d.innerHTML = "<h3>" + esc(t.title) + "</h3><ol>" +
      (t.steps || []).map(function (s) { return "<li>" + esc(s) + "</li>"; }).join("") +
      '</ol><button class="delete-btn" id="tut-delete">🗑 Eliminar este tutorial</button>';
    $("tut-delete").addEventListener("click", function () {
      if (!confirm("¿Eliminar este tutorial?")) return;
      api("/api/tutorials/" + encodeURIComponent(t.id), { method: "DELETE" })
        .then(function () { d.style.display = "none"; return loadTutorials(); })
        .catch(function (err) { alert("No se pudo eliminar: " + err.message); });
    });
    d.scrollIntoView({ behavior: "smooth" });
  }
  function loadTutorials() {
    return api("/api/tutorials").then(function (ts) { state.tutorials = ts; saveLS(LS.tutorials, ts); renderTutorials(); });
  }
  $("tut-create-btn").addEventListener("click", function () {
    var title = $("tut-create-title").value.trim();
    var steps = $("tut-create-steps").value.split("\n").map(function (s) { return s.trim(); }).filter(Boolean);
    if (!title || !steps.length) { alert("Escribe el título y al menos un paso."); return; }
    api("/api/tutorials", { method: "POST", body: JSON.stringify({ title: title, question: title, steps: steps }) })
      .then(function () { $("tut-create-title").value = ""; $("tut-create-steps").value = ""; return loadTutorials(); })
      .catch(function (err) { alert("No se pudo guardar: " + err.message); });
  });

  /* ---- Exportar / importar (migración, sin QR/Bluetooth) ---- */
  function doExport() {
    window.open("/api/export", "_blank");
  }
  function doImport(file) {
    var reader = new FileReader();
    reader.onload = function () {
      try {
        var data = JSON.parse(reader.result);
        api("/api/import", { method: "POST", body: JSON.stringify(data) })
          .then(function (res) {
            state.profile = res.profile; saveLS(LS.profile, res.profile);
            return loadTutorials();
          })
          .then(function () { renderProfile(); alert("Datos importados. ¡Ya estamos en tu nuevo teléfono!"); showView("home"); })
          .catch(function (err) { alert("No se pudo importar: " + err.message); });
      } catch (e) { alert("Ese archivo no es un JSON válido de Hilo."); }
    };
    reader.readAsText(file);
  }
  ["drawer-export", "export-btn"].forEach(function (id) { var b = $(id); if (b) b.addEventListener("click", doExport); });
  ["drawer-import-btn", "import-btn2", "onb-import"].forEach(function (id) {
    var b = $(id); if (b) b.addEventListener("click", function () { $("import-file").click(); });
  });
  $("import-file").addEventListener("change", function (e) {
    if (e.target.files && e.target.files[0]) doImport(e.target.files[0]);
    e.target.value = "";
  });

  /* ---- Onboarding ---- */
  $("onb-yes").addEventListener("click", function () { $("onb-setup").style.display = "block"; });
  $("onb-no").addEventListener("click", function () {
    saveLS(LS.onboarded, true); $("onboarding").classList.remove("open");
  });
  $("onb-form").addEventListener("submit", function (e) {
    e.preventDefault();
    var data = {
      name: $("o-name").value.trim() || "Juan",
      trato: $("o-trato").value.trim() || $("o-name").value.trim() || "Juan",
      age: parseInt($("o-age").value, 10) || 68,
      city: $("o-city").value.trim() || "CDMX"
    };
    api("/api/profile", { method: "POST", body: JSON.stringify(data) })
      .then(function (p) {
        state.profile = p; saveLS(LS.profile, p); saveLS(LS.onboarded, true);
        renderProfile(); $("onboarding").classList.remove("open");
      });
  });

  /* ---- Inicio: cargar estado del backend y localStorage ---- */
  state.profile = loadLS(LS.profile, DEFAULT_PROFILE);
  state.chat = loadLS(LS.chat, []);
  state.tutorials = loadLS(LS.tutorials, []);
  renderProfile(); renderChat(); renderTutorials();

  api("/api/status").then(function (s) {
    state.status = s;
    var badge = $("status-badge");
    if (s.has_key) { badge.textContent = "● Online · Gemini activo"; badge.classList.add("online"); $("home-hint").textContent = "Estoy en línea: puedo verificar noticias y trámites nuevos."; }
    else { badge.textContent = "○ Offline · memoria local"; $("home-hint").textContent = "Sin key de Gemini: solo uso tus tutoriales guardados. Pon GEMINI_API_KEY y reinicia el servidor para el modo en línea."; }
  }).catch(function () {
    $("status-badge").textContent = "○ Sin servidor";
  });

  api("/api/profile").then(function (p) { state.profile = p; saveLS(LS.profile, p); renderProfile(); }).catch(function () {});
  api("/api/chat").then(function (rows) {
    if (rows && rows.length) {
      state.chat = rows.map(function (r) { return { role: r.role === "user" ? "user" : "assistant", text: r.text, steps: r.steps || [], numbered: !!r.numbered, closing: r.closing || "" }; });
      saveLS(LS.chat, state.chat); renderChat();
    }
  }).catch(function () {});
  loadTutorials().catch(function () {});

  if (!loadLS(LS.onboarded, false)) { $("onboarding").classList.add("open"); }
})();
