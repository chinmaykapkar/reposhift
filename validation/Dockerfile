FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_CACHE_DIR=1
COPY requirements.txt reference.txt candidate.txt /opt/
RUN python -m pip install --only-binary=:all: --require-hashes -r /opt/requirements.txt
RUN python -m pip install --no-deps --only-binary=:all: --require-hashes -t /opt/reference -r /opt/reference.txt && \
    python -m pip install --no-deps --only-binary=:all: --require-hashes -t /opt/candidate -r /opt/candidate.txt
# The published 0.9.5 wheel imports imp, removed in Python 3.12.
ADD --checksum=sha256:ca098e10bfbb12f047acc6299cc70a33851943a746e550d86e65e60d4df245fb --chmod=0444 https://files.pythonhosted.org/packages/8a/e4/05e80adeadc39f171b51bd29b24a6d9838127f3aaa1b07c1501e662a8cee/flasgger-0.9.7.1.tar.gz /opt/flasgger-0.9.7.1.tar.gz
USER 65534:65534
RUN --network=none HOME=/tmp python -m pip wheel --no-index --no-deps --no-build-isolation --wheel-dir /tmp/built /opt/flasgger-0.9.7.1.tar.gz
USER 0
RUN --network=none python -m pip install --no-index --no-deps /tmp/built/*.whl
COPY *.whl /opt/
RUN python -m pip install --no-index --no-deps /opt/*.whl && \
    PYTHONPATH=/opt/reference python -m pip check && PYTHONPATH=/opt/candidate python -m pip check
COPY *.py /opt/
ENV PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 HOME=/tmp
USER 65534:65534
WORKDIR /tmp
ENTRYPOINT ["python","/opt/measure.py"]
