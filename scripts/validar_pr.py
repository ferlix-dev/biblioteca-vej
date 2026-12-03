from pathlib import Path
import re
import sys
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from clasificacion import OFFICIAL_CATEGORIES, OFFICIAL_GENRES, OFFICIAL_THEMES

def get_changed_files():
    if len(sys.argv) > 1:
        return [Path(p.strip()) for p in sys.argv[1:] if p.strip()]
    import subprocess
    cmd = ["git", "diff", "--name-only", "origin/main...HEAD"]
    res = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
    if res.returncode != 0:
        cmd = ["git", "diff", "--name-only", "HEAD~1...HEAD"]
        res = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
    files = [Path(line.strip()) for line in res.stdout.splitlines() if line.strip()]
    return files

def main():
    changed = get_changed_files()
    if not changed:
        print("No se detectaron archivos modificados en este PR.")
        return

    errors = []
    print(f"Archivos modificados en el PR ({len(changed)}):")
    for f in changed:
        print(f" - {f}")

    for f in changed:
        parts = f.parts
        if not parts or parts[0] != "propuestas" or not f.name.endswith(".md"):
            errors.append(f"Archivo no permitido: '{f}'. Actualmente los PR solo pueden añadir o modificar propuestas en 'propuestas/'.")
            continue

        if not re.match(r"^PROP-\d{4}\.md$", f.name):
            errors.append(f"Nombre de archivo inválido: '{f}'. Debe seguir el formato 'propuestas/PROP-XXXX.md' con 4 dígitos.")
            continue

        full_path = ROOT / f
        if not full_path.exists():
            continue

        raw = full_path.read_text(encoding="utf-8")
        match = re.match(r"\A---\s*\n(.*?)\n---\s*(?:\n(.*))?\Z", raw, re.S)
        if not match:
            errors.append(f"El archivo '{f}' no contiene frontmatter YAML válido entre '---'.")
            continue

        try:
            data = yaml.safe_load(match.group(1)) or {}
        except Exception as exc:
            errors.append(f"Error de sintaxis YAML en '{f}': {exc}")
            continue

        if data.get("id") != f.stem:
            errors.append(f"El campo 'id' ({data.get('id')}) en '{f}' no coincide con el nombre del archivo ({f.stem}).")

        for req in ("titulo", "autor", "categoria"):
            if not data.get(req):
                errors.append(f"Falta el campo obligatorio '{req}' en '{f}'.")

        cat = data.get("categoria")
        if cat and cat not in OFFICIAL_CATEGORIES:
            errors.append(f"Categoría no oficial '{cat}' en '{f}'. Debe ser una de: {', '.join(OFFICIAL_CATEGORIES)}.")

        gens = data.get("generos") or []
        for g in gens:
            if g not in OFFICIAL_GENRES:
                errors.append(f"Género no oficial '{g}' en '{f}'. Debe pertenecer a clasificacion/generos.yml.")

        tems = data.get("tematicas") or []
        for t in tems:
            if t not in OFFICIAL_THEMES:
                errors.append(f"Temática no oficial '{t}' en '{f}'. Debe pertenecer a clasificacion/tematicas.yml.")

    if errors:
        print("\nErrores de validación encontrados:")
        for err in errors:
            print(f"  [ERROR] {err}")
        sys.exit(1)

    print("\n[OK] Todas las propuestas modificadas son válidas y cumplen las restricciones.")

if __name__ == "__main__":
    main()