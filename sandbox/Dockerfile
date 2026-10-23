FROM python:3.12.9-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/work \
    XDG_CACHE_HOME=/work/.cache OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
WORKDIR /opt/study
COPY requirements.lock /opt/study/requirements.lock
RUN python -m pip install --no-cache-dir --require-hashes -r requirements.lock
COPY sandbox/worker.py /opt/study/worker.py
USER 65534:65534
WORKDIR /work
ENTRYPOINT ["python", "/opt/study/worker.py"]
