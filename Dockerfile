FROM python:3.11

WORKDIR /backend

COPY /backend/requirements.txt /backend
RUN pip install --no-cache-dir -r /backend/requirements.txt

CMD ["python3.11", "main.py"]