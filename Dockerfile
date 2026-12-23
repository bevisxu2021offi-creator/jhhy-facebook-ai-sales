FROM node:22.16.0-bookworm-slim AS build
WORKDIR /ui
COPY apps/dashboard/package*.json ./
RUN npm ci
COPY apps/dashboard/ ./
RUN ./node_modules/.bin/vite build
FROM python:3.14.0-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home sales
COPY services services
COPY config config
COPY database database
COPY scripts/crawl.py scripts/backup.py scripts/
COPY tests/fixtures/chat.html tests/fixtures/leads.json tests/fixtures/
COPY --chown=sales:sales knowledge knowledge
COPY --from=build /ui/dist apps/dashboard/dist
USER sales
CMD ["python","-m","uvicorn","services.bridge.main:app","--host","0.0.0.0","--port","8765","--no-access-log"]
