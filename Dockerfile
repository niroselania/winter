FROM python:3.13-alpine

WORKDIR /app
COPY index.html server.py ./

RUN mkdir -p /data

VOLUME ["/data"]
EXPOSE 80

CMD ["python", "server.py"]
