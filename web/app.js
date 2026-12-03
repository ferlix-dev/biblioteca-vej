(() => {
  const data = window.BIBLIOTECA_DATA || {libros:[], propuestas:[], ejemplares:[]};
  const $ = id => document.getElementById(id);
  const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const statusLabel = s => ({pendiente:"Pendiente",en_revision:"En revisión",aceptada:"Aceptada",rechazada:"Rechazada",adquirida:"Adquirida",completo:"Completo",pendiente_de_completar:"Ficha por completar"}[s] || String(s || "Sin estado").replaceAll("_"," "));
  const categories = [...new Set(data.libros.map(x=>x.categoria).filter(Boolean))].sort();
  categories.forEach(cat => $("catalog-category").insertAdjacentHTML("beforeend", `<option value="${esc(cat)}">${esc(cat)}</option>`));
  $("stat-books").textContent = data.libros.length;
  $("stat-copies").textContent = data.ejemplares.length;
  $("stat-proposals").textContent = data.propuestas.length;

  function getFilteredBooks(){
    const q = $("catalog-search").value.toLocaleLowerCase("es"), cat = $("catalog-category").value;
    return data.libros.filter(x => (!cat || x.categoria === cat) && [x.titulo, x.autor, x.categoria, x.isbn].join(" ").toLocaleLowerCase("es").includes(q));
  }

  function getFilteredProposals(){
    const q = $("proposal-search").value.toLocaleLowerCase("es"), status = $("proposal-status").value;
    return data.propuestas.filter(x => (!status || x.estado === status) && [x.titulo, x.autor, x.categoria, x.saga].join(" ").toLocaleLowerCase("es").includes(q));
  }

  function renderBooks(){
    const rows = getFilteredBooks();
    $("catalog-count").textContent = `${rows.length} de ${data.libros.length}`;
    $("catalog-list").innerHTML = rows.map(x=>`<article class="item"><div class="item-top"><span class="tag">${esc(x.categoria)}</span><span class="status">${esc(statusLabel(x.estado))}</span></div><h3>${esc(x.titulo)}</h3><p class="byline">${esc(x.autor)}</p><p class="meta">${esc([x.editorial,x.anio].filter(Boolean).join(" · ") || x.id)}</p></article>`).join("");
    $("catalog-empty").hidden = rows.length !== 0;
  }

  function renderProposals(){
    const rows = getFilteredProposals();
    $("proposal-count").textContent = `${rows.length} de ${data.propuestas.length}`;
    $("proposal-list").innerHTML = rows.map(x=>`<article class="item"><div class="item-top"><span class="tag">${esc(x.categoria)}</span><span class="status pending">${esc(statusLabel(x.estado))}</span></div><h3>${esc(x.titulo)}</h3><p class="byline">${esc(x.autor)}</p><p class="meta">${esc([x.saga,x.volumen?`Volumen ${x.volumen}`:"",x.id].filter(Boolean).join(" · "))}</p></article>`).join("");
    $("proposal-empty").hidden = rows.length !== 0;
  }

  function renderLoans(){
    const rows = data.ejemplares;
    $("loan-count").textContent = `${rows.length} ejemplares`;
    $("loan-list").innerHTML = rows.length ? `<div class="loan-row head"><span>Obra</span><span>Ejemplar</span><span>Disponibilidad</span><span>Socio</span></div>` + rows.map(x=>`<div class="loan-row"><strong>${esc(x.titulo)}</strong><span>${esc(x.id)}</span><span>${esc(x.estado)}</span><span>${esc(x.alias || "—")}</span></div>`).join("") : "";
    $("loan-empty").hidden = rows.length !== 0;
  }

  function mapBooksForExcel(list){
    return list.map(b => ({
      "ID": b.id,
      "Título": b.titulo,
      "Autoría": b.autor,
      "Categoría": b.categoria,
      "Editorial": b.editorial || "—",
      "Año": b.anio || "—",
      "ISBN": b.isbn || "—",
      "Estado Catálogo": statusLabel(b.estado)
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
      "Estado": statusLabel(p.estado),
      "Prioridad": p.prioridad || "sin_valorar",
      "Tipo": p.tipo || "—",
      "Motivo": p.motivo || "—"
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
    ["catalogo","propuestas","prestamos"].forEach(t=>$("panel-"+t).hidden=t!==btn.dataset.tab);
  }));

  ["catalog-search","catalog-category"].forEach(id=>$(id).addEventListener("input",renderBooks));
  ["proposal-search","proposal-status"].forEach(id=>$(id).addEventListener("input",renderProposals));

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
  if(repo){$("github-link").href=`https://github.com/${repo}`;$("issue-link").href=`https://github.com/${repo}/issues/new?template=proponer-obra.yml`;}

  renderBooks();renderProposals();renderLoans();
})();