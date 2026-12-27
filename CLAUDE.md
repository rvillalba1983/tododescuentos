# Tododescuentos

Web estática en español (GitHub Pages, rama `main`): https://rvillalba1983.github.io/tododescuentos/
Muestra los 10 mejores descuentos entre 50 cosas vigiladas y una sección para la zona de Granada, para quien compra desde España.

- `datos/vigilados.json`: las 50 cosas (siempre 50), con categoría y utilidad de 1 a 5.
- `datos/candidatas.json`: ofertas comprobadas de la edición. Es lo único que cambia en cada actualización.
- `scripts/construir.py`: valida, puntúa y genera `index.html` con `scripts/plantilla.html`. No edites `index.html` a mano.
- Cada 3 días (3, 6, 9… 30 de cada mes) se actualiza siguiendo `ACTUALIZAR.md`. Si cambian los días, cambia también `DIAS` en el script.
