FROM python:3.11

WORKDIR /backend

COPY /requirements.txt /backend/requirements.txt
RUN pip install --no-cache-dir -r /backend/requirements.txt

COPY / /backend