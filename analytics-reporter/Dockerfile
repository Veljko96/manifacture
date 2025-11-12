FROM python:3.11-slim

WORKDIR /app

RUN pip install --no-cache-dir pandas==2.1.3

COPY analytics_reporter.py .

ENV LOGS_PATH=/data/logs.csv
ENV REPORTS_PATH=/data/reports
ENV REPORTING_INTERVAL_MINUTES=5

CMD ["python", "analytics_reporter.py"]