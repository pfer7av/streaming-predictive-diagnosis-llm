# Airflow con un intérprete aparte para las tareas del proyecto (ExternalPythonOperator):
# las dependencias de turbofan no se mezclan con las de Airflow.
FROM apache/airflow:2.10.4-python3.12
USER root
RUN python -m venv /opt/venv-turbofan && chown -R airflow: /opt/venv-turbofan && mkdir -p /lago && chown -R airflow:0 /lago
USER airflow
COPY arquitectura/requirements-stack.txt /tmp/req.txt
RUN /opt/venv-turbofan/bin/pip install --no-cache-dir -r /tmp/req.txt
COPY --chown=airflow:root src /opt/turbofan/src
COPY --chown=airflow:root conf /opt/turbofan/conf
ENV TURBOFAN_SRC=/opt/turbofan/src TURBOFAN_DATA_DIR=/data TURBOFAN_LAGO=/lago
