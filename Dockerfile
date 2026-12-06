FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.production.txt .
RUN pip install --no-cache-dir -r requirements.production.txt \
    && groupadd --gid 10001 benchbolt \
    && useradd --uid 10001 --gid 10001 --no-create-home benchbolt \
    && install -d -m 0750 -o 10001 -g 10001 /app/instance \
    && install -m 0640 -o 10001 -g 10001 /dev/null /app/instance/.volume-init
COPY bench_bolt/ bench_bolt/

USER 10001:10001
EXPOSE 8000
CMD ["gunicorn", "--bind=0.0.0.0:8000", "--workers=1", "--timeout=30", "--no-control-socket", "--worker-tmp-dir=/dev/shm", "bench_bolt:create_app()"]
