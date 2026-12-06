FROM python:3.12.7-slim
ENV PYTHONPATH=/app/src PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY . .
CMD ["sh", "-c", "python -m bondpricer.cli --input data/sample/bonds.csv --output out/priced.csv && echo && cat out/priced.csv"]
