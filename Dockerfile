FROM python:3.13-slim AS build
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src ./src
COPY docs/seo-url-mapping.csv ./docs/seo-url-mapping.csv
COPY old-site-archive ./old-site-archive
RUN python src/build.py

FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN useradd --create-home --uid 10001 website
COPY --from=build /app/dist ./dist
COPY src/server.py ./src/server.py
USER website
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/healthz',timeout=3)"
CMD ["gunicorn","--bind","0.0.0.0:8080","--workers","1","--threads","8","--timeout","40","--access-logfile","-","src.server:application"]
