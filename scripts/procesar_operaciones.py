"""
Procesa operaciones de biblioteca enviadas mediante GitHub Issues:
- [PRESTAMO]: Registra el préstamo de un ejemplar físico en prestamos/prestamos.yml y actualiza el ejemplar.
- [DEVOLUCION]: Cierra el préstamo activo en prestamos/prestamos.yml y pone el ejemplar en disponible.
- [ESTADO]: Modifica el estado de una propuesta (PROP-XXXX) a pendiente, en_revision, aceptada, aplazada o rechazada.
- [ADQUISICION]: Si la propuesta está aceptada, ejecuta la adquisición automática (creando BIB-XXXX y EJ-XXXX).
"""

from pathlib import Path
import re, sys, yaml, datetime, argparse

ROOT = Path(__file__).resolve().parents[1]
PROPUESTAS_DIR = ROOT / "propuestas"
CATALOGO_DIR = ROOT / "catalogo"
EJEMPLARES_DIR = ROOT / "ejemplares"
PRESTAMOS_FILE = ROOT / "prestamos" / "prestamos.yml"

sys.path.insert(0, str(ROOT / "scripts"))
from adquirir_propuesta import adquirir_propuesta

def load_yaml_frontmatter(path):
    raw = path.read_text(encoding="utf-8")
    m = re.match(r"\A---\s*\n(.*?)\n---\s*(?:\n(.*))?\Z", raw, re.S)
    if not m:
        return None, ""
    return yaml.safe_load(m.group(1)) or {}, m.group(2) or ""

def save_yaml_frontmatter(path, data, body=""):
    content = f"---\n{yaml.dump(data, sort_keys=False, allow_unicode=True)}---\n\n{body.strip()}\n"
    path.write_text(content, encoding="utf-8")

def parse_issue_fields(body):
    fields = {}
    for line in body.splitlines():
        line = line.strip()
        if ":" in line and not line.startswith("#"):
            k, v = line.split(":", 1)
            fields[k.strip().lower()] = v.strip()
    return fields

def siguiente_prestamo_id(prestamos):
    max_id = 0
    pattern = re.compile(r"^PRE-(\d+)$")
    for p in prestamos:
        m = pattern.match(p.get("id", ""))
        if m:
            max_id = max(max_id, int(m.group(1)))
    return f"PRE-{max_id + 1:04d}"

def procesar_prestamo(issue_title, issue_body, issue_user):
    fields = parse_issue_fields(issue_body)
    
    # Extraer ejemplar de título o cuerpo
    m = re.search(r"EJ-\d{4}", issue_title.upper()) or re.search(r"EJ-\d{4}", issue_body.upper())
    if not m:
        return False, "Error: No se identificó el código de ejemplar (EJ-XXXX) en la solicitud."
    ej_id = m.group(0)

    ej_path = EJEMPLARES_DIR / f"{ej_id}.md"
    if not ej_path.exists():
        return False, f"Error: El ejemplar {ej_id} no existe en la biblioteca."

    ej_data, ej_body = load_yaml_frontmatter(ej_path)
    if not ej_data:
        return False, f"Error: Formato corrupto en {ej_path}."

    if ej_data.get("estado") != "disponible":
        return False, f"Aviso: El ejemplar {ej_id} no está disponible (Estado actual: {ej_data.get('estado')})."

    # Prestatario
    prestatario = fields.get("prestatario") or issue_user
    # Asegurar que se guarde como alias limpio
    if not prestatario.lower().startswith("socio"):
        prestatario = f"Socio ({prestatario})"

    fecha_hoy = datetime.date.today().isoformat()
    duracion = int(fields.get("duracion") or 30)
    fecha_prev = (datetime.date.today() + datetime.timedelta(days=duracion)).isoformat()

    # Cargar prestamos.yml
    p_data = yaml.safe_load(PRESTAMOS_FILE.read_text(encoding="utf-8")) or {}
    prestamos = p_data.get("prestamos", [])

    pre_id = siguiente_prestamo_id(prestamos)
    nuevo_prestamo = {
        "id": pre_id,
        "ejemplar": ej_id,
        "socio_alias": prestatario,
        "fecha_prestamo": fecha_hoy,
        "fecha_devolucion_prevista": fecha_prev,
        "fecha_devolucion": None,
        "estado": "activo"
    }
    prestamos.append(nuevo_prestamo)
    p_data["prestamos"] = prestamos

    PRESTAMOS_FILE.write_text(
        "# Solo alias públicos. Nunca nombres reales ni datos de contacto.\n" +
        yaml.dump(p_data, sort_keys=False, allow_unicode=True),
        encoding="utf-8"
    )

    # Actualizar estado del ejemplar
    ej_data["estado"] = "prestado"
    save_yaml_frontmatter(ej_path, ej_data, ej_body)

    return True, f"Préstamo registrado con éxito ({pre_id}). Ejemplar {ej_id} prestado a {prestatario} hasta el {fecha_prev}."

def procesar_devolucion(issue_title, issue_body, issue_user):
    fields = parse_issue_fields(issue_body)
    m = re.search(r"EJ-\d{4}", issue_title.upper()) or re.search(r"EJ-\d{4}", issue_body.upper())
    if not m:
        return False, "Error: No se identificó el código de ejemplar (EJ-XXXX) en la devolución."
    ej_id = m.group(0)

    ej_path = EJEMPLARES_DIR / f"{ej_id}.md"
    if not ej_path.exists():
        return False, f"Error: El ejemplar {ej_id} no existe."

    p_data = yaml.safe_load(PRESTAMOS_FILE.read_text(encoding="utf-8")) or {}
    prestamos = p_data.get("prestamos", [])

    prestamo_activo = None
    for p in prestamos:
        if p.get("ejemplar") == ej_id and p.get("estado") == "activo":
            prestamo_activo = p
            break

    fecha_hoy = datetime.date.today().isoformat()
    if prestamo_activo:
        prestamo_activo["estado"] = "devuelto"
        prestamo_activo["fecha_devolucion"] = fecha_hoy
        PRESTAMOS_FILE.write_text(
            "# Solo alias públicos. Nunca nombres reales ni datos de contacto.\n" +
            yaml.dump(p_data, sort_keys=False, allow_unicode=True),
            encoding="utf-8"
        )

    # Actualizar ejemplar
    ej_data, ej_body = load_yaml_frontmatter(ej_path)
    if ej_data:
        ej_data["estado"] = "disponible"
        nuevo_fisico = fields.get("estado físico") or fields.get("estado_fisico") or fields.get("estado")
        if nuevo_fisico:
            ej_data["estado_fisico"] = nuevo_fisico
        save_yaml_frontmatter(ej_path, ej_data, ej_body)

    return True, f"Devolución del ejemplar {ej_id} completada y registrada en el historial. El ejemplar vuelve a estar disponible para préstamo."

def procesar_cambio_estado(issue_title, issue_body, issue_user):
    fields = parse_issue_fields(issue_body)
    m_prop = re.search(r"PROP-\d{4}", issue_title.upper()) or re.search(r"PROP-\d{4}", issue_body.upper())
    if not m_prop:
        return False, "Error: No se identificó el código de propuesta (PROP-XXXX)."
    prop_id = m_prop.group(0)

    prop_path = PROPUESTAS_DIR / f"{prop_id}.md"
    if not prop_path.exists():
        return False, f"Error: La propuesta {prop_id} no existe."

    # Determinar nuevo estado
    nuevo_estado = fields.get("nuevo estado") or fields.get("nuevo_estado") or fields.get("estado")
    if not nuevo_estado:
        m_est = re.search(r"->\s*([a-zA-Z_]+)", issue_title)
        if m_est:
            nuevo_estado = m_est.group(1).strip().lower()

    if not nuevo_estado:
        return False, "Error: No se indicó el nuevo estado para la propuesta."

    estados_validos = ["pendiente", "en_revision", "aceptada", "aplazada", "rechazada", "adquirida"]
    nuevo_estado = nuevo_estado.lower().replace(" ", "_")
    if nuevo_estado not in estados_validos:
        return False, f"Error: Estado '{nuevo_estado}' no válido. Opciones: {', '.join(estados_validos)}."

    prop_data, prop_body = load_yaml_frontmatter(prop_path)
    if not prop_data:
        return False, f"Error al leer la propuesta {prop_id}."

    estado_anterior = prop_data.get("estado", "desconocido")
    prop_data["estado"] = nuevo_estado

    # Si pasa a 'aceptada' y se especificó prioridad
    prioridad_val = fields.get("prioridad")
    if nuevo_estado == "aceptada" and prioridad_val in ["alta", "media", "baja"]:
        prop_data["prioridad"] = prioridad_val
    
    motivo = fields.get("motivo")
    if motivo and motivo != "Sin observaciones":
        prio_txt = f" (Prioridad: {prop_data.get('prioridad')})" if nuevo_estado == "aceptada" else ""
        prop_body = prop_body.strip() + f"\n\n> **Actualización ({datetime.date.today().isoformat()}):** Pasa a estado `{nuevo_estado}`{prio_txt} por moderación: {motivo}"

    save_yaml_frontmatter(prop_path, prop_data, prop_body)
    prio_msg = f" [Prioridad: {prop_data.get('prioridad')}]" if nuevo_estado == "aceptada" else ""
    return True, f"Propuesta {prop_id} actualizada: `{estado_anterior}` ➔ `{nuevo_estado}`{prio_msg}."

def procesar_adquisicion(issue_title, issue_body, issue_user):
    fields = parse_issue_fields(issue_body)
    m_prop = re.search(r"PROP-\d{4}", issue_title.upper()) or re.search(r"PROP-\d{4}", issue_body.upper())
    if not m_prop:
        return False, "Error: No se identificó el código de propuesta (PROP-XXXX)."
    prop_id = m_prop.group(0)

    prop_path = PROPUESTAS_DIR / f"{prop_id}.md"
    if not prop_path.exists():
        return False, f"Error: La propuesta {prop_id} no existe."

    prop_data, _ = load_yaml_frontmatter(prop_path)
    if not prop_data:
        return False, f"Error al leer {prop_id}."

    if prop_data.get("estado") != "aceptada":
        return False, f"Consistencia: La propuesta {prop_id} tiene estado '{prop_data.get('estado')}'. Para ser adquirida debe haber sido 'aceptada' previamente por moderación."

    isbn = fields.get("isbn", "")
    if "no especificado" in isbn.lower():
        isbn = ""
    ubicacion = fields.get("ubicación") or fields.get("ubicacion") or "Estantería General"

    try:
        bib_id, ej_id = adquirir_propuesta(prop_id, isbn=isbn, ubicacion=ubicacion, forzar=False)
        return True, f"Adquisición completada para {prop_id}. Creada ficha de catálogo `{bib_id}` y ejemplar físico `{ej_id}` ({ubicacion})."
    except Exception as exc:
        return False, f"Fallo al adquirir propuesta: {exc}"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--issue-file", required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--user", required=True)
    parser.add_argument("--number", required=True)
    parser.add_argument("--comment-file", required=True)
    args = parser.parse_args()

    body = Path(args.issue_file).read_text(encoding="utf-8")
    title = args.title

    success = False
    message = ""
    tipo = "DESCONOCIDO"

    if "[PRESTAMO]" in title.upper():
        tipo = "PRESTAMO"
        success, message = procesar_prestamo(title, body, args.user)
    elif "[DEVOLUCION]" in title.upper():
        tipo = "DEVOLUCION"
        success, message = procesar_devolucion(title, body, args.user)
    elif "[ESTADO]" in title.upper():
        tipo = "ESTADO"
        success, message = procesar_cambio_estado(title, body, args.user)
    elif "[ADQUISICION]" in title.upper():
        tipo = "ADQUISICION"
        success, message = procesar_adquisicion(title, body, args.user)
    else:
        message = "No es una operación reconocida por este procesador."

    # Regenerar datos de la web si hubo éxito
    if success:
        import subprocess
        subprocess.run([sys.executable, str(ROOT / "scripts" / "generar_web.py")], check=True)

    comment = f"""### 📚 Gestión Automatizada de Biblioteca VeJ

**Operación:** `{tipo}`
**Resultado:** {'✅ Éxito' if success else '⚠️ Atención / Error'}

{message}
"""
    Path(args.comment_file).write_text(comment, encoding="utf-8")
    print(f"STATUS={'success' if success else 'failed'}")
    print(f"TIPO={tipo}")

if __name__ == "__main__":
    main()