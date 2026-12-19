FROM python:alpine-3.13@sha256:8451adc2cf05f2fb0c76ef80e3a9f9b6866b1d20137f6d39e9dc955c41cb7f56
RUN adduser -Sh /app appuser
USER appuser:nogroup
WORKDIR /app
ADD --chown=appuser:nogroup requirements.txt .
RUN pip install --no-cache -r requirements.txt
ADD --chown=appuser:nogroup app.py .
EXPOSE 8080
ARG GIT_SHA=unknown
ENV GIT_SHA=$GIT_SHA
CMD [ "python3", "app.py" ]