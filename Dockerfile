FROM node:24-alpine AS frontend
WORKDIR /src
COPY package*.json ./
RUN npm ci --no-audit --no-fund
COPY ui ./ui
COPY index.html tsconfig.json ./
RUN npm run build
FROM python:3.12-slim
WORKDIR /desk
COPY requirements.lock ./
RUN pip install --no-cache-dir -r requirements.lock 'psycopg[binary]==3.2.10' && useradd -m desk && mkdir data && chown desk data
COPY wire ./wire
COPY registry.json calendar.json ./
COPY --from=frontend /src/dist ./dist
USER desk
EXPOSE 8765
CMD ["python","-m","uvicorn","wire.api:app","--host","0.0.0.0","--port","8765","--no-access-log"]
