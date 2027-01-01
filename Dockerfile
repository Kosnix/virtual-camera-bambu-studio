FROM python:3.13-alpine
WORKDIR /app
COPY suivi.py page.html langues.json printer.cer ./
RUN adduser -D -u 1000 -h /data suivi
USER suivi
ENV HOME=/data BAMBU_HOST=0.0.0.0 PYTHONUNBUFFERED=1
VOLUME /data
EXPOSE 8799
STOPSIGNAL SIGINT
CMD ["python", "suivi.py", "--sans-navigateur"]
