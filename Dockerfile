FROM python:3.13-slim AS build
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src ./src
COPY docs/seo-url-mapping.csv ./docs/seo-url-mapping.csv
COPY old-site-archive ./old-site-archive
RUN python src/build.py && python src/verify.py

FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN useradd --create-home --uid 10001 website
COPY --from=build /app/dist ./dist
COPY src/server.py src/healthcheck.py ./src/
USER website
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s CMD python /app/src/healthcheck.py
CMD ["gunicorn","--bind","0.0.0.0:8080","--workers","1","--threads","8","--timeout","40","--access-logfile","-","src.server:application"]
