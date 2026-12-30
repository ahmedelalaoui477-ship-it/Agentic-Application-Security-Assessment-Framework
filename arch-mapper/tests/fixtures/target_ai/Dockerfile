FROM python:3.12-slim

RUN pip install flask==3.0.0
RUN apt-get update && apt-get install -y curl
RUN pip install -r requirements.txt

CMD ["python", "app.py"]

HEALTHCHECK CMD curl --fail http://localhost:5000/status
