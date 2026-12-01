FROM python:3.12-slim
RUN pip install --no-cache-dir flask gunicorn \
 && useradd -m app && mkdir -p /state && chown app /state
WORKDIR /app
COPY app.py .
USER app
CMD ["gunicorn","-w","1","--threads","4","-b","0.0.0.0:5001","app:app"]
