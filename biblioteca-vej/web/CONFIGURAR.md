# Configurar enlaces del repositorio

En `web/app.js`, localiza la constante `repo` y, si quieres que los enlaces de colaboración apunten al repositorio exacto, sustituye la lectura de `meta[name="github-repository"]` por una cadena con `usuario/biblioteca-vej`, o añade esta etiqueta al `<head>` de `index.html`:

```html
<meta name="github-repository" content="USUARIO/biblioteca-vej">
```

El enlace del formulario de Issue usará entonces la plantilla `proponer-obra.yml`.
