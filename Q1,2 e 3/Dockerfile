FROM python:3.9-slim

# Essa linha é a mágica que solta os prints na hora:
ENV PYTHONUNBUFFERED=1

# Essa linha instala o curl (que já tínhamos colocado):
RUN apt-get update && apt-get install -y curl

WORKDIR /app
RUN pip install flask requests
COPY app.py .
CMD ["python", "app.py"]
