FROM python:3.12-slim
RUN pip install --no-cache-dir flask gunicorn \
 && useradd -m app && mkdir -p /king /app/docs /app/secret \
 && chown app /king /app/docs /app/secret
WORKDIR /app
COPY app.py .
USER app
CMD ["gunicorn","-w","1","--threads","4","-b","0.0.0.0:5000","app:app"]
