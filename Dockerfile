FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY api.py dashboard.py engine.py run.py ./
COPY data/sample.csv data/sample.csv
ENV CONTAINER=1 HOME=/tmp
USER 1000
EXPOSE 8501 8000
CMD ["python","run.py"]
