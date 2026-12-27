# Tododescuentos

Web estática en español (GitHub Pages, rama `main`): https://rvillalba1983.github.io/tododescuentos/
Muestra los 25 mejores descuentos entre 200 cosas vigiladas y una sección para la zona de Granada, para quien compra desde España.

- `datos/vigilados.json`: las 200 cosas (siempre 200), con categoría y utilidad de 1 a 5. Las que llevan `buscar` las revisa el script: categorías de soydechollos.com/precios, expresiones para incluir y excluir por nombre, y precio mínimo. Las demás las repasa Claude.
- `datos/manuales.json`: suscripciones, servicios y Granada. Lo repasa Claude cada domingo siguiendo `ACTUALIZAR.md`.
- `datos/automaticas.json`: lo escribe `scripts/recoger.py` (productos, juegos y comprobación de las suscripciones). No lo edites a mano.
- `scripts/construir.py`: une las dos, puntúa y genera `index.html` con `scripts/plantilla.html`. No edites `index.html` a mano.
- `.github/workflows/actualizar.yml` recoge, genera y publica los días 3, 6, 9… 30, y también al subir cambios de datos o scripts a `main`. Si cambian los días, cambia también `DIAS` en `construir.py`.
- Fuentes que bloquean a los scripts: Groupon, HBO Max, NordVPN, Canva y Chollero. Disney+ lo prohíbe en su robots.txt. No las añadas a `recoger.py`.
