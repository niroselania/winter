FROM python:3.13-alpine

ENV TZ=America/Argentina/Buenos_Aires \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY index.html server.py telegram_bot.py ./

RUN mkdir -p /data

VOLUME ["/data"]
EXPOSE 80

CMD ["python", "server.py"]
