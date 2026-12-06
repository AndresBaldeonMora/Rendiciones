# Rendiciones

**ES** · [EN](#english)

Revisión automática de rendiciones de gastos (reembolsos de empleados), visible en el navegador. Subes un Excel o CSV; un flujo de siete pasos (leer, limpiar, validar, reglas de política, decidir, registrar, exportar) procesa cada registro y lo deja aprobado, derivado a una persona o rechazado, con el motivo escrito. Lo dudoso espera en una cola de excepciones; al final sale un Excel de resultados y un registro de ejecución.

No es UiPath ni SAP Build Process Automation. Es un proyecto propio en Python que reproduce el mismo tipo de flujo (pasos, reglas, cola de excepciones, registro) para poder verlo y probarlo sin licencias. Los datos de ejemplo son inventados.

## Qué hace

- Lee `.csv` (coma o punto y coma) y `.xlsx`, hasta 2 000 filas y 2 MB. Columnas: `id, empleado, fecha, categoria, monto, comprobante` y, opcional, `autorizacion`. Acepta encabezados con tildes o mayúsculas.
- Limpia: recorta espacios, normaliza la categoría, el comprobante (mayúsculas) y la fecha (`aaaa-mm-dd` o `dd/mm/aaaa`), y entiende montos como `S/ 1 850,00`. Cada ajuste queda en el registro.
- Siete reglas, con umbrales editables en tres de ellas (plazo en días, tope por categoría, monto que exige autorización): `CAMPOS`, `FECHA`, `TOPE`, `DUP`, `COMPROBANTE`, `AUTORIZ`, `CATEG`. Cambiar un umbral y volver a ejecutar cambia el resultado: las reglas son datos.
- Cola de excepciones: aprobar, rechazar (la nota es obligatoria) o pedir información. Cada decisión queda en el registro con autor y hora.
- Ejecutar, pausar, paso a paso (una estación) y reiniciar; la pausa retoma donde quedó, sin repetir ni perder eventos.
- Descarga de resultados en `.xlsx` (hojas Resultados, Resumen y Registro) y del registro en `.csv`.
- Interfaz en español e inglés (`?lang=es|en`), claro y oscuro (`?theme=light|dark`).

## Cómo ejecutarlo

```
python -m venv .venv
.venv\Scripts\pip install -e ".[dev]"
.venv\Scripts\python -m rendiciones serve
```

Abrir <http://127.0.0.1:8000/>. Con Docker: `docker build -t rendiciones . && docker run -p 8000:8000 -v rendiciones-data:/data rendiciones`.

Sin servidor también se puede ver: la carpeta `src/rendiciones/web` es estática. Si no encuentra la API, la página lo dice (“Modo demostración”) y simula el flujo en el navegador con los mismos datos de ejemplo; en ese modo solo lee CSV. Con `?demo=1` fuerza ese modo.

Por línea de comandos, sin navegador:

```
.venv\Scripts\python -m rendiciones run data\rendiciones_ejemplo.csv --out salida
```

Variables de entorno: `RENDICIONES_DB` (ruta de la base SQLite, por defecto `data/rendiciones.db`), `RENDICIONES_PACE` (segundos entre eventos; por defecto se ajusta para que una ejecución dure unos 14 s como máximo), `RENDICIONES_TODAY` (fecha fija `aaaa-mm-dd`, para pruebas).

## API

| Método y ruta | Qué hace |
|---|---|
| `GET /api/samples` | Crea una ejecución con las 40 rendiciones de ejemplo (`/api/samples/rendiciones_ejemplo.csv` es el archivo) |
| `POST /api/runs` | Crea una ejecución desde un archivo (`multipart`, campo `file`) |
| `GET /api/runs/{id}/events` | Eventos del flujo en vivo (Server-Sent Events); termina con `{"done":true}`. `step=1` avanza solo una estación; `start=n` retoma desde el evento n |
| `GET /api/runs/{id}` | Resumen y registros con estado y motivos |
| `POST /api/runs/{id}/reset` | Reinicia la ejecución (vuelve a leer los umbrales vigentes) |
| `POST /api/runs/{id}/records/{rid}/decision` | `{"action":"approve\|reject\|ask","note":"..."}` |
| `GET /api/rules`, `PUT /api/rules/{code}`, `DELETE /api/rules` | Reglas y umbrales (por sesión) |
| `GET /api/runs/{id}/export.xlsx`, `/log.csv` | Descargas |

Los errores devuelven `{"code","message",...}` (`missing_columns` con la lista de columnas, `too_many_rows`, `bad_type`, `note_required`, `not_pending`...). Los textos aceptan `?lang=es|en`.

## Cómo está hecho

Python, FastAPI, openpyxl, SQLite, Docker y GitHub Actions; la interfaz es HTML, CSS y JavaScript sin compilar ni librerías. El plan de eventos sale de funciones puras (`rules.py`, `engine.py`); `service.py` los emite con el ritmo pedido y guarda el avance (cursor y registro) en SQLite, de modo que una pausa o una reconexión retoman sin duplicar. Cada visitante tiene sus propios umbrales (cookie de sesión) y las ejecuciones se borran a las 24 h.

| Este proyecto | UiPath | SAP Build Process Automation |
|---|---|---|
| Paso | Actividad | Paso / actividad |
| Flujo | Workflow | Proceso |
| Regla | Regla de negocio | Decisión |
| Cola de excepciones | Cola de Orchestrator / Action Center | Formulario de aprobación |
| Registro | Log | Registro de procesos |

## Calidad

Verificado: 53 pruebas (98 % de cobertura) sobre reglas, lectura de archivos, flujo completo por la API, pausa y reanudación, decisiones, exportaciones y limpieza por antigüedad; `ruff`, `bandit` y `gitleaks` sin hallazgos; en navegador real (Chromium) el recorrido completo (cargar, ejecutar, pausar, paso a paso, decidir, cambiar un umbral, descargar el Excel y el log, errores de archivo), seis pantallas en claro y oscuro a 1280 y 390 px sin desborde ni errores de consola; el modo demostración da los mismos estados y motivos que la API sobre las 40 filas; 2 000 filas procesadas en unos 7 s; imagen Docker construida y respondiendo como usuario no root.

No verificado: CI en GitHub (no está subido); lector de pantalla; despliegue público con varios usuarios a la vez.

## Límites

- No lee fotos ni PDF de comprobantes ni los verifica ante SUNAT. Solo comprueba el formato de la serie y el número.
- No hay inicio de sesión: la decisión se anota como `revisor.demo`. Las ejecuciones y umbrales se separan por cookie de sesión, no por usuario.
- Cada fila se compara con el tope como un solo día o una sola noche; no hay columna de cantidad de días. Los duplicados se buscan solo dentro del archivo.
- En montos, la coma es decimal (`96,50`); `1,850` se lee como 1,85.
- Los datos de ejemplo son inventados. No mido ahorro de tiempo ni precisión.

## Licencia

MIT.

---

## English

Automatic review of expense claims (employee reimbursements), visible in the browser. Upload an Excel or CSV file; a seven-step flow (read, clean, validate, policy rules, decide, record, export) takes each record and leaves it approved, diverted to a person or rejected, with the reason written down. Doubtful cases wait in an exception queue; at the end you get a results workbook and an execution log.

It is **not** UiPath or SAP Build Process Automation: it is a personal Python project that reproduces the same kind of flow (steps, rules, exception queue, log) so it can be seen and tried without licences. The sample data is invented.

**What it does:** reads `.csv` and `.xlsx` (up to 2,000 rows, 2 MB); cleans and normalises fields (every adjustment is logged); applies seven rules, three with editable thresholds (change one and run again: the result changes); exception queue with approve, reject (note required) and ask for information, each logged with author and time; run, pause, step and reset, where a pause resumes without repeating or losing events; `.xlsx` and `.csv` downloads; Spanish and English UI, light and dark.

**Run:**

```
python -m venv .venv
.venv\Scripts\pip install -e ".[dev]"
.venv\Scripts\python -m rendiciones serve
```

Open <http://127.0.0.1:8000/>. Docker: `docker build -t rendiciones . && docker run -p 8000:8000 -v rendiciones-data:/data rendiciones`. The `src/rendiciones/web` folder also works as a static site: without the API it says so ("Demo mode") and simulates the flow in the browser (CSV only). Command line: `python -m rendiciones run data\rendiciones_ejemplo.csv --out salida`. API reference: see the table above.

**Verified:** 53 tests (98 % coverage); `ruff`, `bandit`, `gitleaks` clean; full real-browser walkthrough (load, run, pause, step, decide, change a threshold, download workbook and log, file errors) across six screens in light/dark at 1280 and 390 px with no horizontal overflow or console errors; demo mode yields the same statuses and reasons as the API on the 40 sample rows; 2,000 rows processed in about 7 s; Docker image built and answering as a non-root user. **Not verified:** CI on GitHub (not pushed); screen reader; public deployment with many simultaneous users.

**Limits:** no receipt photos or PDFs, no SUNAT lookup (format check only); no login (decisions are logged as `revisor.demo`; runs and thresholds are separated by session cookie); each row is compared to the cap as a single day or night; duplicates are searched within the file only; decimal comma in amounts; invented sample data; no time-saving or accuracy figures.
