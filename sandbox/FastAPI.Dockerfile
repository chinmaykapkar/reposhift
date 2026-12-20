FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
COPY fastapi.txt /opt/requirements.txt
RUN python -m pip install --disable-pip-version-check --only-binary=:all: --require-hashes --no-cache-dir -r /opt/requirements.txt
COPY observe.py /opt/observe.py
ENV REPOSHIFT_TARGET=fastapi
USER 65534:65534
ENTRYPOINT ["python", "-I", "-B", "/opt/observe.py"]
