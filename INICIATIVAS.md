# 🚀 Próximas Iniciativas y Roadmap - Biblioteca VeJ

Este documento recoge la visión estratégica y las iniciativas culturales y lúdicas planificadas para expandir la Biblioteca VeJ de la asociación *Valores en Juego*.

---

## 🎯 Visión General

La Biblioteca VeJ nació como un catálogo bibliográfico de literatura fantástica, ciencia ficción, cómic y rol. La visión de futuro es convertirla en un **centro de dinamización cultural y de ocio alternativo para los socios**, articulado en torno a 4 pilares:

```
                  ┌────────────────────────────────────────┐
                  │          BIBLIOTECA VeJ                │
                  │   Centro Cultural y Lúdico de Socios   │
                  └──────────────────┬─────────────────────┘
                                     │
         ┌───────────────────────────┼───────────────────────────┐
         ▼                           ▼                           ▼
  [ 🎲 Ludoteca ]            [ 📖 Club de Lectura ]      [ 🎬 Cineclub / Videoclub ]
  Préstamo y juego           Debates literarios y        Proyecciones y fondo
  en sala de mesa/rol        votaciones de lecturas      audiovisual físico
```

---

## 🎲 1. Ludoteca VeJ (Juegos de Mesa y Rol)

### Objetivo
Integrar el fondo de juegos de mesa, manuales de rol y material lúdico de la asociación bajo el mismo sistema de catálogo y préstamos.

### Líneas de actuación
- **Modelo de catálogo unificado:** Crear la colección `ludoteca/` (código `LUD-XXXX`) con campos específicos: número de jugadores (mín-máx), duración estimada, edad recomendada, complejidad (peso BGG) y diseñador.
- **Doble modalidad de uso:**
  - *Juego en sede/asociación:* Uso libre durante las quedadas y eventos.
  - *Préstamo a domicilio:* Mismo circuito de reservas con `prestamos.yml` pero con plazos más cortos (ej. 7 o 15 días).
- **Control de componentes:** Ficha de inventario de piezas y estado físico tras cada devolución.

---

## 📖 2. Club de Lectura VeJ

### Objetivo
Fomentar la lectura compartida entre socios mediante ciclos temáticos, debates presenciales/online y votación comunitaria.

### Líneas de actuación
- **Lectura del mes / bimestre:** Selección de una obra del catálogo o propuesta destacada para lectura simultánea.
- **Integración con las Propuestas:** La asamblea o los socios pueden votar qué propuesta `Aceptada` pasa a ser la siguiente lectura oficial.
- **Fichas de tertulia y guía de debate:** Documentos breves con preguntas guía, contexto del autor y temas a tratar.
- **Canal de debate en Discord/WordPress:** Foro cerrado para comentar sin spoilers antes de la sesión presencial.

---

## 🎬 3. Cineclub y Videoclub Físico

### Objetivo
Recuperar la experiencia comunitaria del cine de género (fantasía, sci-fi, animación, terror de culto) mediante proyecciones comentadas y un fondo físico de películas en Blu-ray / DVD.

### Líneas de actuación
- **Ciclos temáticos de proyecciones:** Tardes de cine vinculadas a libros leídos (ej. *Ciclo Dune*, adaptaciones de Philip K. Dick, cine de animación de Studio Ghibli).
- **Fondo de Videoclub físico (`cine/CIN-XXXX`):**
  - Donación y adquisición de ediciones especiales en Blu-ray/DVD.
  - Préstamo de películas a socios bajo el mismo sistema de alias que los libros.
- **Cinefórum:** Breve presentación antes de la película y debate posterior con votación de la obra.

---

## 🛠️ Roadmap Técnico e Integración

| Fase | Iniciativa | Estado | Descripción técnica |
|---|---|---|---|
| **Fase 1** | **Biblioteca Digital y Circulación** | ✅ En marcha | Catálogo estático, GitHub Pages, ISBN multi-fuente, flujo de préstamos/devoluciones con alias. |
| **Fase 2** | **Integración WordPress** | ⏳ Próxima | Sustituir simulación emergente por llamadas REST API autenticadas con sesión real de socio. |
| **Fase 3** | **Club de Lectura** | 💡 Planificada | Sección web "Lectura activa", fechas de quedadas y guía de lectura descargable. |
| **Fase 4** | **Pestaña Ludoteca** | 💡 Planificada | Pestaña propia en la web con filtros por número de jugadores, duración y mecánicas. |
| **Fase 5** | **Cineclub / Videoclub** | 💡 Planificada | Inventario audiovisual y calendario de proyecciones en la sede. |