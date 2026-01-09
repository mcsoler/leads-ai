#!/bin/bash
set -e

echo "Waiting for MySQL to be ready..."
while ! nc -z mysql 3306; do
  sleep 1
done
echo "MySQL is ready!"

echo "Waiting for Redis to be ready..."
while ! nc -z redis 6379; do
  sleep 1
done
echo "Redis is ready!"

echo "Initializing database..."
python << END
from app import create_app
from app.models import db

app = create_app()
with app.app_context():
    db.create_all()
    print("Database initialized successfully!")
END

echo "Starting application..."
exec "$@"