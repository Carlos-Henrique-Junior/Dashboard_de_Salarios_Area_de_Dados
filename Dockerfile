FROM python:3.12-slim-bookworm@sha256:623674a14ef93d052bb9b0de4dbf5f28eb578a35263838941cc8aa43213c1487

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

WORKDIR /app
RUN groupadd --system app && useradd --system --create-home --gid app app

COPY requirements.txt ./requirements.txt
RUN python -m pip install --disable-pip-version-check -r requirements.txt

COPY --chown=app:app app.py ./app.py
COPY --chown=app:app pipeline ./pipeline
COPY --chown=app:app dados-imersao-final.csv ./dados-imersao-final.csv
COPY --chown=app:app .streamlit/config.toml ./.streamlit/config.toml

# Bronze -> Silver na build: a imagem sobe com o parquet já tratado
RUN python -m pipeline

USER app
EXPOSE 8501
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=3)"]
CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true", "--browser.gatherUsageStats=false"]
