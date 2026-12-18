FROM node:22-alpine AS docs
WORKDIR /docs
RUN npm install --ignore-scripts --no-audit --no-fund swagger-ui-dist@5

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home api
COPY manage.py .
COPY config config
COPY clinic clinic
COPY --from=docs /docs/node_modules/swagger-ui-dist/swagger-ui.css /docs/node_modules/swagger-ui-dist/swagger-ui-bundle.js /app/config/swagger/
COPY docs/WhatBytes.postman_collection.json docs/
USER api
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000", "--noreload"]
