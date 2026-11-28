FROM python:3.12-slim

WORKDIR /app

# Копируем только файл с зависимостями для кеширования
COPY requirements.txt .

# Устанавливаем зависимости
RUN pip install --no-cache-dir -r requirements.txt

# Копируем весь остальной код проекта
COPY . .

# По умолчанию ничего не запускаем, так как команды запуска указаны в docker-compose.yml