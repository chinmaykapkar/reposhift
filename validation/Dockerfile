FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_CACHE_DIR=1
COPY requirements.txt reference.txt candidate.txt /opt/
RUN python -m pip install --only-binary=:all: --require-hashes -r /opt/requirements.txt
RUN python -m pip install --no-deps --only-binary=:all: --require-hashes -t /opt/reference -r /opt/reference.txt && \
    python -m pip install --no-deps --only-binary=:all: --require-hashes -t /opt/candidate -r /opt/candidate.txt
COPY *.whl /opt/
RUN python -m pip install --no-index --no-deps /opt/*.whl && \
    PYTHONPATH=/opt/reference python -m pip check && PYTHONPATH=/opt/candidate python -m pip check
COPY *.py /opt/
ENV PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 HOME=/tmp
USER 65534:65534
WORKDIR /tmp
ENTRYPOINT ["python","/opt/measure.py"]
