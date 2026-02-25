FROM python:3.11-slim

WORKDIR /app

# Устанавливаем зависимости
COPY env/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копируем приложение
COPY app/ /project/app

ENV PYTHONPATH=/project

CMD ["python", "-m", "app.worker"]