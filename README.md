# Biblioteca VeJ

Primera versión del repositorio y catálogo web de la biblioteca de la asociación Valores en Juego.

## Decisiones de diseño

- **Web pública:** el catálogo y las propuestas aceptadas/publicables se muestran en GitHub Pages.
- **Préstamos con alias:** la web muestra el alias público del prestatario (por ejemplo, `Socio 04`), nunca nombres reales, teléfonos, correos ni otros datos personales.
- **Propuestas por dos vías:** los socios pueden abrir una propuesta mediante GitHub Issues o crear/editar un archivo Markdown y enviar un Pull Request.
- **Fuente única de datos:** los archivos de `catalogo/`, `ejemplares/`, `propuestas/` y `prestamos/` alimentan la web. No se mantiene el catálogo manualmente en HTML.

## Estructura

```text
catalogo/       Fichas bibliográficas de ediciones
ejemplares/     Copias físicas individuales
propuestas/     Obras sugeridas por los socios
prestamos/      Préstamos activos e históricos (solo alias públicos)
clasificacion/  Vocabularios controlados
plantillas/     Plantillas para nuevas fichas
scripts/        Generador de la web estática
web/            Resultado HTML/CSS/JavaScript
.github/        Formularios de Issues y publicación automática
```

## Modelo de datos

Se distinguen tres niveles:

1. **Obra:** creación intelectual (por ejemplo, una novela).
2. **Registro bibliográfico (`BIB`):** una edición concreta de esa obra.
3. **Ejemplar (`EJ`):** cada copia física disponible para préstamo.

Las propuestas (`PROP`) se registran individualmente. Si una obra forma parte de una saga, se relaciona mediante `saga`, `volumen` y `numero_orden`; no se agrupan varios libros en una única propuesta.

## Empezar

1. Crea un repositorio en GitHub llamado `biblioteca-vej`.
2. Sube el contenido de esta carpeta a la rama `main`.
3. En GitHub, entra en **Settings → Pages** y selecciona **GitHub Actions** como fuente.
4. El workflow `.github/workflows/publicar.yml` generará y publicará la web cuando haya cambios en `main`.
5. Los enlaces de colaboración en `web/index.html` están configurados para `ferlix-dev/biblioteca-vej`.
6. Para probar localmente:

   ```bash
   python -m pip install -r requirements.txt
   python scripts/generar_web.py
   ```

   Abre `web/index.html` en el navegador.

## Cómo colaborar

### Opción A: formulario (recomendada para cualquier socio)

En la pestaña **Issues** del repositorio, selecciona **Nueva propuesta de adquisición** y completa el formulario. Puedes sugerir una o varias obras por líneas (o arrastrar un archivo `.xlsx`/`.csv`). El sistema automatizado comprobará que no existan duplicados, normalizará las categorías e incorporará las fichas automáticamente.

### Opción B: edición Markdown

Copia `plantillas/propuesta.md`, rellena los campos, guarda el archivo como `propuestas/PROP-XXXX.md` y abre un Pull Request.

Los socios pueden proponer correcciones mediante Issues o Pull Requests. Las modificaciones solo se publican tras su revisión y fusión en `main`.

## Privacidad de los préstamos

La web muestra únicamente un alias no identificativo (por ejemplo, `Socio 04`) y las fechas del préstamo. **No introduzcas nombres reales, correos, teléfonos, direcciones ni información sensible** en `prestamos/prestamos.yml`.

Los alias deben asignarse internamente y no deben poder deducirse públicamente. Si la asociación necesita conservar la correspondencia entre alias y personas, esa relación debe guardarse fuera de este repositorio público, en un sistema privado.

## Hoja de ruta (TO-DO)

### 1. Integración en WordPress y arquitectura desacoplada
- [x] **Simulación de interfaz y permisos por rol:** Barra superior interactiva con adaptación en tiempo real según el rol (`Socio` con acceso lector, `Moderador` con gestión de estados/adquisiciones y `Admin` con acceso total).
- [x] **Formularios emergentes contextuales:** Modales integrados para operaciones clave:
  - Formulario de propuesta de obra con campos homologados.
  - Formulario de solicitud de préstamo (desplegando ejemplares disponibles).
  - Formulario de devolución (desplegando ejemplares prestados).
  - Formulario de cambio de estado y asignación de prioridad (`alta`, `media`, `baja`).
  - Formulario de adquisición a catálogo con autocompletado por ISBN.
  - Formulario de solicitud de baja con registro de motivo.
- [ ] **Embebido en producción:** Inyectar el catálogo en una página de WordPress cargando `style.css`, `datos.js` y `app.js` servidos directamente desde GitHub Pages.
- [ ] **Conector API WordPress ↔ GitHub (PHP):** Endpoint seguro en WordPress que use un Personal Access Token (PAT) privado para crear Issues y disparar workflows de fondo sin que los socios requieran cuenta en GitHub.
- [ ] **Identificación contextual del socio:** Aprovechar la sesión activa de WordPress (`wp_get_current_user()`) para registrar automáticamente el alias del socio autenticado.

### 2. Revisión de formato, diseño y maquetación de página
- [x] **Identidad visual editorial:** Logotipo oficial de *Valorín*, tipografía de corte literario (*EB Garamond*), portadas oficiales y paleta de colores corporativa.
- [x] **Componentes modales y overlays responsive:** Ventanas modales ligeras con cierre por teclado (`Esc`), clic exterior y adaptación completa a pantallas táctiles y móviles.
- [ ] **Ajuste fino dentro del tema WordPress:** Validación final de márgenes y contenedor al embeber dentro del theme activo de la web de la asociación.

### 3. Ciclo de vida y transición a catálogo
- [x] **Paso de Propuesta a Adquisición:** Script `scripts/adquirir_propuesta.py` con validación estricta de consistencia (solo propuestas en estado `aceptada` pueden ser incorporadas al catálogo, generando automáticamente `BIB-XXXX.md` y `EJ-XXXX.md`).
- [x] **Gestión de estados y escala de prioridades:** Sistema de cambio de estado (`pendiente` → `en_revision` → `aceptada` / `aplazada` / `rechazada`) con asignación obligatoria de prioridad de compra (`🔥 Alta`, `⚡ Media`, `⏳ Baja`).
- [x] **Automatización por GitHub Actions:** Workflow `.github/workflows/procesar-operaciones.yml` y procesador `scripts/procesar_operaciones.py` para tramitar de forma desatendida préstamos, devoluciones, estados y adquisiciones.
- [ ] **Flujo de bajas y descatalogados:** Tramitación automatizada de la baja lógica (`retirada`, `perdida`, `descatalogada`) conservando la trazabilidad de los identificadores históricos.

### 4. Fichas navegables y experiencia de usuario
- [x] **Vista de detalle por obra (Deep Linking):** Cada ficha y propuesta cuenta con su propio identificador en la URL (ej. `#obra/BIB-0001` o `#propuesta/PROP-0001`) con botón para copiar enlace directo para compartir por WhatsApp o redes.
- [x] **Ficha técnica expandida y múltiples ejemplares:** Desglose completo de metadatos, sinopsis editorial, saga y visualización en tiempo real de los $N$ ejemplares físicos vinculados a cada obra (`EJ-XXXX`) con su ubicación y disponibilidad.
- [x] **Detección y descarte inteligente de duplicados:** Comprobación automática por título normalizado y similitud contra propuestas y catálogo antes de registrar nuevas sugerencias.
- [ ] **Navegación cruzada:** Filtro instantáneo al hacer clic en el nombre de un autor o en una saga para ver todas sus obras en la biblioteca.

### 5. Carga y exportación masiva
- [x] **Exportación a Excel:** Descarga completa en `.xlsx` (3 pestañas) y por sección respetando filtros activos.
- [x] **Carga por archivo Excel / CSV:** Posibilidad de adjuntar un archivo `.xlsx` o `.csv` en el Issue para procesar decenas de propuestas en bloque.

### 6. Participación de los socios y dinamización (Iniciativas)
- [x] **Roadmap de Próximas Iniciativas:** Pestaña web `🚀 Próximas iniciativas` y documento `INICIATIVAS.md` con las líneas maestras de **Ludoteca**, **Club de Lectura** y **Cineclub / Videoclub**.
- [ ] **Votación de propuestas ("Quiero leerlo"):** Sistema de votos o reacciones para que los socios apoyen las propuestas existentes, orientando las adquisiciones de la junta.
- [ ] **Sugerencias y comentarios:** Enlace directo desde cada ficha a un hilo de debate o club de lectura.

### 7. Gestión física y operativa de préstamos
- [x] **Historial y control de préstamos:** Registro correlativo de préstamos (`PRE-XXXX`) en `prestamos/prestamos.yml`, actualización de estado de ejemplares y trazabilidad mediante alias públicos de socio.
- [ ] **Sistema de reserva / Lista de espera:** Permitir que un socio reserve un ejemplar actualmente prestado.
- [ ] **Generador de etiquetas con QR:** Script o vista para imprimir etiquetas con código QR para pegar en el lomo de los libros (`EJ-XXXX`).
- [ ] **Control de plazos de préstamo:** Alertas visuales en la web para ejemplares que superen el periodo máximo acordado.

### 8. Enriquecimiento de datos
- [x] **Autocompletado y enriquecimiento por ISBN:** Módulo `scripts/enriquecer_isbn.py` con soporte automático para ISBN-10 e ISBN-13, obtención de sinopsis editorial oficial, portadas en alta resolución, editorial, páginas y año mediante la Red de Librerías de España, Open Library y Wikipedia en español.
- [ ] **Panel de estadísticas comunitarias:** Gráficos en la web con los géneros más leídos, autores con más presencia y volumen de préstamos.