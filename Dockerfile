FROM python:3.11

WORKDIR /backend

COPY /backend/. /backend
RUN pip install --no-cache-dir -r /backend/requirements.txt