FROM python:3.13-slim
WORKDIR /workspace/services/api
RUN pip install --no-cache-dir uv
COPY api/requirements.txt .
RUN uv pip install --system -r requirements.txt
COPY api/ .
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload", "--reload-dir", "/workspace/services/api", "--reload-dir", "/workspace/packages"]
