# Portal (Vue 3)

Aplicación Vue del Hospital Ludovica: Vue 3.5 + Vite + Pinia + Bootstrap 5. API Flask en `../admin`.

```bash
npm install
npm run dev    # http://localhost:5173
```

Desde la raíz del repo: `./dev.sh` (API + portal) o `./dev.sh -a` (solo apps).

## Responsive — anchos de pantalla de Bootstrap

**Decisión del portal:** usamos los anchos de pantalla de **Bootstrap 5** (`sm` 576, `md` 768, `lg` 992, `xl` 1200), no los 767/1024 del enunciado como cortes propios. Los tres tamaños de la rúbrica se **prueban** (sin desborde horizontal en 390 / 768 / 1025); el layout se acomoda con `sm`/`lg`/`xl`.

Lo aclaramos porque el enunciado dice textual: *“si quiere utilizar las sugeridas por el framework que utilice, comuníquelo al ayudante”*.
