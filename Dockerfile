FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home api
COPY manage.py .
COPY config config
COPY clinic clinic
USER api
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000", "--noreload"]
