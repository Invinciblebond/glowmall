FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir pygame-ce pygbag fastapi uvicorn
COPY . .
RUN python build.py
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "server.server:app", "--host", "0.0.0.0", "--port", "8000"]
