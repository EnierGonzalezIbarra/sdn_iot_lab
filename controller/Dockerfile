FROM python:3.12-slim
RUN pip install --no-cache-dir os-ken
WORKDIR /app
COPY controller.py run.py .
# os-ken 5.0 no trae CLI: se lanza por AppManager (run.py)
CMD ["python3", "-u", "run.py"]
