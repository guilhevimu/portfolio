FROM python:3.13-slim
WORKDIR /prio
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m prio
COPY motor.py exato.py conferir.py plano.py nuvem.py api.py regras.json ./
ENV NUMBA_CACHE_DIR=/tmp/numba
USER prio
EXPOSE 8000
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]
