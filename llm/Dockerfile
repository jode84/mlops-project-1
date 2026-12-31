FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY llm/ llm/
RUN useradd --create-home --uid 10002 agent
USER 10002
EXPOSE 8010
CMD ["uvicorn", "llm.agent:app", "--host", "0.0.0.0", "--port", "8010"]
