# Arquitectura completa — cómo levantarla

Kafka (bus) → Spark Structured Streaming (procesamiento) → Delta Lake (bronze / silver /
gold / observabilidad) → MLflow (modelo activo) · Airflow (lotes, reentrenamiento,
recalibración) · Streamlit (demostración). Todo en Docker Compose.

## Requisitos

- Docker Desktop con el motor WSL 2, al menos **6 GB de memoria** asignados
  (Settings → Resources).
- La carpeta `Tesis\data_set` con `N-CMAPSS_DS02-006.h5` descargado en el disco: si
  OneDrive lo tiene «solo en la nube», clic derecho → *Mantener siempre en este dispositivo*.
- Conexión a internet la primera vez (descarga imágenes y el conector Kafka de Spark).

## Pasos (PowerShell, desde `Tesis\turbofan-stream\arquitectura`)

```powershell
cd "$env:USERPROFILE\OneDrive\Documentos\Tesis\turbofan-stream\arquitectura"
copy .env.example .env                       # opcional: pon tu GEMINI_API_KEY ahí
docker compose build                         # 5–10 min la primera vez
docker compose up -d kafka mlflow            # bus y registro de modelos
docker compose run --rm experimento --ciclos 3 --periodos 2   # prueba corta, ~2 min
docker compose run --rm experimento          # experimento completo, ~15 min
```

`experimento` entrena el modelo y lo registra en MLflow si no hay uno activo, y luego
corre las cuatro configuraciones (continuo, lotes de 1, 5 y 20 s) sobre los mismos
707 277 eventos. Deja los resultados en `turbofan-stream\reports\arquitectura\`:
`03_latencia.csv` y `03_resumen_latencia.json`, con el mismo formato que el prototipo.

Después, para ver el sistema:

```powershell
docker compose up -d streamlit airflow
```

| Servicio | Dirección | Qué mirar |
|---|---|---|
| Streamlit | http://localhost:8501 | estado por unidad, intervalo, latencias, consulta al agente |
| MLflow | http://localhost:5000 | modelo `turbofan-rul-cqr`, alias `activo` |
| Airflow | http://localhost:8090 | DAGs `carga_inicial`, `reentrenamiento`, `recalibracion`, `lote_periodico` |

Usuario de Airflow: `admin`. La contraseña la imprime el contenedor:
`docker compose logs airflow | Select-String password`.

Orden sugerido en Airflow: `carga_inicial` → `reentrenamiento` → `recalibracion`.
`lote_periodico` corre cada hora sobre los eventos que llegaron al lago.

## Si algo falla

Copia la salida completa del comando que falló. Las causas más probables:

- **Memoria**: Spark y Airflow juntos piden ~4 GB. Sube la memoria de Docker Desktop.
- **No encuentra el .h5**: revisa `DATA_SET` en `.env`.
- **Primer arranque de Spark lento**: descarga el conector de Kafka a un volumen; las
  siguientes corridas no.

Para apagar: `docker compose down` (conserva el lago y MLflow). Para borrar todo:
`docker compose down -v`.

## Qué es igual y qué cambia respecto del prototipo

El cómputo es el mismo código (`src/turbofan`): mismas 74 características calculadas
incrementalmente, mismo modelo, misma corrección conforme. Lo que cambia es el
transporte (Kafka en lugar de una cola en memoria), el motor (Spark en lugar de un
bucle de Python), la persistencia de cada evento en Delta y la carga del modelo
desde MLflow. Por eso la latencia medida aquí incluye costos que el prototipo no
pagaba, y es la que corresponde a la arquitectura diseñada.
