(() => {
  const data = window.BIBLIOTECA_DATA || {libros:[], propuestas:[], ejemplares:[]};
  const $ = id => document.getElementById(id);
  const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  
  const statusLabel = s => ({
    pendiente: "Pendiente",
    en_revision: "En revisión",
    aceptada: "Aceptada",
    aplazada: "Aplazada",
    rechazada: "Rechazada",
    adquirida: "Adquirida",
    completo: "Completo",
    pendiente_de_completar: "Por completar",
    disponible: "Disponible",
    prestado: "Prestado"
  }[s] || String(s || "Sin estado").replaceAll("_"," "));

  const statusClass = s => ({
    pendiente: "status-pendiente",
    en_revision: "status-revision",
    aceptada: "status-aceptada",
    aplazada: "status-aplazada",
    adquirida: "status-adquirida",
    rechazada: "status-rechazada",
    disponible: "status-disponible",
    prestado: "status-prestado"
  }[s] || "status-default");

  // Paleta de colores para placeholder de portada según categoría
  function getCoverGradient(category) {
    const map = {
      "Ciencia ficción": "linear-gradient(135deg, #1d3557, #457b9d)",
      "Fantasía": "linear-gradient(135deg, #4a154b, #6b2d5c)",
      "Terror": "linear-gradient(135deg, #2b0c0c, #5c1d1d)",
      "Cómic y novela gráfica": "linear-gradient(135deg, #b85b3f, #d97736)",
      "Juegos y rol": "linear-gradient(135deg, #1b4332, #2d6a4f)",
      "Historia y mitología": "linear-gradient(135deg, #5c4d3c, #8c7355)",
      "Divulgación y ensayo": "linear-gradient(135deg, #2c3e50, #34495e)"
    };
    return map[category] || "linear-gradient(135deg, #202a35, #3a4a5b)";
  }

  // Llenar categorías en catálogo y propuestas
  const catalogCategories = [...new Set(data.libros.map(x=>x.categoria).filter(Boolean))].sort();
  catalogCategories.forEach(cat => $("catalog-category").insertAdjacentHTML("beforeend", `<option value="${esc(cat)}">${esc(cat)}</option>`));

  const proposalCategories = [...new Set(data.propuestas.map(x=>x.categoria).filter(Boolean))].sort();
  const propSelect = $("proposal-category");
  if (propSelect) {
    proposalCategories.forEach(cat => propSelect.insertAdjacentHTML("beforeend", `<option value="${esc(cat)}">${esc(cat)}</option>`));
  }

  $("stat-books").textContent = data.libros.length;
  $("stat-copies").textContent = data.ejemplares.length;
  $("stat-proposals").textContent = data.propuestas.length;

  function getFilteredBooks(){
    const q = $("catalog-search").value.toLocaleLowerCase("es"), cat = $("catalog-category").value;
    return data.libros.filter(x => (!cat || x.categoria === cat) && [x.titulo, x.autor, x.categoria, x.isbn, x.saga].join(" ").toLocaleLowerCase("es").includes(q));
  }

  function getFilteredProposals(){
    const q = $("proposal-search").value.toLocaleLowerCase("es");
    const status = $("proposal-status").value;
    const cat = propSelect ? propSelect.value : "";
    return data.propuestas.filter(x => (!status || x.estado === status) && (!cat || x.categoria === cat) && [x.titulo, x.autor, x.categoria, x.saga, x.motivo].join(" ").toLocaleLowerCase("es").includes(q));
  }

  function renderBooks(){
    const rows = getFilteredBooks();
    $("catalog-count").textContent = `${rows.length} de ${data.libros.length}`;
    $("catalog-list").innerHTML = rows.map(x => {
      const coverBg = x.imagen ? `url('${x.imagen}')` : getCoverGradient(x.categoria);
      const hasImg = Boolean(x.imagen);
      const tags = [...(x.generos || []), ...(x.tematicas || [])].slice(0, 3);
      return `
        <article class="card-item" data-id="${esc(x.id)}" data-type="libro">
          <div class="card-cover ${hasImg ? 'has-image' : ''}" style="background:${coverBg}">
            <span class="cover-code">${esc(x.id)}</span>
            <div class="cover-icon">${hasImg ? '🖼️' : '📖'}</div>
          </div>
          <div class="card-body">
            <div class="card-top">
              <span class="tag-cat">${esc(x.categoria)}</span>
              <span class="badge ${statusClass(x.estado)}">${esc(statusLabel(x.estado))}</span>
            </div>
            <h3 class="card-title">${esc(x.titulo)}</h3>
            <p class="card-author">${esc(x.autor)}</p>
            ${x.saga ? `<p class="card-saga">📚 ${esc(x.saga)}${x.volumen ? ` · Vol. ${esc(x.volumen)}` : ''}</p>` : ''}
            ${tags.length ? `<div class="card-tags">${tags.map(t=>`<span class="pill">${esc(t)}</span>`).join("")}</div>` : ''}
          </div>
        </article>
      `;
    }).join("");
    $("catalog-empty").hidden = rows.length !== 0;
  }

  function renderProposals(){
    const rows = getFilteredProposals();
    $("proposal-count").textContent = `${rows.length} de ${data.propuestas.length}`;
    $("proposal-list").innerHTML = rows.map(x => {
      const coverBg = x.imagen ? `url('${x.imagen}')` : getCoverGradient(x.categoria);
      const hasImg = Boolean(x.imagen);
      const tags = [...(x.generos || []), ...(x.tematicas || [])].slice(0, 3);
      const hasPrio = x.prioridad && x.prioridad !== "sin_valorar";
      const prioLabel = x.prioridad === "alta" ? "🔥 Alta" : x.prioridad === "media" ? "⚡ Media" : "⏳ Baja";
      return `
        <article class="card-item" data-id="${esc(x.id)}" data-type="propuesta">
          <div class="card-cover ${hasImg ? 'has-image' : ''}" style="background:${coverBg}">
            <span class="cover-code">${esc(x.id)}</span>
            <div class="cover-icon">${hasImg ? '🖼️' : '💡'}</div>
          </div>
          <div class="card-body">
            <div class="card-top">
              <span class="tag-cat">${esc(x.categoria)}</span>
              <div style="display:flex; gap:4px; align-items:center;">
                ${hasPrio ? `<span class="badge-prio prio-${esc(x.prioridad)}">${esc(prioLabel)}</span>` : ''}
                <span class="badge ${statusClass(x.estado)}">${esc(statusLabel(x.estado))}</span>
              </div>
            </div>
            <h3 class="card-title">${esc(x.titulo)}</h3>
            <p class="card-author">${esc(x.autor)}</p>
            ${x.saga ? `<p class="card-saga">📚 ${esc(x.saga)}${x.volumen ? ` · Vol. ${esc(x.volumen)}` : ''}</p>` : ''}
            ${tags.length ? `<div class="card-tags">${tags.map(t=>`<span class="pill">${esc(t)}</span>`).join("")}</div>` : ''}
            ${x.motivo ? `<p class="card-snippet">${esc(x.motivo)}</p>` : ''}
          </div>
        </article>
      `;
    }).join("");
    $("proposal-empty").hidden = rows.length !== 0;
  }

  function renderLoans(){
    const rows = data.ejemplares;
    $("loan-count").textContent = `${rows.length} ejemplares`;
    $("loan-list").innerHTML = rows.length ? `
      <div class="loan-row head">
        <span>Obra</span>
        <span>Ejemplar</span>
        <span>Disponibilidad</span>
        <span>Socio</span>
      </div>` + rows.map(x => {
        const isAvail = x.estado.toLowerCase().includes("disponible");
        return `
          <div class="loan-row">
            <strong>${esc(x.titulo)}</strong>
            <span>${esc(x.id)}</span>
            <span class="badge ${isAvail ? 'status-disponible' : 'status-prestado'}">${esc(x.estado)}</span>
            <span>${esc(x.alias || "—")}</span>
          </div>
        `;
      }).join("") : "";
    $("loan-empty").hidden = rows.length !== 0;
  }

  // Modal de detalle y acciones
  function openDetailModal(id, type) {
    const item = (type === "libro" ? data.libros : data.propuestas).find(x => x.id === id);
    if (!item) return;

    window.location.hash = `${type}/${id}`;

    const coverBg = item.imagen ? `url('${item.imagen}')` : getCoverGradient(item.categoria);
    const hasImg = Boolean(item.imagen);
    const tags = [...(item.generos || []), ...(item.tematicas || [])];
    const isBook = type === "libro";
    const bookCopies = isBook ? (data.ejemplares || []).filter(c => c.bibliografico === item.id) : [];

    const content = `
      <div class="modal-header ${hasImg ? 'has-image' : ''}" style="background:${coverBg}">
        <div class="modal-hero-layout">
          ${hasImg ? `<img src="${esc(item.imagen)}" alt="Portada de ${esc(item.titulo)}" class="modal-cover-img">` : ''}
          <div>
            <span class="modal-id">${esc(item.id)}</span>
            <h2 id="modal-title">${esc(item.titulo)}</h2>
            <p class="modal-author">${esc(item.autor)}</p>
          </div>
        </div>
      </div>
      <div class="modal-body">
        <div class="modal-meta-grid">
          <div><strong>Categoría:</strong> ${esc(item.categoria)}</div>
          <div><strong>Estado:</strong> <span class="badge ${statusClass(item.estado)}">${esc(statusLabel(item.estado))}</span></div>
          ${item.saga ? `<div><strong>Saga:</strong> ${esc(item.saga)}${item.volumen ? ` (Vol. ${esc(item.volumen)})` : ''}</div>` : ''}
          ${item.editorial ? `<div><strong>Editorial:</strong> ${esc(item.editorial)}</div>` : ''}
          ${item.anio ? `<div><strong>Año:</strong> ${esc(item.anio)}</div>` : ''}
          ${item.isbn ? `<div><strong>ISBN:</strong> ${esc(item.isbn)}</div>` : ''}
          ${item.paginas ? `<div><strong>Páginas:</strong> ${esc(item.paginas)}</div>` : ''}
          ${isBook ? `<div><strong>Ejemplares físicos:</strong> ${bookCopies.length} (${bookCopies.filter(c => c.estado === 'Disponible').length} disponibles)</div>` : ''}
          ${!isBook && item.tipo ? `<div><strong>Tipo:</strong> ${esc(item.tipo)}</div>` : ''}
          ${!isBook && item.prioridad ? `<div><strong>Prioridad:</strong> <span class="badge-prio prio-${esc(item.prioridad)}">${esc(item.prioridad === 'alta' ? '🔥 Alta' : item.prioridad === 'media' ? '⚡ Media' : item.prioridad === 'baja' ? '⏳ Baja' : 'Sin valorar')}</span></div>` : ''}
        </div>

        ${isBook && bookCopies.length ? `
          <div style="margin-top:16px; padding:12px; background:#f8fafc; border-radius:8px; border:1px solid #e2e8f0;">
            <strong style="font-size:13px; color:#1e293b; display:block; margin-bottom:8px;">📦 Ejemplares de esta obra en biblioteca:</strong>
            <ul style="margin:0; padding-left:18px; font-size:13px; color:#334155; line-height:1.6;">
              ${bookCopies.map(c => `<li><strong>${esc(c.id)}</strong>: ${esc(c.ubicacion || 'General')} — <span class="badge ${statusClass(c.estado)}">${esc(c.estado)}</span>${c.alias ? ` <em>(prestado a ${esc(c.alias)})</em>` : ''}</li>`).join("")}
            </ul>
          </div>
        ` : ''}

        ${tags.length ? `
          <div class="modal-tags">
            <strong>Etiquetas:</strong>
            ${tags.map(t => `<span class="pill">${esc(t)}</span>`).join(" ")}
          </div>
        ` : ''}

        ${item.sinopsis ? `
          <div class="modal-notes">
            <h4>📖 Sinopsis oficial</h4>
            <p>${esc(item.sinopsis)}</p>
          </div>
        ` : ''}

        ${(!isBook && item.motivo && item.motivo !== item.sinopsis) ? `
          <div class="modal-notes" style="margin-top:12px; border-left:3px solid #6366f1; padding-left:12px; background:#f8fafc;">
            <h4 style="color:#4338ca; margin-bottom:4px;">💡 Motivo de la propuesta</h4>
            <p style="margin:0;">${esc(item.motivo)}</p>
          </div>
        ` : ''}

        <div class="modal-actions-box">
          <p class="modal-info-note">ℹ️ Para gestionar préstamos, bajas o devoluciones, utiliza los formularios integrados de WordPress.</p>
          <div class="modal-action-buttons">
            <button class="btn-action" data-modal-action="share" data-id="${esc(item.id)}">🔗 Compartir enlace de esta ficha</button>
          </div>
          <div id="modal-feedback" class="modal-feedback" hidden></div>
        </div>
      </div>
    `;

    $("modal-content").innerHTML = content;
    $("modal-backdrop").hidden = false;
    document.body.style.overflow = "hidden";
  }

  function closeModal() {
    $("modal-backdrop").hidden = true;
    document.body.style.overflow = "";
    if (window.location.hash.startsWith("#libro/") || window.location.hash.startsWith("#propuesta/")) {
      history.replaceState(null, null, " ");
    }
  }

  // Gestión de clics para abrir modales y botones
  document.addEventListener("click", e => {
    // Cerrar modal
    if (e.target.id === "modal-close" || e.target.id === "modal-backdrop") {
      closeModal();
      return;
    }

    // Botones dentro de tarjetas
    const btn = e.target.closest("button[data-action]");
    if (btn) {
      e.stopPropagation();
      const action = btn.dataset.action;
      const id = btn.dataset.id;
      const type = btn.dataset.type;

      if (action === "detail") {
        openDetailModal(id, type);
      } else if (action === "vote") {
        openDetailModal(id, "propuesta");
        triggerSimulatedAction("vote", id);
      } else if (action === "loan") {
        openDetailModal(id, "libro");
        triggerSimulatedAction("loan", id);
      } else if (action === "loan-copy") {
        alert(`Solicitud de préstamo enviada para el ejemplar ${id} (${btn.dataset.title}). En WordPress esto vinculará directamente tu alias de socio autenticado.`);
      } else if (action === "return-copy") {
        if (confirm(`¿Confirmas la devolución del ejemplar ${id} (${btn.dataset.title})?`)) {
          alert(`Devolución registrada para ${id}. Se actualizará en cuanto se apruebe el flujo.`);
        }
      }
      return;
    }

    // Botones dentro del modal
    const modalBtn = e.target.closest("button[data-modal-action]");
    if (modalBtn) {
      const action = modalBtn.dataset.modalAction;
      const id = modalBtn.dataset.id;
      triggerSimulatedAction(action, id);
      return;
    }

    // Clic en la tarjeta abre el detalle
    const card = e.target.closest(".card-item");
    if (card) {
      openDetailModal(card.dataset.id, card.dataset.type);
    }
  });

  // Escuchar tecla ESC para cerrar modal
  document.addEventListener("keydown", e => {
    if (e.key === "Escape" && !$("modal-backdrop").hidden) {
      closeModal();
    }
  });

  // Simulación de respuesta inmediata de acciones (preparado para conectar con endpoint WP / GitHub)
  function triggerSimulatedAction(action, id) {
    const box = $("modal-feedback");
    if (!box) return;
    box.hidden = false;

    if (action === "vote") {
      box.className = "modal-feedback success";
      box.innerHTML = `<strong>⭐ ¡Apoyo registrado!</strong> Has indicado que te interesa la obra <code>${esc(id)}</code>.`;
    } else if (action === "loan") {
      box.className = "modal-feedback info";
      box.innerHTML = `<strong>📖 Solicitud de préstamo en curso:</strong> Se ha iniciado la reserva de <code>${esc(id)}</code> para tu usuario.`;
    } else if (action === "edit") {
      box.className = "modal-feedback info";
      box.innerHTML = `<strong>✏️ Corrección de ficha:</strong> Puedes abrir un Issue en GitHub o en WordPress para proponer cambios sobre <code>${esc(id)}</code>.`;
    } else if (action === "delete") {
      box.className = "modal-feedback warning";
      box.innerHTML = `<strong>🗑 Solicitud de baja:</strong> Se registrará una solicitud de retirada motivada para <code>${esc(id)}</code> pendiente de moderación.`;
    } else if (action === "share") {
      const url = window.location.href;
      navigator.clipboard?.writeText(url);
      box.className = "modal-feedback success";
      box.innerHTML = `<strong>🔗 Enlace copiado al portapapeles:</strong> Puedes pegarlo en WhatsApp o redes.`;
    }
  }

  // Comprobar si hay Deep Linking en la URL al cargar (ej. #propuesta/PROP-0010)
  function checkUrlHash() {
    const hash = window.location.hash.slice(1);
    if (!hash) return;
    const [type, id] = hash.split("/");
    if ((type === "libro" || type === "propuesta") && id) {
      // Activar la pestaña adecuada
      const targetTab = type === "libro" ? "catalogo" : "propuestas";
      document.querySelectorAll(".tab").forEach(x => x.classList.toggle("active", x.dataset.tab === targetTab));
      ["catalogo","propuestas","prestamos","iniciativas"].forEach(t => {
        const p = $("panel-"+t);
        if (p) p.hidden = (t !== targetTab);
      });
      openDetailModal(id, type);
    }
  }

  // Excel maps
  function mapBooksForExcel(list){
    return list.map(b => ({
      "ID": b.id,
      "Título": b.titulo,
      "Autoría": b.autor,
      "Categoría": b.categoria,
      "Saga": b.saga || "—",
      "Volumen": b.volumen ?? "—",
      "Editorial": b.editorial || "—",
      "Año": b.anio || "—",
      "ISBN": b.isbn || "—",
      "Páginas": b.paginas || "—",
      "Estado Catálogo": statusLabel(b.estado),
      "Portada (URL)": b.imagen || "—",
      "Sinopsis": b.sinopsis || "—"
    }));
  }

  function mapProposalsForExcel(list){
    return list.map(p => ({
      "ID": p.id,
      "Título": p.titulo,
      "Autoría": p.autor,
      "Categoría": p.categoria,
      "Saga": p.saga || "—",
      "Volumen": p.volumen ?? "—",
      "ISBN Referencia": p.isbn || "—",
      "Editorial": p.editorial || "—",
      "Año": p.anio || "—",
      "Páginas": p.paginas || "—",
      "Estado": statusLabel(p.estado),
      "Prioridad": p.prioridad === "alta" ? "Alta" : p.prioridad === "media" ? "Media" : p.prioridad === "baja" ? "Baja" : "Sin valorar",
      "Tipo": p.tipo || "—",
      "Portada (URL)": p.imagen || "—",
      "Sinopsis Oficial": p.sinopsis || "—",
      "Motivo Propuesta": p.motivo || "—"
    }));
  }

  function mapLoansForExcel(list){
    return list.map(c => ({
      "ID Ejemplar": c.id,
      "Título Obra": c.titulo,
      "ID Bibliográfico": c.bibliografico || "—",
      "Ubicación": c.ubicacion || "—",
      "Disponibilidad": c.estado,
      "Alias Socio": c.alias || "—"
    }));
  }

  function downloadExcel(sheetsObj, filename){
    if (window.XLSX) {
      const wb = XLSX.utils.book_new();
      for (const [name, rows] of Object.entries(sheetsObj)) {
        const ws = XLSX.utils.json_to_sheet(rows.length ? rows : [{"Información": "No hay datos que coincidan con la búsqueda actual"}]);
        XLSX.utils.book_append_sheet(wb, ws, name.slice(0, 31));
      }
      XLSX.writeFile(wb, `${filename}.xlsx`);
      return;
    }
    const firstKey = Object.keys(sheetsObj)[0];
    const rows = sheetsObj[firstKey] || [];
    if (!rows.length) return alert("No hay datos visibles para descargar.");
    const headers = Object.keys(rows[0]);
    const lines = [headers.map(h => `"${String(h).replace(/"/g, '""')}"`).join(";")];
    for (const r of rows) {
      lines.push(headers.map(h => `"${String(r[h] ?? '').replace(/"/g, '""')}"`).join(";"));
    }
    const blob = new Blob(["\uFEFF" + lines.join("\r\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${filename}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  document.querySelectorAll(".tab").forEach(btn=>btn.addEventListener("click",()=>{
    document.querySelectorAll(".tab").forEach(x=>x.classList.toggle("active",x===btn));
    ["catalogo","propuestas","prestamos","iniciativas"].forEach(t=>{
      const p = $("panel-"+t);
      if (p) p.hidden = (t !== btn.dataset.tab);
    });
  }));

  ["catalog-search","catalog-category"].forEach(id=>$(id).addEventListener("input",renderBooks));
  ["proposal-search","proposal-status","proposal-category"].filter($).forEach(id=>$(id).addEventListener("input",renderProposals));

  const btnAll = $("btn-export-all");
  if(btnAll) btnAll.addEventListener("click", () => {
    downloadExcel({
      "Catálogo": mapBooksForExcel(getFilteredBooks()),
      "Propuestas": mapProposalsForExcel(getFilteredProposals()),
      "Préstamos": mapLoansForExcel(data.ejemplares)
    }, "biblioteca-vej-completa");
  });

  const btnCat = $("btn-export-catalog");
  if(btnCat) btnCat.addEventListener("click", () => {
    downloadExcel({ "Catálogo": mapBooksForExcel(getFilteredBooks()) }, "biblioteca-vej-catalogo");
  });

  const btnProp = $("btn-export-proposals");
  if(btnProp) btnProp.addEventListener("click", () => {
    downloadExcel({ "Propuestas": mapProposalsForExcel(getFilteredProposals()) }, "biblioteca-vej-propuestas");
  });

  const btnLoans = $("btn-export-loans");
  if(btnLoans) btnLoans.addEventListener("click", () => {
    downloadExcel({ "Préstamos": mapLoansForExcel(data.ejemplares) }, "biblioteca-vej-prestamos");
  });

  const metaRepo = (document.querySelector('meta[name="github-repository"]') || {}).content;
  const repo = (metaRepo && !metaRepo.includes("USUARIO")) ? metaRepo : "ferlix-dev/biblioteca-vej";
  if(repo){
    if($("github-link")) $("github-link").href=`https://github.com/${repo}`;
    if($("issue-link")) $("issue-link").href=`https://github.com/${repo}/issues/new?template=proponer-obra.yml`;
  }

  // Gestión de Modo Oscuro / Claro
  const themeToggle = $("btn-theme-toggle");
  const themeLabel = $("theme-label");

  function getPreferredTheme() {
    const saved = localStorage.getItem("vej_theme");
    if (saved === "dark" || saved === "light") return saved;
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }

  function applyTheme(theme) {
    if (theme === "dark") {
      document.documentElement.setAttribute("data-theme", "dark");
      if (themeToggle) {
        themeToggle.innerHTML = "☀️ <span id=\"theme-label\">Claro</span>";
        themeToggle.title = "Cambiar a modo claro";
      }
    } else {
      document.documentElement.setAttribute("data-theme", "light");
      if (themeToggle) {
        themeToggle.innerHTML = "🌙 <span id=\"theme-label\">Oscuro</span>";
        themeToggle.title = "Cambiar a modo oscuro";
      }
    }
  }

  // Inicializar tema según preferencia del navegador o guardada
  const initialTheme = getPreferredTheme();
  applyTheme(initialTheme);

  if (themeToggle) {
    themeToggle.addEventListener("click", () => {
      const current = document.documentElement.getAttribute("data-theme") || getPreferredTheme();
      const next = current === "dark" ? "light" : "dark";
      localStorage.setItem("vej_theme", next);
      applyTheme(next);
    });
  }

  // Escuchar cambios en la preferencia del sistema operativo si no se ha fijado manualmente
  if (window.matchMedia) {
    window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", e => {
      if (!localStorage.getItem("vej_theme")) {
        applyTheme(e.matches ? "dark" : "light");
      }
    });
  }

  renderBooks();
  renderProposals();
  renderLoans();
  checkUrlHash();
})();
