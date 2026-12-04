/* ==========================================================================
   SIMULACIÓN DE ENTORNO Y FORMULARIOS WORDPRESS (wp-simulation.js)
   Simula los formularios que se integrarán en WordPress:
   1. Proponer nueva obra (Alta)
   2. Solicitar baja o retirada de ejemplar / propuesta
   3. Solicitar préstamo con usuario de sesión
   4. Registrar devolución de ejemplar
   Y simula el conector PHP que enviaría la petición autenticada a la API de GitHub.
   ========================================================================== */

(() => {
  const getData = () => window.BIBLIOTECA_DATA || {libros:[], propuestas:[], ejemplares:[]};

  // Sesión y roles de simulación
  const ROLES = {
    "Socio 07": { label: "Socio 07 (Lector / Usuario)", rol: "socio" },
    "Socio 12": { label: "Socio 12 (Moderador / Junta)", rol: "moderador" },
    "Bibliotecario VeJ": { label: "Bibliotecario VeJ (Administrador)", rol: "admin" }
  };

  let activeUserId = "Socio 07";
  let activeUser = "Socio 07";
  let activeRole = "socio"; // "socio" | "moderador" | "admin"

  const categoriasOficiales = [
    "Ciencia ficción",
    "Fantasía",
    "Cómic y novela gráfica",
    "Terror",
    "Juegos y rol",
    "Historia y mitología",
    "Divulgación y ensayo",
    "Otros"
  ];

  // Inyectar la barra de administración simulada de WordPress arriba del todo
  function injectWpAdminBar() {
    const adminBar = document.createElement("div");
    adminBar.className = "wp-admin-bar";
    adminBar.id = "wp-simulation-bar";
    adminBar.innerHTML = `
      <div class="wp-admin-bar-left">
        <a href="#" class="wp-site-name">⚙️ WordPress · Valores en Juego</a>
        <span>Página: <code>/biblioteca/</code></span>
      </div>
      <div class="wp-admin-bar-right">
        <div class="wp-session-badge">
          <span>👤 Sesión activa:</span>
          <select id="wp-user-selector" class="wp-session-select">
            <option value="Socio 07">Socio 07 (Usuario normal)</option>
            <option value="Socio 12">Socio 12 (Moderador)</option>
            <option value="Bibliotecario VeJ">Bibliotecario VeJ (Admin)</option>
          </select>
        </div>
      </div>
    `;

    const notice = document.createElement("div");
    notice.className = "wp-simulation-notice";
    notice.id = "wp-simulation-notice";
    notice.innerHTML = `
      <span>🧪 <strong>Simulación de WordPress activa:</strong> Los formularios de alta, baja y préstamos recogen tu sesión automáticamente y generan el Issue para GitHub sin credenciales públicas.</span>
      <span style="font-size:11px; color:#64748b;">(Separable en <code>wp-simulation.js</code>)</span>
    `;

    document.body.prepend(notice);
    document.body.prepend(adminBar);

    document.getElementById("wp-user-selector")?.addEventListener("change", e => {
      activeUserId = e.target.value;
      const info = ROLES[activeUserId] || { label: activeUserId, rol: "socio" };
      activeUser = activeUserId;
      activeRole = info.rol;
      applyPermissionsToToolbar();
      updateActiveUserDisplay();
    });
  }

  // Inyectar la barra de herramientas de acciones de WordPress justo antes de las pestañas
  function injectWpActionsToolbar() {
    const main = document.querySelector("main.main");
    if (!main) return;

    const toolbar = document.createElement("div");
    toolbar.className = "wp-actions-toolbar";
    toolbar.id = "wp-actions-toolbar";
    toolbar.innerHTML = `
      <div class="wp-toolbar-head">
        <div class="wp-actions-title">
          <span>📝 Flujos de gestión de la asociación (WordPress)</span>
        </div>
        <div class="wp-tobe-badge" title="En WordPress los botones se mostrarán según el rol del usuario conectado">
          🎯 TO BE: Permisos según rol de sesión en WordPress
        </div>
      </div>
      <div class="wp-groups-container">
        <!-- GRUPO PÚBLICO / SOCIOS (Izquierda) -->
        <div class="wp-group public-group">
          <span class="wp-group-label">👥 Socios (Acciones de lector):</span>
          <div class="wp-group-buttons">
            <button class="btn-wp-form" id="btn-open-form-propuesta">✨ Proponer obra</button>
            <button class="btn-wp-form" id="btn-open-form-prestamo">📖 Solicitar préstamo</button>
          </div>
        </div>

        <!-- GRUPO ADMINISTRACIÓN / MODERACIÓN (Derecha) -->
        <div class="wp-group admin-group">
          <span class="wp-group-label">🛡️ Moderadores y Gestores:</span>
          <div class="wp-group-buttons">
            <button class="btn-wp-form" id="btn-open-form-devolucion" style="background:#0891b2;">🔄 Registrar devolución</button>
            <button class="btn-wp-form" id="btn-open-form-estado" style="background:#0284c7;">🔄 Cambiar estado</button>
            <button class="btn-wp-form" id="btn-open-form-adquirir" style="background:#15803d;">🛒 Adquirir a Catálogo</button>
            <button class="btn-wp-form btn-wp-baja" id="btn-open-form-baja">🗑 Solicitar baja</button>
          </div>
        </div>
      </div>
    `;

    const tabs = document.querySelector(".tabs");
    if (tabs) {
      main.insertBefore(toolbar, tabs);
    } else {
      main.prepend(toolbar);
    }

    applyPermissionsToToolbar();
  }

  // Aplicar control de visibilidad según el rol activo
  function applyPermissionsToToolbar() {
    const adminGroup = document.querySelector(".wp-group.admin-group");
    const btnDevolucion = document.getElementById("btn-open-form-devolucion");
    const btnEstado = document.getElementById("btn-open-form-estado");
    const btnAdquirir = document.getElementById("btn-open-form-adquirir");
    const btnBaja = document.getElementById("btn-open-form-baja");
    const tobeBadge = document.querySelector(".wp-tobe-badge");

    if (tobeBadge) {
      const rolText = activeRole === "admin" ? "🛡️ Rol activo: Administrador (Acceso total)" :
                      activeRole === "moderador" ? "⚖️ Rol activo: Moderador (Gestión de catálogo, devoluciones y estados)" :
                      "👤 Rol activo: Socio (Acceso lector a préstamos y propuestas)";
      tobeBadge.innerHTML = `🎯 Simulación WP: <strong>${rolText}</strong>`;
    }

    if (activeRole === "socio") {
      // Socio normal: solo ve los 2 botones públicos de la izquierda (Proponer y Pedir Préstamo)
      if (adminGroup) adminGroup.style.display = "none";
    } else if (activeRole === "moderador") {
      // Moderador: ve botones de socio + Devolución + Cambiar Estado + Adquirir (Baja reservada a admin)
      if (adminGroup) adminGroup.style.display = "flex";
      if (btnDevolucion) btnDevolucion.style.display = "inline-flex";
      if (btnEstado) btnEstado.style.display = "inline-flex";
      if (btnAdquirir) btnAdquirir.style.display = "inline-flex";
      if (btnBaja) btnBaja.style.display = "none";
    } else if (activeRole === "admin") {
      // Admin: ve absolutamente todo
      if (adminGroup) adminGroup.style.display = "flex";
      if (btnDevolucion) btnDevolucion.style.display = "inline-flex";
      if (btnEstado) btnEstado.style.display = "inline-flex";
      if (btnAdquirir) btnAdquirir.style.display = "inline-flex";
      if (btnBaja) btnBaja.style.display = "inline-flex";
    }
  }

  // Inyectar estructura del modal para formularios WP
  function injectWpModal() {
    const modal = document.createElement("div");
    modal.className = "wp-modal-backdrop";
    modal.id = "wp-modal-backdrop";
    modal.hidden = true;
    modal.innerHTML = `
      <div class="wp-modal-card" role="dialog" aria-modal="true">
        <div class="wp-modal-header">
          <h3 id="wp-modal-title">Formulario</h3>
          <button class="wp-modal-close" id="wp-modal-close">&times;</button>
        </div>
        <div class="wp-modal-body" id="wp-modal-body"></div>
      </div>
    `;
    document.body.appendChild(modal);

    modal.addEventListener("click", e => {
      if (e.target.id === "wp-modal-backdrop" || e.target.id === "wp-modal-close") {
        closeWpModal();
      }
    });

    document.addEventListener("keydown", e => {
      if (e.key === "Escape" && !modal.hidden) {
        closeWpModal();
      }
    });
  }

  function closeWpModal() {
    const m = document.getElementById("wp-modal-backdrop");
    if (m) m.hidden = true;
    document.body.style.overflow = "";
  }

  function openWpModal(title, contentHtml) {
    const m = document.getElementById("wp-modal-backdrop");
    const t = document.getElementById("wp-modal-title");
    const b = document.getElementById("wp-modal-body");
    if (!m || !t || !b) return;

    t.innerHTML = title;
    b.innerHTML = contentHtml;
    m.hidden = false;
    document.body.style.overflow = "hidden";
    updateActiveUserDisplay();
  }

  function updateActiveUserDisplay() {
    document.querySelectorAll(".wp-current-user-display").forEach(el => {
      el.textContent = activeUser;
    });
  }

  // =========================================================================
  // 1. Formulario de Proponer Obra (Alta)
  // =========================================================================
  function renderFormPropuesta() {
    const catOptions = categoriasOficiales.map(c => `<option value="${c}">${c}</option>`).join("");
    const html = `
      <form id="wp-form-propuesta">
        <div class="wp-form-group">
          <label>Socio que propone (Recogido de WordPress)</label>
          <div class="wp-user-chip">👤 <strong class="wp-current-user-display">${activeUser}</strong> <span style="margin-left:auto; font-size:11px; color:#10b981;">✓ Autenticado</span></div>
        </div>

        <div class="wp-form-row">
          <div class="wp-form-group">
            <label for="wp-p-titulo">Título de la obra <span class="required">*</span></label>
            <input type="text" id="wp-p-titulo" placeholder="Ej. Elantris" required>
          </div>
          <div class="wp-form-group">
            <label for="wp-p-autor">Autoría <span class="required">*</span></label>
            <input type="text" id="wp-p-autor" placeholder="Ej. Brandon Sanderson" required>
          </div>
        </div>

        <div class="wp-form-row">
          <div class="wp-form-group">
            <label for="wp-p-categoria">Categoría oficial <span class="required">*</span></label>
            <select id="wp-p-categoria" required>
              <option value="">Selecciona categoría...</option>
              ${catOptions}
            </select>
          </div>
          <div class="wp-form-group">
            <label for="wp-p-saga">Saga o colección (opcional)</label>
            <input type="text" id="wp-p-saga" placeholder="Ej. Cosmere">
          </div>
        </div>

        <div class="wp-form-group">
          <label for="wp-p-motivo">Motivo o justificación de la propuesta</label>
          <textarea id="wp-p-motivo" rows="3" placeholder="¿Por qué recomiendas esta lectura para el fondo de la asociación?"></textarea>
          <span class="wp-form-help">La propuesta se validará contra duplicados y se asignará el siguiente ID correlativo en GitHub.</span>
        </div>

        <div class="wp-modal-footer">
          <button type="button" class="btn-wp-cancel" onclick="document.getElementById('wp-modal-close').click()">Cancelar</button>
          <button type="submit" class="btn-wp-submit">🚀 Enviar propuesta a GitHub</button>
        </div>
      </form>
    `;

    openWpModal("✨ Proponer nueva obra para la biblioteca", html);

    document.getElementById("wp-form-propuesta")?.addEventListener("submit", e => {
      e.preventDefault();
      const titulo = document.getElementById("wp-p-titulo").value.trim();
      const autor = document.getElementById("wp-p-autor").value.trim();
      const categoria = document.getElementById("wp-p-categoria").value;
      const saga = document.getElementById("wp-p-saga").value.trim();
      const motivo = document.getElementById("wp-p-motivo").value.trim();

      simulateGitHubIssueCreation({
        tipo: "PROPUESTA",
        titulo: `[PROPUESTA] ${titulo} - ${autor}`,
        datos: { titulo, autor, categoria, saga, motivo, socio: activeUser },
        label: "propuesta"
      });
    });
  }

  // =========================================================================
  // 1B. Formulario de Adquisición / Paso de Propuesta a Catálogo (con ISBN)
  // =========================================================================
  function renderFormAdquirir() {
    const data = getData();
    const propAceptadas = (data.propuestas || []).filter(p => p.estado === "aceptada");
    const opciones = propAceptadas.length 
      ? propAceptadas.map(p => `<option value="${p.id}">[${p.id}] ${p.titulo} - ${p.autor} (${p.categoria} · estado: aceptada)</option>`).join("")
      : '<option value="" disabled selected>No hay propuestas en estado "Aceptada" pendientes de compra</option>';

    const html = `
      <form id="wp-form-adquirir">
        <div class="wp-form-group">
          <label>Responsable de Adquisición (Rol de Gestión / Moderador)</label>
          <div class="wp-user-chip">👤 <strong class="wp-current-user-display">${activeUser}</strong> <span style="margin-left:auto; font-size:11px; color:#15803d;">Permiso concedido</span></div>
        </div>

        <div class="wp-form-group">
          <label for="wp-adq-propuesta">Propuesta que se adquiere o incorpora <span class="required">*</span></label>
          <select id="wp-adq-propuesta" required>
            <option value="">Selecciona la propuesta...</option>
            ${opciones}
          </select>
        </div>

        <div class="wp-form-row">
          <div class="wp-form-group">
            <label for="wp-adq-isbn">ISBN de la edición adquirida (opcional pero recomendado)</label>
            <input type="text" id="wp-adq-isbn" placeholder="Ej. 9788466353779">
            <span class="wp-form-help">🔍 Si indicas el ISBN, el sistema consultará Open Library / Google Books para autocompletar editorial, año, páginas y portada oficial.</span>
          </div>
          <div class="wp-form-group">
            <label for="wp-adq-ubicacion">Ubicación del ejemplar físico</label>
            <input type="text" id="wp-adq-ubicacion" value="Estantería General" placeholder="Ej. Estantería Fantasía A-2">
          </div>
        </div>

        <div class="wp-modal-footer">
          <button type="button" class="btn-wp-cancel" onclick="document.getElementById('wp-modal-close').click()">Cancelar</button>
          <button type="submit" class="btn-wp-submit" style="background:#15803d;">🛒 Aprobar compra e incorporar a Catálogo</button>
        </div>
      </form>
    `;

    openWpModal("🛒 Paso de Propuesta a Catálogo y Ejemplar Físico", html);

    document.getElementById("wp-form-adquirir")?.addEventListener("submit", e => {
      e.preventDefault();
      const propuesta = document.getElementById("wp-adq-propuesta").value;
      const isbn = document.getElementById("wp-adq-isbn").value.trim();
      const ubicacion = document.getElementById("wp-adq-ubicacion").value.trim();

      simulateGitHubIssueCreation({
        tipo: "ADQUISICION",
        titulo: `[ADQUISICION] Incorporar ${propuesta} a catálogo`,
        datos: { propuesta, isbn, ubicacion, aprobador: activeUser },
        label: "adquirida"
      });
    });
  }

  // =========================================================================
  // 1C. Formulario de Cambio de Estado de Propuesta (Moderadores / Junta)
  // =========================================================================
  function renderFormEstado() {
    const data = getData();
    const propuestas = data.propuestas || [];
    const opcionesProp = propuestas.map(p => 
      `<option value="${p.id}" data-estado="${p.estado}">[${p.id}] ${p.titulo} - ${p.autor} (Actualmente: ${p.estado})</option>`
    ).join("");

    const html = `
      <form id="wp-form-estado">
        <div class="wp-form-group">
          <label>Moderador / Gestor (Rol: Moderador de Biblioteca)</label>
          <div class="wp-user-chip">👤 <strong class="wp-current-user-display">${activeUser}</strong> <span style="margin-left:auto; font-size:11px; color:#0284c7;">Rol Moderación</span></div>
          <span class="wp-form-help">🔒 En producción, este formulario solo será visible para usuarios con rol 'Editor' o 'Administrador' en WordPress.</span>
        </div>

        <div class="wp-form-group">
          <label for="wp-st-propuesta">Propuesta a modificar <span class="required">*</span></label>
          <select id="wp-st-propuesta" required>
            <option value="">Selecciona la propuesta...</option>
            ${opcionesProp}
          </select>
        </div>

        <div class="wp-form-group">
          <label for="wp-st-nuevo">Nuevo estado <span class="required">*</span></label>
          <select id="wp-st-nuevo" required>
            <option value="pendiente">Pendiente (A la espera de valoración)</option>
            <option value="en_revision">En revisión (En estudio por la junta/comisión)</option>
            <option value="aceptada">Aceptada (Aprobada para compra)</option>
            <option value="aplazada">Aplazada (Interesante pero pospuesta temporalmente)</option>
            <option value="rechazada">Rechazada (No encaja en la colección o inviable)</option>
          </select>
        </div>

        <div class="wp-form-group" id="wp-st-prioridad-box" style="display:none; background:#f0fdf4; border:1px solid #bbf7d0; border-radius:6px; padding:10px;">
          <label for="wp-st-prioridad" style="color:#15803d; font-weight:600;">Prioridad de adquisición <span class="required">*</span></label>
          <select id="wp-st-prioridad">
            <option value="alta">🔥 Alta (Comprar con máxima preferencia / primera tanda)</option>
            <option value="media" selected>⚡ Media (Comprar en ritmo habitual de presupuesto)</option>
            <option value="baja">⏳ Baja (Adquirir según remanente o promociones)</option>
          </select>
          <span class="wp-form-help" style="color:#166534;">Establece la urgencia de compra decidida en la valoración.</span>
        </div>

        <div class="wp-form-group">
          <label for="wp-st-motivo">Motivo o comentario del cambio de estado</label>
          <textarea id="wp-st-motivo" rows="2" placeholder="Ej. Aprobada por unanimidad en la reunión mensual para la próxima tanda de compras..."></textarea>
        </div>

        <div class="wp-modal-footer">
          <button type="button" class="btn-wp-cancel" onclick="document.getElementById('wp-modal-close').click()">Cancelar</button>
          <button type="submit" class="btn-wp-submit" style="background:#0284c7;">🔄 Guardar nuevo estado</button>
        </div>
      </form>
    `;

    openWpModal("🔄 Modificar estado de propuesta", html);

    const selectEstado = document.getElementById("wp-st-nuevo");
    const prioridadBox = document.getElementById("wp-st-prioridad-box");
    selectEstado?.addEventListener("change", () => {
      if (selectEstado.value === "aceptada") {
        prioridadBox.style.display = "block";
      } else {
        prioridadBox.style.display = "none";
      }
    });

    document.getElementById("wp-form-estado")?.addEventListener("submit", e => {
      e.preventDefault();
      const propuesta = document.getElementById("wp-st-propuesta").value;
      const nuevoEstado = document.getElementById("wp-st-nuevo").value;
      const prioridad = nuevoEstado === "aceptada" ? document.getElementById("wp-st-prioridad").value : "sin_valorar";
      const motivo = document.getElementById("wp-st-motivo").value.trim();

      simulateGitHubIssueCreation({
        tipo: "CAMBIO_ESTADO",
        titulo: `[ESTADO] ${propuesta} -> ${nuevoEstado}`,
        datos: { propuesta, nuevoEstado, prioridad, motivo, moderador: activeUser },
        label: `estado:${nuevoEstado}`
      });
    });
  }

  // =========================================================================
  // 2. Formulario de Solicitar Baja o Retirada
  // =========================================================================
  function renderFormBaja() {
    const data = getData();
    // Listar obras existentes para elegir en el selector
    const obrasOptions = [
      ...data.libros.map(b => `<option value="${b.id}">[Ficha ${b.id}] ${b.titulo} - ${b.autor}</option>`),
      ...data.propuestas.map(p => `<option value="${p.id}">[Propuesta ${p.id}] ${p.titulo} - ${p.autor}</option>`)
    ].join("");

    const html = `
      <form id="wp-form-baja">
        <div class="wp-form-group">
          <label>Solicitante (Sesión de WordPress)</label>
          <div class="wp-user-chip">👤 <strong class="wp-current-user-display">${activeUser}</strong></div>
        </div>

        <div class="wp-form-group">
          <label for="wp-b-obra">Obra o propuesta a dar de baja <span class="required">*</span></label>
          <select id="wp-b-obra" required>
            <option value="">Selecciona la obra del catálogo...</option>
            ${obrasOptions || '<option value="PROP-0001">PROP-0001 - Carl el mazmorrero</option>'}
          </select>
        </div>

        <div class="wp-form-group">
          <label for="wp-b-tipo">Tipo de baja <span class="required">*</span></label>
          <select id="wp-b-tipo" required>
            <option value="descarte_propuesta">Descarte de propuesta (inválida / fuera de temática / no disponible)</option>
            <option value="deterioro">Baja de ejemplar físico por deterioro o desgaste</option>
            <option value="perdida">Ejemplar extraviado</option>
            <option value="descatalogado">Obra descatalogada o retirada de circulación</option>
          </select>
        </div>

        <div class="wp-form-group">
          <label for="wp-b-motivo">Motivo justificado de la retirada <span class="required">*</span></label>
          <textarea id="wp-b-motivo" rows="3" placeholder="Explica detalladamente la causa de la baja para que quede en el historial de moderación..." required></textarea>
        </div>

        <div class="wp-modal-footer">
          <button type="button" class="btn-wp-cancel" onclick="document.getElementById('wp-modal-close').click()">Cancelar</button>
          <button type="submit" class="btn-wp-submit" style="background:#ef4444;">🗑 Enviar solicitud de baja</button>
        </div>
      </form>
    `;

    openWpModal("🗑 Solicitar baja o retirada de una obra", html);

    document.getElementById("wp-form-baja")?.addEventListener("submit", e => {
      e.preventDefault();
      const obra = document.getElementById("wp-b-obra").value;
      const tipo = document.getElementById("wp-b-tipo").value;
      const motivo = document.getElementById("wp-b-motivo").value.trim();

      simulateGitHubIssueCreation({
        tipo: "BAJA",
        titulo: `[BAJA] Solicitud para ${obra}`,
        datos: { obra, tipo, motivo, solicitante: activeUser },
        label: "baja-pendiente"
      });
    });
  }

  // =========================================================================
  // 3. Formulario de Solicitar Préstamo
  // =========================================================================
  function renderFormPrestamo() {
    const ejemplaresDisponibles = (window.BIBLIOTECA_DATA?.ejemplares || []).filter(c => 
      c.estado && c.estado.toLowerCase().includes("disponible")
    );

    const ejemplaresOptions = ejemplaresDisponibles.length 
      ? ejemplaresDisponibles.map(c => `<option value="${c.id}">[${c.id}] ${c.titulo} (Disponible)</option>`).join("")
      : '<option value="" disabled selected>No hay ejemplares disponibles para préstamo en este momento</option>';

    const html = `
      <form id="wp-form-prestamo">
        <div class="wp-form-group">
          <label>Prestatario (Asignación automática por sesión)</label>
          <div class="wp-user-chip">👤 <strong class="wp-current-user-display">${activeUser}</strong> <span style="margin-left:auto; font-size:11px; color:#3b82f6;">Alias anónimo garantizado</span></div>
        </div>

        <div class="wp-form-group">
          <label for="wp-pr-ejemplar">Ejemplar a solicitar <span class="required">*</span></label>
          <select id="wp-pr-ejemplar" required ${ejemplaresDisponibles.length === 0 ? 'disabled' : ''}>
            ${ejemplaresOptions}
          </select>
        </div>

        <div class="wp-form-row">
          <div class="wp-form-group">
            <label for="wp-pr-fecha">Fecha estimada de recogida</label>
            <input type="date" id="wp-pr-fecha" value="${new Date().toISOString().split('T')[0]}">
          </div>
          <div class="wp-form-group">
            <label for="wp-pr-duracion">Plazo habitual</label>
            <select id="wp-pr-duracion">
              <option value="30">30 días</option>
              <option value="15">15 días</option>
              <option value="60">60 días (Sagas largas)</option>
            </select>
          </div>
        </div>

        <div class="wp-modal-footer">
          <button type="button" class="btn-wp-cancel" onclick="document.getElementById('wp-modal-close').click()">Cancelar</button>
          <button type="submit" class="btn-wp-submit">📖 Confirmar solicitud de préstamo</button>
        </div>
      </form>
    `;

    openWpModal("📖 Solicitar préstamo de ejemplar", html);

    document.getElementById("wp-form-prestamo")?.addEventListener("submit", e => {
      e.preventDefault();
      const ejemplar = document.getElementById("wp-pr-ejemplar").value;
      const fecha = document.getElementById("wp-pr-fecha").value;
      const duracion = document.getElementById("wp-pr-duracion").value;

      simulateGitHubIssueCreation({
        tipo: "PRESTAMO",
        titulo: `[PRESTAMO] Ejemplar ${ejemplar}`,
        datos: { ejemplar, prestatario: activeUser, fecha, duracion },
        label: "prestamo"
      });
    });
  }

  // =========================================================================
  // 4. Formulario de Registrar Devolución
  // =========================================================================
  function renderFormDevolucion() {
    const data = getData();
    const ejemplaresPrestados = (data.ejemplares || []).filter(c => 
      c.estado && c.estado.toLowerCase().includes("prestado")
    );

    const opcionesDev = ejemplaresPrestados.length
      ? ejemplaresPrestados.map(c => `<option value="${c.id}">[${c.id}] ${c.titulo} (Prestado a ${c.alias || 'socio'})</option>`).join("")
      : '<option value="" disabled selected>No hay ejemplares actualmente registrados como prestados</option>';

    const html = `
      <form id="wp-form-devolucion">
        <div class="wp-form-group">
          <label>Responsable de la recepción</label>
          <div class="wp-user-chip">👤 <strong class="wp-current-user-display">${activeUser}</strong></div>
        </div>

        <div class="wp-form-group">
          <label for="wp-dev-ejemplar">Ejemplar devuelto <span class="required">*</span></label>
          <select id="wp-dev-ejemplar" required ${ejemplaresPrestados.length === 0 ? 'disabled' : ''}>
            ${opcionesDev}
          </select>
        </div>

        <div class="wp-form-group">
          <label for="wp-dev-estado">Estado físico al recibir</label>
          <select id="wp-dev-estado">
            <option value="bueno">En buen estado</option>
            <option value="desgaste_normal">Leve desgaste habitual de lectura</option>
            <option value="danado">Con desperfectos (requiere revisión)</option>
          </select>
        </div>

        <div class="wp-modal-footer">
          <button type="button" class="btn-wp-cancel" onclick="document.getElementById('wp-modal-close').click()">Cancelar</button>
          <button type="submit" class="btn-wp-submit">🔄 Registrar devolución</button>
        </div>
      </form>
    `;

    openWpModal("🔄 Registrar devolución de libro físico", html);

    document.getElementById("wp-form-devolucion")?.addEventListener("submit", e => {
      e.preventDefault();
      const ejemplar = document.getElementById("wp-dev-ejemplar").value.trim().toUpperCase();
      const estado = document.getElementById("wp-dev-estado").value;

      simulateGitHubIssueCreation({
        tipo: "DEVOLUCION",
        titulo: `[DEVOLUCION] ${ejemplar}`,
        datos: { ejemplar, estado_fisico: estado, receptor: activeUser },
        label: "devolucion"
      });
    });
  }

  // =========================================================================
  // Simulador del conector PHP WordPress ↔ GitHub API REST
  // [MODO TRANSICIÓN / PRE-INTEGRACIÓN WP]:
  // Al pulsar enviar, el popup guía al usuario exactamente con qué hacer y
  // le ofrece un botón directo para abrir GitHub con los campos ya pre-rellenados.
  // [TODO ELIMINAR ESTE BLOQUE AL INTEGRAR EN WORDPRESS NATIVO]:
  // En WordPress real, este bloque se sustituye por la llamada wp_remote_post()
  // =========================================================================
  function simulateGitHubIssueCreation(payload) {
    const modalBody = document.getElementById("wp-modal-body");
    if (!modalBody) return;

    modalBody.innerHTML = `
      <div style="text-align:center; padding: 20px 0;">
        <div style="font-size:2rem; margin-bottom:10px;">⏳</div>
        <p><strong>Generando solicitud y preparando enlace a GitHub...</strong></p>
      </div>
    `;

    // Construcción del enlace prellenado a GitHub Issues según el tipo de flujo
    const repo = "ferlix-dev/biblioteca-vej";
    let issueTitle = payload.titulo || `[${payload.tipo}] Solicitud`;
    let issueBody = "";
    let issueLabels = payload.label || "";

    if (payload.tipo === "PROPUESTA") {
      const d = payload.datos;
      issueTitle = `[PROPUESTA] ${d.titulo} - ${d.autor}`;
      issueBody = `### Obras propuestas\n\n${d.titulo} | ${d.autor} | ${d.categoria}${d.saga ? ` | ${d.saga}` : ''}\n\n### Observaciones\nPropuesto por socio: ${d.socio}\nMotivo: ${d.motivo || 'Sin observaciones'}`;
    } else if (payload.tipo === "ADQUISICION") {
      const d = payload.datos;
      issueTitle = `[ADQUISICION] ${d.propuesta}`;
      issueBody = `### Propuesta adquirida\n\nID: ${d.propuesta}\nISBN: ${d.isbn || 'No especificado'}\nUbicación: ${d.ubicacion}\nAprobado por: ${d.aprobador}\n\n*Nota: El moderador ejecutará el script de adquisición para generar BIB y EJ.*`;
    } else if (payload.tipo === "BAJA") {
      const d = payload.datos;
      issueTitle = `[BAJA] Solicitud para ${d.obra}`;
      issueBody = `### Solicitud de baja / retirada\n\nObra/Propuesta: ${d.obra}\nTipo de baja: ${d.tipo}\nMotivo detallado: ${d.motivo}\nSolicitado por: ${d.solicitante}`;
    } else if (payload.tipo === "PRESTAMO") {
      const d = payload.datos;
      issueTitle = `[PRESTAMO] Solicitud para ${d.ejemplar}`;
      issueBody = `### Solicitud de préstamo\n\nEjemplar: ${d.ejemplar}\nPrestatario: ${d.prestatario}\nFecha prevista: ${d.fecha}\nDuración: ${d.duracion} días`;
    } else if (payload.tipo === "DEVOLUCION") {
      const d = payload.datos;
      issueTitle = `[DEVOLUCION] Registro de ${d.ejemplar}`;
      issueBody = `### Devolución de ejemplar físico\n\nEjemplar: ${d.ejemplar}\nEstado físico: ${d.estado_fisico}\nRegistrado por: ${d.receptor}`;
    } else if (payload.tipo === "CAMBIO_ESTADO") {
      const d = payload.datos;
      issueTitle = `[ESTADO] ${d.propuesta} -> ${d.nuevoEstado}`;
      issueBody = `### Cambio de estado de propuesta\n\nPropuesta: ${d.propuesta}\nNuevo estado: ${d.nuevoEstado}${d.prioridad ? `\nPrioridad: ${d.prioridad}` : ''}\nMotivo: ${d.motivo || 'Sin observaciones'}\nModerador: ${d.moderador}`;
    }

    const ghUrl = `https://github.com/${repo}/issues/new?title=${encodeURIComponent(issueTitle)}&body=${encodeURIComponent(issueBody)}&labels=${encodeURIComponent(issueLabels)}`;

    setTimeout(() => {
      modalBody.innerHTML = `
        <div class="wp-success-box">
          <h4>📋 Solicitud preparada con éxito</h4>
          <p>Has completado el formulario de <strong>${payload.tipo}</strong> con tu sesión activa (<code>${activeUser}</code>).</p>
          
          <div style="background:#ffffff; border:1px solid #bbf7d0; border-radius:6px; padding:12px; margin:12px 0; font-size:13px; color:#1f2937;">
            <strong>¿Qué debes hacer ahora?</strong>
            <ol style="margin:8px 0 0; padding-left:20px; line-height:1.6;">
              <li>Haz clic en el botón verde inferior <strong>"Abrir y registrar en GitHub ↗"</strong>.</li>
              <li>Se abrirá GitHub con el título, datos y etiqueta ya completamente redactados.</li>
              <li>Pulsa simplemente <strong>"Submit new issue"</strong> en GitHub para que el bot lo procese.</li>
            </ol>
          </div>

          <p style="font-size:11px; color:#065f46; margin:0;">
            ℹ️ <em>Nota de desarrollo:</em> Cuando este formulario viva dentro del WordPress real con token privado, este paso intermedio desaparecerá y se enviará 100% en segundo plano.
          </p>
        </div>

        <div class="wp-modal-footer" style="padding:16px 0 0; background:none; border:none; display:flex; justify-content:space-between; align-items:center;">
          <button type="button" class="btn-wp-cancel" onclick="document.getElementById('wp-modal-close').click()">Cerrar</button>
          <a href="${ghUrl}" target="_blank" rel="noopener" class="btn-wp-submit" style="text-decoration:none; display:inline-flex; align-items:center; gap:6px;">
            🚀 Abrir y registrar en GitHub ↗
          </a>
        </div>
      `;
    }, 400);
  }

  // Asignar eventos de apertura a los botones de la barra de herramientas y pie de página
  function bindToolbarEvents() {
    document.getElementById("btn-open-form-propuesta")?.addEventListener("click", renderFormPropuesta);
    document.getElementById("btn-proponer-bottom")?.addEventListener("click", renderFormPropuesta);
    document.getElementById("btn-open-form-estado")?.addEventListener("click", renderFormEstado);
    document.getElementById("btn-open-form-adquirir")?.addEventListener("click", renderFormAdquirir);
    document.getElementById("btn-open-form-baja")?.addEventListener("click", renderFormBaja);
    document.getElementById("btn-open-form-prestamo")?.addEventListener("click", renderFormPrestamo);
    document.getElementById("btn-open-form-devolucion")?.addEventListener("click", renderFormDevolucion);
  }

  // Iniciar cuando el DOM esté listo
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => {
      injectWpAdminBar();
      injectWpActionsToolbar();
      injectWpModal();
      bindToolbarEvents();
    });
  } else {
    injectWpAdminBar();
    injectWpActionsToolbar();
    injectWpModal();
    bindToolbarEvents();
  }
})();