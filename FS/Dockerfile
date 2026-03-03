FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY fs_server.py /app/fs_server.py

EXPOSE 9090
CMD ["python", "fs_server.py"]
