FROM python:3.11

WORKDIR /backend

COPY /backend/requirements.txt /backend
RUN pip install --no-cache-dir -r /requirements.txt

CMD ["python", "main.py"]