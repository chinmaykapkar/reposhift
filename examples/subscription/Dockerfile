FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
COPY requirements.txt /opt/requirements.txt
RUN python -m pip install --disable-pip-version-check --require-hashes --only-binary=:all: --no-cache-dir -r /opt/requirements.txt
COPY *.whl /opt/
RUN python -m pip install --no-index --no-deps /opt/*.whl && python -m pip check
COPY test_plans.py run.sh /opt/
ENV PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 HOME=/tmp
USER 65534:65534
ENTRYPOINT ["sh","/opt/run.sh"]
