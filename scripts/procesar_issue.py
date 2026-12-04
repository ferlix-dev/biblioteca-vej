from pathlib import Path
import unicodedata
import re
import sys
import yaml
from difflib import SequenceMatcher

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from clasificacion import normalizar_categoria, inferir_generos_y_tematicas

def normalize_text(text):
    if not text:
        return ""
    t = text.lower().strip()
    t = "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")
    t = re.sub(r"[^\w\s]", " ", t)
    t = re.sub(r"^(el|la|los|las|un|una|unos|unas|the)\s+", "", t)
    return re.sub(r"\s+", " ", t).strip()

def text_similarity(a, b):
    na, nb = normalize_text(a), normalize_text(b)
    if not na or not nb:
        return 0.0
    if na == nb:
        return 1.0
    return SequenceMatcher(None, na, nb).ratio()

def load_existing_records():
    records = []
    for folder, kind in [(ROOT / "propuestas", "propuesta"), (ROOT / "catalogo", "libro")]:
        if not folder.exists():
            continue
        for p in folder.glob("*.md"):
            if p.name.lower() == "readme.md":
                continue
            raw = p.read_text(encoding="utf-8")
            m = re.match(r"\A---\s*\n(.*?)\n---\s*(?:\n(.*))?\Z", raw, re.S)
            if not m:
                continue
            try:
                data = yaml.safe_load(m.group(1)) or {}
            except Exception:
                continue
            data["_path"] = str(p.relative_to(ROOT))
            data["_id"] = data.get("id") or p.stem
            data["_kind"] = kind
            records.append(data)
    return records

def check_duplicates(prop, existing_records):
    matches = []
    titulo = prop.get("titulo", "")
    autor = prop.get("autor", "")
    volumen = prop.get("volumen")
    saga = normalize_text(prop.get("saga", ""))

    norm_tit = normalize_text(titulo)
    nums_tit = set(re.findall(r"\b\d+\b", titulo))

    for rec in existing_records:
        rec_tit = rec.get("titulo", "")
        rec_aut = rec.get("autor", "")
        rec_vol = rec.get("volumen")
        rec_saga = normalize_text(rec.get("saga", ""))

        if isinstance(rec_aut, list):
            rec_aut = ", ".join(str(x) for x in rec_aut if x)
        else:
            rec_aut = str(rec_aut or "")

        norm_rec_tit = normalize_text(rec_tit)
        sim_tit = text_similarity(titulo, rec_tit)
        sim_aut = text_similarity(autor, rec_aut)
        nums_rec_tit = set(re.findall(r"\b\d+\b", rec_tit))

        # Si ambos tienen volumen/orden especificado y son distintos, NO es duplicado
        if volumen is not None and rec_vol is not None and str(volumen) != str(rec_vol):
            continue

        # Si ambos títulos contienen números identificativos (ej: "tomo 1" vs "tomo 2") y difieren, NO es duplicado
        if nums_tit and nums_rec_tit and nums_tit != nums_rec_tit:
            continue

        # Criterio de duplicado:
        # 1. Título normalizado idéntico
        # 2. O título muy similar (>=0.85) y autor coincidente/similar (>=0.6)
        # 3. O título idéntico y autor no especificado
        is_dup = False
        reasons = []
        if norm_tit == norm_rec_tit and norm_tit:
            # Si pertenecen a la misma saga pero diferente volumen, no es duplicado
            if volumen is not None and rec_vol is not None and volumen != rec_vol:
                is_dup = False
            else:
                is_dup = True
                reasons.append("Título idéntico")
        elif sim_tit >= 0.85:
            # Evitar falsos positivos si los números difieren
            if not (nums_tit and nums_rec_tit and nums_tit != nums_rec_tit):
                if not autor or not rec_aut or sim_aut >= 0.6:
                    is_dup = True
                    reasons.append(f"Título muy similar ({int(sim_tit*100)}%)")

        if is_dup:
            matches.append({
                "id": rec["_id"],
                "titulo": rec_tit,
                "autor": rec_aut,
                "kind": rec["_kind"],
                "path": rec["_path"],
                "sim_tit": sim_tit,
                "sim_aut": sim_aut,
                "reasons": reasons
            })
    return matches

def parse_issue_sections(body):
    sections = {}
    current_key = None
    lines = []
    for line in body.splitlines():
        header_match = re.match(r"^###\s+(.*)$", line.strip())
        if header_match:
            if current_key:
                sections[current_key] = "\n".join(lines).strip()
            current_key = header_match.group(1).strip()
            lines = []
        else:
            lines.append(line)
    if current_key:
        sections[current_key] = "\n".join(lines).strip()
    return sections

def clean_field(val):
    if not val:
        return ""
    v = val.strip()
    if v in ("_No response_", "None", "null", "N/A", "n/a"):
        return ""
    return v

def extract_rows_from_file(file_path, motivo, observaciones, edicion):
    p_path = Path(file_path)
    proposals = []
    rows = []
    
    if p_path.suffix.lower() == ".csv":
        import csv
        text = p_path.read_text(encoding="utf-8-sig", errors="replace")
        delim = ";" if text.count(";") > text.count(",") else ","
        reader = csv.reader(text.splitlines(), delimiter=delim)
        rows = [r for r in reader if any(str(cell).strip() for cell in r)]
    elif p_path.suffix.lower() in (".xlsx", ".xlsm"):
        import openpyxl
        wb = openpyxl.load_workbook(p_path, data_only=True)
        ws = wb.active
        raw_rows = list(ws.iter_rows(values_only=True))
        rows = [r for r in raw_rows if any(str(cell or "").strip() for cell in r)]

    if not rows or len(rows) < 2:
        return []

    headers = [normalize_text(str(h or "")) for h in rows[0]]
    idx_map = {}
    for i, h in enumerate(headers):
        if "titul" in h or "title" in h or "obra" in h:
            idx_map["titulo"] = i
        elif "autor" in h or "author" in h:
            idx_map["autor"] = i
        elif "categ" in h:
            idx_map["categoria"] = i
        elif "saga" in h or "serie" in h or "colecci" in h:
            idx_map["saga"] = i
        elif "vol" in h or "orden" in h or "numero" in h:
            idx_map["volumen"] = i

    if "titulo" not in idx_map:
        idx_map = {"titulo": 0, "autor": 1, "categoria": 2, "saga": 3, "volumen": 4}

    for row in rows[1:]:
        def val(k):
            idx = idx_map.get(k)
            if idx is not None and idx < len(row):
                v = row[idx]
                return "" if v is None else str(v).strip()
            return ""

        titulo = val("titulo")
        if not titulo:
            continue
        autor = val("autor")
        categoria = val("categoria") or "Otros"
        saga = val("saga")
        vol_str = val("volumen")
        volumen = None
        if vol_str:
            vm = re.search(r"\d+", vol_str)
            if vm:
                volumen = int(vm.group())

        proposals.append({
            "titulo": titulo,
            "autor": autor,
            "categoria": categoria,
            "saga": saga,
            "volumen": volumen,
            "motivo": motivo,
            "observaciones": observaciones,
            "isbn_referencia": edicion
        })

    return proposals

def parse_proposals_from_issue(body):
    sections = parse_issue_sections(body)
    
    # Extraer campos globales comunes
    motivo = ""
    for k, v in sections.items():
        if "por qué" in k.lower() or "motivo" in k.lower():
            motivo = clean_field(v)
            break

    observaciones = ""
    for k, v in sections.items():
        if "observaci" in k.lower():
            observaciones = clean_field(v)
            break

    edicion = ""
    for k, v in sections.items():
        if "edición" in k.lower() or "edicion" in k.lower() or "isbn" in k.lower():
            edicion = clean_field(v)
            break

    proposals = []

    # Caso 0: Archivo adjunto detectado (.xlsx o .csv)
    attachment_urls = re.findall(r'https?://github\.com/user-attachments/files/\S+?\.(?:xlsx|xlsm|csv)', body, re.I)
    if not attachment_urls:
        attachment_urls = re.findall(r'https?://\S+?\.(?:xlsx|xlsm|csv)', body, re.I)

    for url in attachment_urls:
        try:
            import urllib.request
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req) as resp:
                f_bytes = resp.read()
            ext = ".xlsx" if ".xls" in url.lower() else ".csv"
            tmp = ROOT / f"temp_upload{ext}"
            tmp.write_bytes(f_bytes)
            file_props = extract_rows_from_file(tmp, motivo, observaciones, edicion)
            proposals.extend(file_props)
            tmp.unlink(missing_ok=True)
        except Exception as exc:
            print(f"Aviso al descargar/procesar adjunto {url}: {exc}")

    # Caso 1: Nuevo formato de listado estructurado ("Listado de obras propuestas" o similar)
    obras_text = ""
    for k, v in sections.items():
        if "listado" in k.lower() or "obras" in k.lower() or "propuestas" in k.lower():
            obras_text = clean_field(v)
            break

    if obras_text:
        for line in obras_text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            # Quitar viñetas o numeraciones iniciales: "- ", "* ", "1. "
            line = re.sub(r"^[-*]\s+|\d+\.\s+", "", line).strip()
            if not line:
                continue

            # Ignorar líneas que sean solo archivos adjuntos o imágenes
            if re.match(r"^!?\[.*?\]\(https?://\S+\)$", line) or re.match(r"^<img\s+.*?>$", line):
                continue

            # Separar por tuberías '|'
            if "|" in line:
                parts = [p.strip() for p in line.split("|")]
                titulo = parts[0] if len(parts) > 0 else ""
                autor = parts[1] if len(parts) > 1 else ""
                categoria = parts[2] if len(parts) > 2 else "Otros"
                saga = parts[3] if len(parts) > 3 else ""
                volumen = None
                if len(parts) > 4 and parts[4]:
                    vol_m = re.search(r"\d+", parts[4])
                    if vol_m:
                        volumen = int(vol_m.group())
            else:
                # Separar por guión o guión largo " - "
                parts = [p.strip() for p in re.split(r"\s+[-—]\s+", line)]
                titulo = parts[0] if len(parts) > 0 else line
                autor = parts[1] if len(parts) > 1 else ""
                categoria = parts[2] if len(parts) > 2 else "Otros"
                saga = ""
                volumen = None

            if titulo:
                proposals.append({
                    "titulo": titulo,
                    "autor": autor,
                    "categoria": categoria or "Otros",
                    "saga": saga,
                    "volumen": volumen,
                    "motivo": motivo,
                    "observaciones": observaciones,
                    "isbn_referencia": edicion
                })

    # Caso 2: Formato clásico individual (un único libro con campos "Título", "Autoría", etc.)
    if not proposals:
        titulo = ""
        autor = ""
        categoria = "Otros"
        saga = ""
        volumen = None

        for k, v in sections.items():
            kl = k.lower()
            if "título" in kl or "titulo" in kl:
                titulo = clean_field(v)
            elif "autor" in kl:
                autor = clean_field(v)
            elif "categoría" in kl or "categoria" in kl:
                c = clean_field(v)
                if c:
                    categoria = c
            elif "saga" in kl:
                saga = clean_field(v)
            elif "volumen" in kl or "orden" in kl:
                vm = re.search(r"\d+", clean_field(v))
                if vm:
                    volumen = int(vm.group())

        if titulo:
            proposals.append({
                "titulo": titulo,
                "autor": autor,
                "categoria": categoria,
                "saga": saga,
                "volumen": volumen,
                "motivo": motivo,
                "observaciones": observaciones,
                "isbn_referencia": edicion
            })

    return proposals

def get_next_proposal_id():
    prop_dir = ROOT / "propuestas"
    max_num = 0
    if prop_dir.exists():
        for p in prop_dir.glob("PROP-*.md"):
            m = re.match(r"^PROP-(\d{4})\.md$", p.name)
            if m:
                num = int(m.group(1))
                if num > max_num:
                    max_num = num
    return max_num

def create_proposal_file(prop_data, prop_id, propuesto_por, fecha_propuesta):
    autores = []
    if prop_data.get("autor"):
        parts = re.split(r",\s*|\s+y\s+", str(prop_data["autor"]))
        autores = [p.strip() for p in parts if p.strip()]
    if not autores:
        autores = ["Desconocido"]

    cat_oficial = normalizar_categoria(prop_data.get("categoria"))
    prop_data["categoria"] = cat_oficial
    gens, tems = inferir_generos_y_tematicas(prop_data)

    # Enriquecimiento automático opcional por ISBN o Título + Autor
    isbn_ref = prop_data.get("isbn_referencia") or ""
    imagen_portada = prop_data.get("imagen") or ""
    sinopsis_oficial = prop_data.get("sinopsis") or ""
    editorial_val = prop_data.get("editorial") or ""
    anio_val = prop_data.get("anio_publicacion") or None
    paginas_val = prop_data.get("paginas") or None

    try:
        from enriquecer_isbn import buscar_datos_por_isbn, buscar_datos_por_titulo_autor
        datos_meta = None
        if isbn_ref:
            datos_meta = buscar_datos_por_isbn(isbn_ref, prop_data.get("titulo", ""), autores[0])
        if not datos_meta:
            datos_meta = buscar_datos_por_titulo_autor(prop_data.get("titulo", ""), autores[0])

        if datos_meta:
            if not isbn_ref and datos_meta.get("isbn"):
                isbn_ref = datos_meta["isbn"]
            if not imagen_portada and datos_meta.get("portada"):
                imagen_portada = datos_meta["portada"]
            if not sinopsis_oficial and datos_meta.get("sinopsis"):
                sinopsis_oficial = datos_meta["sinopsis"]
            if not editorial_val and datos_meta.get("editorial"):
                editorial_val = datos_meta["editorial"]
            if not anio_val and datos_meta.get("anio_publicacion"):
                anio_val = datos_meta["anio_publicacion"]
            if not paginas_val and datos_meta.get("paginas"):
                paginas_val = datos_meta["paginas"]
            if not prop_data.get("saga") and datos_meta.get("saga"):
                prop_data["saga"] = datos_meta["saga"]
    except Exception as exc:
        print(f"Aviso: no se pudo autoenriquecer '{prop_data.get('titulo')}': {exc}")

    frontmatter = {
        "id": prop_id,
        "titulo": str(prop_data.get("titulo", "")),
        "autor": autores,
        "otros_responsables": [],
        "tipo_documento": "Novela",
        "categoria": cat_oficial,
        "generos": gens,
        "tematicas": tems,
        "saga": prop_data.get("saga") or "",
        "numero_orden": prop_data.get("volumen"),
        "volumen": prop_data.get("volumen"),
        "idioma": "",
        "propuesto_por": propuesto_por or "",
        "fecha_propuesta": str(fecha_propuesta),
        "prioridad": "sin_valorar",
        "estado": "pendiente",
        "isbn_referencia": isbn_ref,
        "editorial": editorial_val,
        "anio_publicacion": anio_val,
        "paginas": paginas_val,
        "imagen": imagen_portada,
        "sinopsis": sinopsis_oficial
    }

    yaml_str = yaml.safe_dump(frontmatter, allow_unicode=True, sort_keys=False).strip()
    motivo = prop_data.get("motivo") or "Propuesta de adquisición."
    observaciones = prop_data.get("observaciones") or ""

    content = f"---\n{yaml_str}\n---\n\n## Motivo de la propuesta\n\n{motivo}\n\n## Observaciones\n\n{observaciones}\n"
    file_path = ROOT / "propuestas" / f"{prop_id}.md"
    file_path.write_text(content, encoding="utf-8")
    return file_path

def main():
    import argparse
    from datetime import date

    parser = argparse.ArgumentParser(description="Procesar propuestas desde GitHub Issues")
    parser.add_argument("--issue-file", required=True, help="Ruta al archivo con el cuerpo del issue")
    parser.add_argument("--user", default="Anónimo", help="Usuario de GitHub que abrió el issue")
    parser.add_argument("--number", default="0", help="Número del issue")
    parser.add_argument("--force", action="store_true", help="Forzar creación incluso si hay duplicados")
    parser.add_argument("--comment-file", default="issue_comment.md", help="Archivo donde escribir el comentario para el issue")
    args = parser.parse_args()

    issue_path = Path(args.issue_file)
    if not issue_path.exists():
        sys.exit(f"No existe el archivo de issue: {issue_path}")

    body = issue_path.read_text(encoding="utf-8")
    proposals = parse_proposals_from_issue(body)

    comment_path = Path(args.comment_file)

    if not proposals:
        msg = (
            "### ❌ No se detectaron obras en la propuesta\n\n"
            "No se ha podido extraer ninguna obra del formulario. "
            "Asegúrate de indicar al menos el **Título** y la **Autoría** siguiendo el formato indicado."
        )
        comment_path.write_text(msg, encoding="utf-8")
        print("STATUS=error")
        return

    existing = load_existing_records()

    valid_proposals = []
    discarded_duplicates = []

    for prop in proposals:
        dups = check_duplicates(prop, existing)
        if dups and not args.force:
            discarded_duplicates.append({"prop": prop, "duplicates": dups})
        else:
            valid_proposals.append(prop)
            # Evitar duplicados dentro del mismo lote
            existing.append({
                "_id": "LOTE",
                "titulo": prop["titulo"],
                "autor": prop.get("autor", ""),
                "volumen": prop.get("volumen"),
                "saga": prop.get("saga", ""),
                "_kind": "propuesta",
                "_path": ""
            })

    today = date.today().isoformat()

    # Caso 1: Todas las obras eran duplicadas
    if not valid_proposals:
        dup_lines = []
        for item in discarded_duplicates:
            p = item["prop"]
            dup_lines.append(f"- **{p['titulo']}** ({p.get('autor') or 'Autor no indicado'}):")
            for d in item["duplicates"]:
                reasons = ", ".join(d["reasons"])
                dup_lines.append(f"  - Ya existe como `{d['id']}`: *{d['titulo']}* ({d.get('autor', 'Desconocido')}) — [{reasons}]")

        msg = (
            "### ℹ️ Propuestas ya existentes (descartadas)\n\n"
            f"Hola @{args.user}, todas las obras sugeridas en esta solicitud ya figuran en la biblioteca o en propuestas anteriores:\n\n"
            + "\n".join(dup_lines) + "\n\n"
            "Por este motivo, no ha sido necesario crear nuevas fichas. ¡Muchas gracias por tu aportación!"
        )
        comment_path.write_text(msg, encoding="utf-8")
        print("STATUS=all_duplicates")
        return

    # Caso 2: Hay al menos una obra válida (se crean las válidas y se descartan los duplicados)
    next_num = get_next_proposal_id()
    created = []
    for prop in valid_proposals:
        next_num += 1
        prop_id = f"PROP-{next_num:04d}"
        create_proposal_file(prop, prop_id, args.user, today)
        created.append((prop_id, prop))

    # Regenerar datos de la web
    import subprocess
    subprocess.run([sys.executable, str(ROOT / "scripts" / "generar_web.py")], check=True)

    rows = []
    for pid, p in created:
        rows.append(f"| `{pid}` | **{p['titulo']}** | {p.get('autor', '—')} | {p.get('categoria', 'Otros')} |")

    dup_section = ""
    if discarded_duplicates:
        dup_lines = []
        for item in discarded_duplicates:
            p = item["prop"]
            dup_lines.append(f"- **{p['titulo']}** ({p.get('autor') or 'Autor no indicado'}):")
            for d in item["duplicates"]:
                reasons = ", ".join(d["reasons"])
                dup_lines.append(f"  - Ya existe como `{d['id']}`: *{d['titulo']}* ({d.get('autor', 'Desconocido')}) — [{reasons}]")

        dup_section = (
            "\n\n---\n\n"
            "### ℹ️ Obras omitidas por estar ya en el catálogo\n"
            "Las siguientes obras se han descartado automáticamente al estar registradas previamente:\n\n"
            + "\n".join(dup_lines)
        )

    override_note = "\n\n*(Aprobado con etiqueta de moderación)*" if args.force else ""

    msg = (
        "### ✅ ¡Propuesta incorporada con éxito!\n\n"
        f"Muchas gracias @{args.user} por colaborar con la Biblioteca VeJ. Se han generado las siguientes fichas en el catálogo de propuestas:\n\n"
        "| ID | Título | Autoría | Categoría |\n"
        "|---|---|---|---|\n"
        + "\n".join(rows) +
        dup_section +
        override_note +
        "\n\nLos cambios ya están integrados y la web se actualizará en unos minutos."
    )
    comment_path.write_text(msg, encoding="utf-8")
    print(f"STATUS=created\nCREATED_COUNT={len(created)}")

if __name__ == "__main__":
    main()