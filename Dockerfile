FROM python:3.12-slim

# Pillow/psycopg-style native deps some Django images need; harmless to keep even
# though this project's requirements are pure-wheel today.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libjpeg62-turbo-dev zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=booties_haven.settings

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN chmod +x entrypoint.sh

# firebase.json and .env are NOT copied in above (see .dockerignore) — mount
# them at runtime instead, e.g.:
#   docker run -v $(pwd)/firebase.json:/app/firebase.json -v $(pwd)/.env:/app/.env ...
# Never bake real credentials into the image itself.

RUN python manage.py collectstatic --noinput

EXPOSE 8000

ENTRYPOINT ["./entrypoint.sh"]
CMD ["gunicorn", "booties_haven.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3"]
