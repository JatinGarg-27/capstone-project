FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# start.sh listens on $PORT (default 8000) and optionally runs migrations first.
CMD ["sh", "./start.sh"]
