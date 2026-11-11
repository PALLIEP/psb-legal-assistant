FROM python:3.11-slim
WORKDIR /app
COPY assistant_core.py platform_config.py solution.py server.py index.html requirements.txt ./
COPY data/knowledge-base.zip data/knowledge-base.zip
EXPOSE 8000
CMD ["python", "server.py", "--host", "0.0.0.0"]
