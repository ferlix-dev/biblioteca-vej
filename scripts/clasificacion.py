from pathlib import Path
import unicodedata
import re
import yaml

ROOT = Path(__file__).resolve().parents[1]

def normalize_key(text):
    if not text:
        return ""
    t = str(text).lower().strip()
    t = "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")
    t = re.sub(r"[^\w\s]", "", t)
    return re.sub(r"\s+", " ", t).strip()

def load_vocabularies():
    class_dir = ROOT / "clasificacion"
    cats = []
    gens = []
    tems = []

    cat_file = class_dir / "categorias.yml"
    if cat_file.exists():
        d = yaml.safe_load(cat_file.read_text(encoding="utf-8")) or {}
        cats = d.get("categorias", [])

    gen_file = class_dir / "generos.yml"
    if gen_file.exists():
        d = yaml.safe_load(gen_file.read_text(encoding="utf-8")) or {}
        gens = d.get("generos", [])

    tem_file = class_dir / "tematicas.yml"
    if tem_file.exists():
        d = yaml.safe_load(tem_file.read_text(encoding="utf-8")) or {}
        tems = d.get("tematicas", [])

    return cats, gens, tems

OFFICIAL_CATEGORIES, OFFICIAL_GENRES, OFFICIAL_THEMES = load_vocabularies()

CATEGORY_ALIASES = {
    "Cómic y novela gráfica": [
        "comic", "comics", "novela grafica", "manga", "tebeo", "tebeos", 
        "graphic novel", "bd", "historieta", "historietas", "anime"
    ],
    "Ciencia ficción": [
        "scifi", "sci fi", "sci-fi", "ciencia ficcion", "c ficcion", "c. ficcion",
        "space opera", "cyberpunk", "cifi", "distopia", "anticipacion", "solarpunk"
    ],
    "Fantasía": [
        "fantasia", "fantasy", "fantastica", "fantasia epica", "alta fantasia",
        "fantasia oscura", "grimdark", "espada y brujeria"
    ],
    "Juegos y rol": [
        "rol", "juegos", "juego", "juegos de rol", "juegos de mesa", "boardgames",
        "board games", "rpg", "ludica", "gamificacion", "dnd", "dd", "dyd"
    ],
    "Terror": [
        "terror", "horror", "miedo", "gotico", "suspense", "lovecraftiano"
    ],
    "Historia y mitología": [
        "historia", "historica", "novela historica", "mitologia", "mitos", 
        "leyendas", "antiguedad", "clasicos"
    ],
    "Divulgación y ensayo": [
        "ensayo", "divulgacion", "no ficcion", "ciencia", "filosofia", 
        "educacion", "pedagogia", "biografia", "memorias"
    ],
    "Otros": [
        "otros", "otro", "miscelanea", "general"
    ]
}

def normalizar_categoria(cat_input):
    if not cat_input:
        return "Otros"
    
    raw = str(cat_input).strip()
    norm = normalize_key(raw)

    # 1. Comprobación exacta con las oficiales
    for off in OFFICIAL_CATEGORIES:
        if normalize_key(off) == norm:
            return off

    # 2. Comprobación por alias / palabras clave
    for official_cat, aliases in CATEGORY_ALIASES.items():
        if norm in aliases or any(a in norm for a in aliases):
            return official_cat

    return "Otros"

def inferir_generos_y_tematicas(prop_data):
    texto = " ".join([
        str(prop_data.get("titulo", "")),
        str(prop_data.get("autor", "")),
        str(prop_data.get("categoria", "")),
        str(prop_data.get("saga", "")),
        str(prop_data.get("motivo", "")),
        str(prop_data.get("observaciones", ""))
    ]).lower()
    norm = normalize_key(texto)

    generos_detectados = set()
    tematicas_detectadas = set()

    # Mapeo de reglas para Géneros
    if any(k in norm for k in ["manga", "tanabe", "aso", "otaku", "shonen", "seinen", "tomo"]):
        generos_detectados.add("Manga")
        generos_detectados.add("Cómic")
    elif any(k in norm for k in ["comic", "novela grafica", "tebeo", "oesterheld"]):
        generos_detectados.add("Cómic")

    if any(k in norm for k in ["ciencia ficcion", "scifi", "espacio", "planeta", "asimov", "herbert", "weir"]):
        generos_detectados.add("Ciencia ficción")

    if any(k in norm for k in ["fantasia oscura", "grimdark", "abercrombie", "lovecraft", "kristoff"]):
        generos_detectados.add("Fantasía oscura")
    elif any(k in norm for k in ["fantasia", "sanderson", "tolkien", "rothfuss", "sapkowski", "juego de tronos"]):
        generos_detectados.add("Fantasía épica")

    if any(k in norm for k in ["terror", "horror", "stephen king", "lovecraft", "miedo"]):
        generos_detectados.add("Terror")

    if any(k in norm for k in ["juego de rol", "juegos de rol", "dnd", "rol"]):
        generos_detectados.add("Juegos de rol")
    elif any(k in norm for k in ["juego de mesa", "juegos de mesa", "boardgame"]):
        generos_detectados.add("Juegos de mesa")

    if any(k in norm for k in ["divulgacion", "ensayo", "pedraz", "marin", "sanchez montero", "educacion"]):
        generos_detectados.add("Divulgación")
        generos_detectados.add("Educación")

    # Mapeo de reglas para Temáticas
    if any(k in norm for k in ["espacio", "galaxia", "estrella", "nave", "marte", "dune", "fundacion"]):
        tematicas_detectadas.add("Espacio")

    if any(k in norm for k in ["distopia", "apocalipsis", "battle royale", "eternauta", "borderland"]):
        tematicas_detectadas.add("Distopía")

    if any(k in norm for k in ["politica", "imperio", "trono", "guerra", "gobierno"]):
        tematicas_detectadas.add("Política")

    if any(k in norm for k in ["historia", "historica", "edad media", "roma", "grecia"]):
        tematicas_detectadas.add("Historia")

    if any(k in norm for k in ["mitologia", "lovecraft", "cthulhu", "mitos", "dioses"]):
        tematicas_detectadas.add("Mitología")

    if any(k in norm for k in ["juegos", "juego", "ludica", "gamificacion", "partida"]):
        tematicas_detectadas.add("Juegos")

    if any(k in norm for k in ["aventura", "aventuras", "viaje", "mision"]):
        tematicas_detectadas.add("Aventuras")

    # Por defecto, toda obra de ficción literaria es Narrativa
    if not generos_detectados.intersection({"Divulgación", "Educación"}):
        tematicas_detectadas.add("Narrativa")
        if not generos_detectados.intersection({"Cómic", "Manga", "Juegos de rol", "Juegos de mesa"}):
            generos_detectados.add("Novela")

    # Filtrar estrictamente por los oficiales
    final_gens = [g for g in OFFICIAL_GENRES if g in generos_detectados]
    final_tems = [t for t in OFFICIAL_THEMES if t in tematicas_detectadas]

    return final_gens, final_tems