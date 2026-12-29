
FROM python:3.12-slim

WORKDIR /app

# Install Git for MCP Git integration
RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

CMD ["python", "app/server.py"]
