"""
Módulo multi-fuente para consultar datos bibliográficos oficiales por ISBN:
1. Open Library API (ediciones internacionales indexadas)
2. Red de librerías y distribución en España (Bookish / Red Española de Librerías)
3. Fallback de Wikipedia en español para sinopsis y contexto de la obra
"""

import urllib.request
import urllib.parse
import json
import re

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "es-ES,es;q=0.9"
}

def limpiar_isbn(isbn_str):
    if not isbn_str:
        return ""
    # Quitar etiquetas habituales como 'ISBN:', 'ISBN-13:', 'ISBN-10:', etc.
    s = str(isbn_str)
    s = re.sub(r"(?i)\bisbn(-?1[03])?\b", "", s)
    s = re.sub(r"[^0-9X]", "", s.upper())
    return s

def isbn10_a_isbn13(isbn10):
    """
    Convierte un ISBN-10 a su equivalente estándar ISBN-13 (prefijo 978).
    """
    clean = limpiar_isbn(isbn10)
    if len(clean) != 10:
        return clean
    core = "978" + clean[:9]
    # Cálculo del dígito de control EAN/ISBN-13
    checksum = (10 - (sum((1 if i % 2 == 0 else 3) * int(c) for i, c in enumerate(core)) % 10)) % 10
    return core + str(checksum)

def obtener_variantes_isbn(isbn_str):
    """
    Devuelve lista de ISBNs a probar ordenados por probabilidad de éxito
    (ISBN-13 primero, luego ISBN-10).
    """
    clean = limpiar_isbn(isbn_str)
    if not clean:
        return []
    if len(clean) == 10:
        return [isbn10_a_isbn13(clean), clean]
    return [clean]

def consultar_librerias_espana(isbn):
    """
    Consulta la red de librerías de España (Bookish / Librerías asociadas)
    mediante su buscador directo de ISBN y parsea los metadatos estructurados Schema.org (JSON-LD).
    """
    clean = limpiar_isbn(isbn)
    if not clean:
        return None

    search_url = f"https://www.bookish.org/buscar/page/1/nm/{clean}/"
    try:
        req = urllib.request.Request(search_url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=6) as resp:
            html = resp.read().decode("latin-1", errors="ignore")
            
            # Buscar el enlace exacto a la ficha del libro con ese ISBN
            m_link = re.search(rf'https://www\.bookish\.org/libro/[^"\'>]+/{clean}/(\d+)', html)
            if not m_link:
                # Intentar patrón relativo
                m_link = re.search(rf'/libro/[^"\'>]+/{clean}/(\d+)', html)

            if m_link:
                ficha_url = m_link.group(0)
                if not ficha_url.startswith("http"):
                    ficha_url = f"https://www.bookish.org{ficha_url}"

                f_req = urllib.request.Request(ficha_url, headers=HEADERS)
                with urllib.request.urlopen(f_req, timeout=6) as f_resp:
                    f_html = f_resp.read().decode("utf-8", errors="ignore")

                    # Extraer JSON-LD estructurado de Schema.org
                    book_data = None
                    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', f_html, re.S):
                        try:
                            parsed = json.loads(block)
                            if isinstance(parsed, dict) and parsed.get("@type") == "Book":
                                book_data = parsed
                                break
                        except Exception:
                            continue

                    if book_data:
                        titulo = book_data.get("name", "").strip()
                        
                        autor_raw = book_data.get("author")
                        autores = []
                        if isinstance(autor_raw, dict):
                            autores = [autor_raw.get("name")]
                        elif isinstance(autor_raw, list):
                            autores = [a.get("name") for a in autor_raw if isinstance(a, dict) and a.get("name")]
                        elif isinstance(autor_raw, str):
                            autores = [autor_raw]

                        editorial_raw = book_data.get("publisher")
                        editorial = editorial_raw.get("name") if isinstance(editorial_raw, dict) else str(editorial_raw or "")
                        editorial = editorial.strip()

                        # Extraer fecha / año
                        date_pub = book_data.get("datePublished", "")
                        m_y = re.search(r"\b(19\d\d|20\d\d)\b", str(date_pub))
                        anio = int(m_y.group(1)) if m_y else None

                        paginas = book_data.get("numberOfPages")
                        if paginas:
                            try:
                                paginas = int(paginas)
                            except Exception:
                                paginas = None

                        # Imágenes
                        images = book_data.get("image", [])
                        portada = images[0] if isinstance(images, list) and images else (images if isinstance(images, str) else "")

                        sinopsis = book_data.get("description", "").strip()

                        # Extraer saga/colección de la ficha técnica HTML si existe
                        m_saga = re.search(r'Colección\s*</[^>]+>\s*<[^>]+>\s*([^<]+)', f_html, re.I)
                        saga = m_saga.group(1).strip() if m_saga else ""

                        return {
                            "fuente": "Red de Librerías de España (Bookish / ISBN Oficial)",
                            "titulo": titulo,
                            "autor": [a for a in autores if a],
                            "editorial": editorial,
                            "anio_publicacion": anio,
                            "paginas": paginas,
                            "saga": saga,
                            "isbn": clean,
                            "portada": portada,
                            "sinopsis": sinopsis
                        }
    except Exception:
        pass

    return None

def consultar_wikipedia_es(titulo, autor=""):
    """Obtiene sinopsis y contexto en español desde Wikipedia."""
    if not titulo:
        return ""
    variantes = [f"{titulo} (novela)", f"{titulo} (manga)", f"{titulo} (cómic)", f"{titulo} (libro)", f"{titulo}"]
    for v in variantes:
        try:
            encoded = urllib.parse.quote(v.replace(" ", "_"))
            url = f"https://es.wikipedia.org/api/rest_v1/page/summary/{encoded}"
            req = urllib.request.Request(url, headers={"User-Agent": "BibliotecaVeJ/1.0 (biblioteca@asociacionvej.es)"})
            with urllib.request.urlopen(req, timeout=4) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode("utf-8"))
                    extract = data.get("extract", "").strip()
                    if extract and "puede referirse a" not in extract and "pueden referirse a" not in extract:
                        return extract
        except Exception:
            continue
    return ""

def consultar_open_library(isbn):
    isbn_clean = limpiar_isbn(isbn)
    if not isbn_clean:
        return None
    url = f"https://openlibrary.org/api/books?bibkeys=ISBN:{isbn_clean}&format=json&jscmd=data"
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=5) as response:
            if response.status == 200:
                raw = json.loads(response.read().decode("utf-8"))
                book = raw.get(f"ISBN:{isbn_clean}")
                if not book:
                    return None
                
                autores = [a.get("name") for a in book.get("authors", []) if a.get("name")]
                editoriales = [p.get("name") for p in book.get("publishers", []) if p.get("name")]
                anio_raw = book.get("publish_date", "")
                anio_match = re.search(r"\b(19\d\d|20\d\d)\b", str(anio_raw))
                anio = int(anio_match.group(1)) if anio_match else None
                paginas = book.get("number_of_pages")
                portada = book.get("cover", {}).get("large") or book.get("cover", {}).get("medium") or ""

                return {
                    "fuente": "OpenLibrary",
                    "titulo": book.get("title"),
                    "subtitulo": book.get("subtitle", ""),
                    "autor": autores,
                    "editorial": editoriales[0] if editoriales else "",
                    "anio_publicacion": anio,
                    "paginas": paginas,
                    "isbn": isbn_clean,
                    "portada": portada,
                    "sinopsis": ""
                }
    except Exception:
        pass
    return None

def buscar_datos_por_isbn(isbn, titulo_hint="", autor_hint=""):
    """
    Busca datos bibliográficos de forma escalonada e inteligente:
    1. Si es libro editado en España, consulta la red de librerías españolas (probando ISBN-13 e ISBN-10).
    2. Si no, consulta Open Library.
    3. Si falta sinopsis en español, enriquece con Wikipedia en español.
    """
    variantes = obtener_variantes_isbn(isbn)
    datos = None

    # 1. Probar la red de librerías de España (muy rica en libros editados en España)
    for v in variantes:
        datos = consultar_librerias_espana(v)
        if datos:
            break

    # 2. Si no ha respondido, consultar Open Library
    if not datos:
        for v in variantes:
            datos = consultar_open_library(v)
            if datos:
                break

    titulo = (datos.get("titulo") if datos else "") or titulo_hint
    autor = (datos.get("autor")[0] if datos and datos.get("autor") else "") or autor_hint

    # 3. Enriquecer sinopsis en español si falta
    if not (datos and datos.get("sinopsis")):
        sinopsis_es = consultar_wikipedia_es(titulo, autor)
        if sinopsis_es and datos:
            datos["sinopsis"] = sinopsis_es

    return datos

def buscar_isbns_por_titulo_autor(titulo, autor=""):
    """
    Busca posibles ISBNs consultando todostuslibros.com y Open Library.
    Prioriza ediciones en español de librerías de España.
    """
    if not titulo:
        return []

    isbns = []
    # 1. Búsqueda en todostuslibros.com (catálogo oficial de librerías de España)
    try:
        q = f"{titulo} {autor}".strip()
        url = f"https://www.todostuslibros.com/busquedas?keyword={urllib.parse.quote(q)}"
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=6) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
            # Buscar links tipo /libros/titulo_978-84-XXXXX-X
            links = re.findall(r"/libros/[^_\"]+_(\d{3}-\d+-\d+-\d+-\d+|\d{10,13})", html)
            for l in links:
                clean = limpiar_isbn(l)
                if clean and clean not in isbns:
                    isbns.append(clean)
    except Exception:
        pass

    # 2. Respaldo en Open Library Search API
    if len(isbns) < 3:
        try:
            q = f"{titulo} {autor}".strip()
            url = f"https://openlibrary.org/search.json?q={urllib.parse.quote(q)}&fields=title,isbn&limit=5"
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=6) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                for doc in data.get("docs", []):
                    for raw_isbn in doc.get("isbn", [])[:5]:
                        clean = limpiar_isbn(raw_isbn)
                        if clean and clean not in isbns:
                            isbns.append(clean)
        except Exception:
            pass

    return isbns

def buscar_datos_por_titulo_autor(titulo, autor=""):
    """
    Identifica una obra por título y autor buscando su ISBN y recuperando
    sus metadatos editoriales oficiales (portada, sinopsis, editorial, etc.).
    """
    candidatos_isbn = buscar_isbns_por_titulo_autor(titulo, autor)
    for isbn in candidatos_isbn[:4]:
        datos = buscar_datos_por_isbn(isbn, titulo_hint=titulo, autor_hint=autor)
        if datos and (datos.get("portada") or datos.get("sinopsis")):
            return datos

    # Si ningún ISBN devolvió portada/sinopsis pero tenemos Wikipedia:
    sinopsis_wiki = consultar_wikipedia_es(titulo, autor)
    if sinopsis_wiki:
        return {
            "fuente": "Wikipedia en español",
            "titulo": titulo,
            "autor": [autor] if autor else [],
            "editorial": "",
            "anio_publicacion": None,
            "paginas": None,
            "saga": "",
            "isbn": candidatos_isbn[0] if candidatos_isbn else "",
            "portada": "",
            "sinopsis": sinopsis_wiki
        }

    return None

if __name__ == "__main__":
    import sys
    test_isbn = sys.argv[1] if len(sys.argv) > 1 else "9788411403542"
    res = buscar_datos_por_isbn(test_isbn, "En la noche de los tiempos", "Gou Tanabe")
    print("Resultado:", json.dumps(res, indent=2, ensure_ascii=False))