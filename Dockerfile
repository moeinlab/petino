FROM python:3.12-slim

WORKDIR /app

# Keep Python output visible in container logs and avoid writing bytecode files.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

# Install only production dependencies in the image.
COPY requirements.txt .
RUN pip install --no-cache-dir --disable-pip-version-check -r requirements.txt

# Copy the application and assign ownership to the unprivileged runtime user.
# Create an unprivileged user for the runtime process.
RUN addgroup --system app && adduser --system --ingroup app app

COPY --chown=app:app . .

USER app

EXPOSE 8000

# Apply schema migrations before starting the API. If migration fails,
# the shell stops and Uvicorn is not started.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn main:app --host 0.0.0.0 --port \"${PORT:-8000}\""]
