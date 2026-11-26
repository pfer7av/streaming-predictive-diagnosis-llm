# Diagnóstico predictivo en streaming con incertidumbre calibrada y LLM

Arquitectura en streaming con incertidumbre calibrada y modelos de lenguaje para el
diagnóstico predictivo oportuno en motores turbofan.

Trabajo de Investigación para el Grado de Bachiller en Ciencias con mención en Ingeniería
Mecatrónica, Facultad de Ingeniería Mecánica, Universidad Nacional de Ingeniería (Perú).
Autor: Pedro Santiago Fernández Ávila.

Conjunto de datos: N-CMAPSS (NASA, CC0), subconjunto DS02, procesado a 1 Hz nativo.

## Qué hace

1. **Canal de datos en streaming** — Apache Kafka y Spark Structured Streaming, con tablas
   Delta Lake (bronze, silver, gold) y latencia registrada por evento.
2. **Pronóstico de vida remanente** — potenciación del gradiente sobre las señales expresadas
   como residuo respecto del estado sano.
3. **Incertidumbre calibrada** — predicción conforme cruzada (CV+) por unidad de motor:
   intervalo al 90 %.
4. **Diagnóstico** — la decisión de aviso la escribe una plantilla; un modelo de lenguaje
   explica el componente probable a partir de los síntomas, con recuperación híbrida
   (BM25 + Qdrant) y citas verificadas. Se dispara solo al cruzar el umbral de aviso.

Ciclo de vida del modelo en MLflow y orquestación por lotes en Apache Airflow.

## Estructura

| Carpeta | Contenido |
|---|---|
| `src/turbofan/` | Biblioteca del proyecto: datos, modelo, calibración, flujo, agente, recuperación |
| `scripts/` | Experimentos de las cuatro fases y análisis complementarios |
| `arquitectura/` | Docker Compose, consumidor de streaming, productor, DAGs de Airflow, Streamlit |
| `conocimiento/` | Base de conocimiento del agente de diagnóstico |
| `conf/` | Configuración (`config.yaml`) |
| `reports/` | Salidas de los experimentos: **fuente de toda cifra del documento** |
| `herramientas/` | Ensamblado de resultados, auditoría y generación del documento |

## Puesta en marcha

```bash
make setup                     # entorno virtual e instalación
make explore                   # caracterización del conjunto
cd arquitectura
cp .env.example .env           # y completar GEMINI_API_KEY y DATA_SET
docker compose up -d kafka mlflow qdrant airflow streamlit
```

Los `.h5` no están en el repositorio y nunca deben entrar. La ruta se configura en
`conf/config.yaml` y en `arquitectura/.env`.
