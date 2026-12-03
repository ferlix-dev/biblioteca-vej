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

### 1. Ciclo de vida y transición a catálogo
- [ ] **Paso de Propuesta a Adquisición:** Flujo guiado o automatizado para que, al marcar una propuesta como `adquirida`, se genere automáticamente su ficha bibliográfica oficial (`catalogo/BIB-XXXX.md`) y su primer ejemplar físico (`ejemplares/EJ-XXXX.md`).
- [ ] **Gestión de estados desde la Web:** Añadir en la interfaz web botones o enlaces rápidos de administración (que abran una acción o Issue preconfigurado en GitHub) para cambiar el estado de las propuestas (`pendiente` → `en_revisión` → `adquirida` / `rechazada`).
- [ ] **Registro de motivos de descarte:** Poder registrar por qué se rechaza una propuesta (descatalogado, fuera de temática, etc.) y que quede visible con transparencia.

### 2. Fichas navegables y experiencia de usuario
- [ ] **Vista de detalle por obra (Deep Linking):** Que cada ficha y propuesta tenga su propia URL o modal interactivo (ej. `#obra/BIB-0001` o `#propuesta/PROP-0015`) para poder compartir enlaces directos por WhatsApp o redes.
- [ ] **Ficha técnica expandida:** Mostrar portada (si existe imagen adjunta), sinopsis, saga completa, orden de lectura y disponibilidad en tiempo real.
- [ ] **Navegación cruzada:** Poder hacer clic en un autor o en una saga para ver inmediatamente todos los libros relacionados disponibles en la biblioteca.

### 3. Carga y exportación masiva
- [x] **Exportación a Excel:** Descarga completa en `.xlsx` (3 pestañas) y por sección respetando filtros activos.
- [x] **Carga por archivo Excel / CSV:** Posibilidad de adjuntar un archivo `.xlsx` o `.csv` en el Issue para procesar decenas de propuestas en bloque.

### 4. Participación de los socios (Comunidad)
- [ ] **Votación de propuestas ("Quiero leerlo"):** Sistema de votos o reacciones para que los socios apoyen las propuestas existentes, generando un ranking de las obras más demandadas para orientar las compras de la asociación.
- [ ] **Sugerencias y comentarios:** Enlace directo desde cada ficha a un hilo de discusión en GitHub para dejar reseñas o comentarios de lectura.

### 5. Gestión física y operativa de préstamos
- [ ] **Sistema de reserva / Lista de espera:** Permitir que un socio solicite un ejemplar que ya está prestado mediante un alias público.
- [ ] **Generador de etiquetas con QR:** Script o vista web para imprimir etiquetas con código QR para pegar en el lomo de los libros físicos (`EJ-XXXX`), enlazando directamente a su ficha digital.
- [ ] **Control de plazos de préstamo:** Alertas visuales en la web para ejemplares que lleven más de N días prestados.

### 6. Enriquecimiento de datos
- [ ] **Autocompletado por ISBN:** Conectar un script con APIs abiertas (como *Open Library* o *Google Books*) para que, al meter un ISBN, se rellenen solos la portada, número de páginas, editorial y año de publicación.
- [ ] **Panel de estadísticas comunitarias:** Gráficos sencillos en la web con los géneros más leídos, autores con más presencia y volumen de lecturas acumulado.