"""
Convierte una propuesta (PROP-XXXX) en una ficha de catálogo (BIB-XXXX)
y genera automáticamente su ejemplar físico para préstamo (EJ-XXXX).
Opcionalmente enriquece los datos consultando la API mediante el ISBN proporcionado.
"""

from pathlib import Path
import re, sys, yaml, datetime
from enriquecer_isbn import buscar_datos_por_isbn, limpiar_isbn

ROOT = Path(__file__).resolve().parents[1]
PROPUESTAS_DIR = ROOT / "propuestas"
CATALOGO_DIR = ROOT / "catalogo"
EJEMPLARES_DIR = ROOT / "ejemplares"

def siguiente_id(carpeta, prefijo):
    max_id = 0
    pattern = re.compile(rf"^{prefijo}-(\d+)\.md$")
    for f in carpeta.glob("*.md"):
        m = pattern.match(f.name)
        if m:
            max_id = max(max_id, int(m.group(1)))
    return f"{prefijo}-{max_id + 1:04d}"

def adquirir_propuesta(propuesta_id, isbn="", ubicacion="Estantería General", forzar=False):
    prop_path = PROPUESTAS_DIR / f"{propuesta_id}.md"
    if not prop_path.exists():
        raise FileNotFoundError(f"No existe la propuesta {prop_path}")

    raw = prop_path.read_text(encoding="utf-8")
    match = re.match(r"\A---\s*\n(.*?)\n---\s*(?:\n(.*))?\Z", raw, re.S)
    if not match:
        raise ValueError(f"Formato no válido en {prop_path}")

    prop_data = yaml.safe_load(match.group(1)) or {}
    notas = (match.group(2) or "").strip()

    estado_actual = str(prop_data.get("estado", "")).lower()
    if estado_actual != "aceptada" and not forzar:
        raise ValueError(f"Consistencia: La propuesta {propuesta_id} está en estado '{estado_actual}'. Solo se pueden incorporar al catálogo propuestas con estado 'aceptada'. Use --force para omitir esta validación.")

    # 1. Enriquecer por ISBN si se facilita
    isbn_clean = limpiar_isbn(isbn)
    info_isbn = {}
    if isbn_clean:
        print(f"Buscando información bibliográfica para ISBN {isbn_clean}...")
        res = buscar_datos_por_isbn(isbn_clean, prop_data.get("titulo", ""), str(prop_data.get("autor", "")))
        if res:
            info_isbn = res
            print(f"Encontrados datos en {res.get('fuente')}: {res.get('editorial')}, {res.get('anio_publicacion')}")

    # 2. Generar IDs correlativos
    bib_id = siguiente_id(CATALOGO_DIR, "BIB")
    ej_id = siguiente_id(EJEMPLARES_DIR, "EJ")
    fecha_hoy = datetime.date.today().isoformat()

    # Autores en formato lista
    autores = info_isbn.get("autor")
    if not autores:
        aut_prop = prop_data.get("autor")
        autores = aut_prop if isinstance(aut_prop, list) else [aut_prop] if aut_prop else ["Autor desconocido"]

    # 3. Crear ficha de Catálogo (BIB-XXXX.md)
    titulo = info_isbn.get("titulo") or prop_data.get("titulo", "Sin título")
    editorial = info_isbn.get("editorial") or ""
    anio = info_isbn.get("anio_publicacion") or None
    paginas = info_isbn.get("paginas") or None
    portada = info_isbn.get("portada") or prop_data.get("imagen", "")
    sinopsis = info_isbn.get("sinopsis") or notas

    catalogo_yaml = {
        "id": bib_id,
        "id_obra": f"OBR-{bib_id.split('-')[1]}",
        "propuesta_origen": propuesta_id,
        "titulo": titulo,
        "subtitulo": info_isbn.get("subtitulo", ""),
        "autor": autores,
        "otros_responsables": [],
        "tipo_documento": prop_data.get("tipo_documento", "Libro"),
        "editorial": editorial,
        "coleccion": prop_data.get("saga", ""),
        "numero_serie": "",
        "anio_publicacion": anio,
        "edicion": "",
        "isbn": isbn_clean,
        "idioma": "es",
        "pais_publicacion": "España",
        "paginas": paginas,
        "formato": "Tapa blanda / Rústica",
        "categoria": prop_data.get("categoria", "Otros"),
        "generos": prop_data.get("generos", []),
        "tematicas": prop_data.get("tematicas", []),
        "saga": prop_data.get("saga", ""),
        "numero_orden": prop_data.get("volumen"),
        "volumen": prop_data.get("volumen"),
        "fecha_catalogacion": fecha_hoy,
        "catalogado_por": "Sistema de Adquisición VeJ",
        "estado_catalogo": "completo" if editorial and anio else "pendiente_de_completar",
        "imagen": portada
    }

    bib_md = f"""---
{yaml.dump(catalogo_yaml, sort_keys=False, allow_unicode=True)}---

## Descripción

{sinopsis}

## Notas bibliográficas

Catalogado automáticamente a partir de la propuesta {propuesta_id}.
"""
    (CATALOGO_DIR / f"{bib_id}.md").write_text(bib_md, encoding="utf-8")
    print(f"Creada ficha en catálogo: {bib_id} ({titulo})")

    # 4. Crear ejemplar físico (EJ-XXXX.md)
    ejemplar_yaml = {
        "id_ejemplar": ej_id,
        "id_bibliografico": bib_id,
        "ubicacion": ubicacion,
        "estado": "disponible",
        "estado_fisico": "bueno",
        "fecha_adquisicion": fecha_hoy,
        "procedencia": "Compra asociación / Donación",
        "observaciones": f"Procedente de propuesta {propuesta_id}"
    }

    ej_md = f"""---
{yaml.dump(ejemplar_yaml, sort_keys=False, allow_unicode=True)}---

## Observaciones

Ejemplar número 1 incorporado a la colección.
"""
    (EJEMPLARES_DIR / f"{ej_id}.md").write_text(ej_md, encoding="utf-8")
    print(f"Creado ejemplar físico: {ej_id}")

    # 5. Actualizar estado de la propuesta a 'adquirida'
    prop_data["estado"] = "adquirida"
    nueva_prop_md = f"""---
{yaml.dump(prop_data, sort_keys=False, allow_unicode=True)}---

{notas}
"""
    prop_path.write_text(nueva_prop_md, encoding="utf-8")
    print(f"Propuesta {propuesta_id} actualizada a estado: adquirida")

    return bib_id, ej_id

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python scripts/adquirir_propuesta.py <PROP-XXXX> [ISBN] [Ubicación] [--force]")
        sys.exit(1)

    args = [a for a in sys.argv[1:] if a != "--force"]
    forzar = "--force" in sys.argv

    prop_arg = args[0].upper()
    isbn_arg = args[1] if len(args) > 1 else ""
    ubic_arg = args[2] if len(args) > 2 else "Estantería General"

    adquirir_propuesta(prop_arg, isbn_arg, ubic_arg, forzar=forzar)