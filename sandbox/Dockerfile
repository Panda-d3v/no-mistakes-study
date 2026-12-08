FROM python:3.12.9-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/work \
    XDG_CACHE_HOME=/work/.cache OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
WORKDIR /opt/study
COPY requirements.lock /opt/study/requirements.lock
RUN python -m pip install --no-cache-dir --require-hashes -r requirements.lock
COPY sandbox/worker.py /opt/study/worker.py
COPY sandbox/patch_evalplus.py /opt/study/patch_evalplus.py
RUN NO_MISTAKES_PATCH_BUILD=1 python /opt/study/patch_evalplus.py
USER 65534:65534
WORKDIR /work
ENTRYPOINT ["python", "/opt/study/worker.py"]
