#!/usr/bin/env python3
"""
Escanea las propuestas en propuestas/PROP-XXXX.md que no tengan ISBN, portada o sinopsis
y busca enriquecerlas automáticamente con datos oficiales de librerías/Open Library/Wikipedia.
"""

from pathlib import Path
import re
import yaml
import sys
import time

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from enriquecer_isbn import buscar_datos_por_isbn, buscar_datos_por_titulo_autor

def enriquecer_propuestas(max_intentos=None, verbose=True):
    prop_dir = ROOT / "propuestas"
    if not prop_dir.exists():
        print("No existe el directorio de propuestas.")
        return 0

    prop_files = sorted(prop_dir.glob("PROP-*.md"))
    modificados = 0
    intentos = 0

    for f in prop_files:
        if max_intentos and intentos >= max_intentos:
            break

        raw = f.read_text(encoding="utf-8")
        match = re.match(r"\A---\s*\n(.*?)\n---\s*(?:\n(.*))?\Z", raw, re.S)
        if not match:
            continue

        try:
            data = yaml.safe_load(match.group(1)) or {}
        except Exception:
            continue

        body = match.group(2) or ""

        titulo = str(data.get("titulo") or "").strip()
        autores = data.get("autor") or []
        autor_principal = autores[0] if isinstance(autores, list) and autores else str(autores or "")
        isbn_ref = str(data.get("isbn_referencia") or "").strip()
        imagen = str(data.get("imagen") or "").strip()
        sinopsis = str(data.get("sinopsis") or "").strip()

        # Condición: si ya tiene ISBN Y portada Y sinopsis, se considera completo
        if isbn_ref and imagen and sinopsis:
            continue

        intentos += 1
        if verbose:
            print(f"[{f.stem}] Buscando datos para '{titulo}' ({autor_principal})...")

        meta = None
        if isbn_ref:
            meta = buscar_datos_por_isbn(isbn_ref, titulo, autor_principal)
        if not meta:
            meta = buscar_datos_por_titulo_autor(titulo, autor_principal)

        if not meta:
            if verbose:
                print(f"  -> No se encontraron datos para '{titulo}'.")
            time.sleep(0.5)
            continue

        cambios = False
        if not isbn_ref and meta.get("isbn"):
            data["isbn_referencia"] = meta["isbn"]
            cambios = True
        if not imagen and meta.get("portada"):
            data["imagen"] = meta["portada"]
            cambios = True
        if not sinopsis and meta.get("sinopsis"):
            data["sinopsis"] = meta["sinopsis"]
            cambios = True
        if not data.get("editorial") and meta.get("editorial"):
            data["editorial"] = meta["editorial"]
            cambios = True
        if not data.get("anio_publicacion") and meta.get("anio_publicacion"):
            data["anio_publicacion"] = meta["anio_publicacion"]
            cambios = True
        if not data.get("paginas") and meta.get("paginas"):
            data["paginas"] = meta["paginas"]
            cambios = True
        if not data.get("saga") and meta.get("saga"):
            data["saga"] = meta["saga"]
            cambios = True

        if cambios:
            yaml_str = yaml.safe_dump(data, allow_unicode=True, sort_keys=False).strip()
            nuevo_contenido = f"---\n{yaml_str}\n---\n{body}"
            f.write_text(nuevo_contenido, encoding="utf-8")
            modificados += 1
            if verbose:
                print(f"  [OK] Enriquecido: ISBN={data.get('isbn_referencia')} | Portada={'Si' if data.get('imagen') else 'No'} | Sinopsis={len(data.get('sinopsis', ''))} car.")

        time.sleep(0.5)

    if verbose:
        print(f"\nProceso finalizado: {modificados} propuestas enriquecidas de {intentos} revisadas.")

    if modificados > 0:
        import subprocess
        subprocess.run([sys.executable, str(ROOT / "scripts" / "generar_web.py")], check=True)

    return modificados

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Enriquecer propuestas incompletas con ISBN y metadatos")
    parser.add_argument("--max", type=int, default=None, help="Número máximo de propuestas a intentar enriquecer")
    args = parser.parse_args()
    enriquecer_propuestas(max_intentos=args.max)