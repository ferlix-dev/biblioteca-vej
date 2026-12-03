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
5. En `web/index.html`, cambia `USUARIO/biblioteca-vej` por el propietario y nombre reales del repositorio para activar los enlaces directos de colaboración.
6. Para probar localmente:

   ```bash
   python -m pip install -r requirements.txt
   python scripts/generar_web.py
   ```

   Abre `web/index.html` en el navegador.

## Cómo colaborar

### Opción A: formulario (recomendada para cualquier socio)

En la pestaña **Issues** del repositorio, selecciona **Nueva propuesta de adquisición** y completa el formulario. Un responsable revisará la propuesta y, si se acepta, creará su ficha en `propuestas/`.

### Opción B: edición Markdown

Copia `plantillas/propuesta.md`, rellena los campos, guarda el archivo como `propuestas/PROP-XXXX.md` y abre un Pull Request.

Los socios pueden proponer correcciones mediante Issues o Pull Requests. Las modificaciones solo se publican tras su revisión y fusión en `main`.

## Privacidad de los préstamos

La web muestra únicamente un alias no identificativo (por ejemplo, `Socio 04`) y las fechas del préstamo. **No introduzcas nombres reales, correos, teléfonos, direcciones ni información sensible** en `prestamos/prestamos.yml`.

Los alias deben asignarse internamente y no deben poder deducirse públicamente. Si la asociación necesita conservar la correspondencia entre alias y personas, esa relación debe guardarse fuera de este repositorio público, en un sistema privado.

## Importante: primera versión

Los registros incluidos son una carga inicial de 27 propuestas. El catálogo bibliográfico y los ejemplares comienzan vacíos: una propuesta no equivale a una adquisición. Añade las fichas y copias físicas reales cuando se incorporen obras a la biblioteca.
