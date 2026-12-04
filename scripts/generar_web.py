from pathlib import Path
import re, json, yaml, html

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"

def load_markdown_records(folder, kind):
    records = []
    for path in sorted(folder.glob("*.md")):
        if path.name.lower() == "readme.md":
            continue
        raw = path.read_text(encoding="utf-8")
        match = re.match(r"\A---\s*\n(.*?)\n---\s*(?:\n(.*))?\Z", raw, re.S)
        if not match:
            continue
        try:
            data = yaml.safe_load(match.group(1)) or {}
        except yaml.YAMLError as exc:
            raise SystemExit(f"Error YAML en {path}: {exc}")
        data["_id"] = data.get("id") or data.get("id_ejemplar") or path.stem
        data["_kind"] = kind
        data["_notes"] = (match.group(2) or "").strip()
        records.append(data)
    return records

proposals = load_markdown_records(ROOT / "propuestas", "propuesta")
books = load_markdown_records(ROOT / "catalogo", "libro")
copies = load_markdown_records(ROOT / "ejemplares", "ejemplar")

loan_path = ROOT / "prestamos" / "prestamos.yml"
loan_data = yaml.safe_load(loan_path.read_text(encoding="utf-8")) or {}
loans = loan_data.get("prestamos", [])

# Guard rail: public records must use an alias field, never a personal-name field.
for loan in loans:
    if any(k in loan for k in ("nombre", "nombre_completo", "email", "telefono", "direccion", "socio")):
        raise SystemExit("Privacidad: se detectó un posible dato personal en préstamos. Usa solo socio_alias.")
    if loan.get("estado", "activo") == "activo" and not loan.get("socio_alias"):
        raise SystemExit(f"Préstamo {loan.get('id', '?')}: falta socio_alias.")

copy_by_id = {c.get("id_ejemplar"): c for c in copies}
book_by_id = {b.get("id"): b for b in books}

def active_loan_for(copy_id):
    for loan in loans:
        if loan.get("ejemplar") == copy_id and loan.get("estado", "activo") == "activo":
            return loan
    return None

for copy in copies:
    loan = active_loan_for(copy.get("id_ejemplar"))
    copy["_public_status"] = "Prestado" if loan else ("Disponible" if copy.get("estado", "disponible") == "disponible" else copy.get("estado", "Sin estado").replace("_", " ").capitalize())
    copy["_borrower"] = loan.get("socio_alias") if loan else ""

def safe(v):
    if v is None:
        return ""
    if isinstance(v, list):
        return ", ".join(str(x) for x in v if x not in (None, ""))
    return str(v)

payload = {
    "propuestas": [{
        "id": p.get("id", p["_id"]), "titulo": p.get("titulo", "Sin título"),
        "autor": safe(p.get("autor")), "categoria": p.get("categoria", "Otros"),
        "saga": p.get("saga", ""), "volumen": p.get("volumen"),
        "estado": p.get("estado", "pendiente"), "prioridad": p.get("prioridad", "sin_valorar"),
        "tipo": p.get("tipo_documento", ""), "motivo": re.sub(r"(?m)^#+\s.*$", "", p["_notes"]).strip()[:800],
        "sinopsis": p.get("sinopsis", ""),
        "isbn": p.get("isbn_referencia", ""),
        "editorial": p.get("editorial", ""),
        "anio": p.get("anio_publicacion", ""),
        "paginas": p.get("paginas", ""),
        "generos": p.get("generos") if isinstance(p.get("generos"), list) else [],
        "tematicas": p.get("tematicas") if isinstance(p.get("tematicas"), list) else [],
        "imagen": p.get("imagen", "")
    } for p in proposals],
    "libros": [{
        "id": b.get("id", b["_id"]), "titulo": b.get("titulo", "Sin título"),
        "autor": safe(b.get("autor")), "categoria": b.get("categoria", "Otros"),
        "editorial": b.get("editorial", ""), "anio": b.get("anio_publicacion", ""),
        "isbn": b.get("isbn", ""), "estado": b.get("estado_catalogo", "pendiente_de_completar"),
        "saga": b.get("saga", ""), "volumen": b.get("volumen"),
        "sinopsis": re.sub(r"(?m)^#+\s.*$", "", b["_notes"]).strip()[:800],
        "generos": b.get("generos") if isinstance(b.get("generos"), list) else [],
        "tematicas": b.get("tematicas") if isinstance(b.get("tematicas"), list) else [],
        "imagen": b.get("imagen", "")
    } for b in books],
    "ejemplares": [{
        "id": c.get("id_ejemplar"), "bibliografico": c.get("id_bibliografico"),
        "titulo": book_by_id.get(c.get("id_bibliografico"), {}).get("titulo", c.get("id_bibliografico", "Ficha pendiente")),
        "ubicacion": c.get("ubicacion", ""), "estado": c["_public_status"],
        "alias": c["_borrower"]
    } for c in copies],
}
(WEB / "datos.js").write_text("window.BIBLIOTECA_DATA = " + json.dumps(payload, ensure_ascii=False) + ";\n", encoding="utf-8")

# Static shell and assets are versioned in web/; this script only refreshes data.js.
index = WEB / "index.html"
if not index.exists():
    raise SystemExit("Falta web/index.html")
print(f"Web preparada: {len(books)} fichas, {len(copies)} ejemplares y {len(proposals)} propuestas.")