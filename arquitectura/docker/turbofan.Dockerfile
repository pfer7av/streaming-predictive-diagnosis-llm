# Imagen de la arquitectura: productor, consumidor Spark, experimento y Streamlit.
FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends openjdk-17-jre-headless procps \
    && rm -rf /var/lib/apt/lists/*
ENV JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 \
    PYTHONUNBUFFERED=1 TURBOFAN_SRC=/app/src TURBOFAN_DATA_DIR=/data TURBOFAN_LAGO=/lago
WORKDIR /app
COPY arquitectura/requirements-stack.txt /tmp/req.txt
RUN pip install --no-cache-dir -r /tmp/req.txt pyspark==3.5.3 streamlit==1.40.2 matplotlib==3.9.3
COPY src /app/src
COPY conf /app/conf
COPY conocimiento /app/conocimiento
COPY scripts /app/scripts
COPY arquitectura /app/arquitectura
# /home/turbofan/.ivy2 debe existir en la imagen con el dueño correcto: el volumen «ivy» que
# se monta ahí hereda ese dueño al crearse; si no existe, nace de root y Spark no puede escribir.
RUN useradd -u 50000 -g 0 -m turbofan && mkdir -p /lago /app/reports /home/turbofan/.ivy2 \
    && chown -R 50000:0 /lago /app /home/turbofan
USER 50000
