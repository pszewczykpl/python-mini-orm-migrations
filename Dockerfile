FROM python:3.9-slim

WORKDIR /app

COPY setup.cfg ./
COPY miniorm ./miniorm
COPY tests ./tests

CMD ["python3", "-m", "unittest", "discover", "-s", "tests", "-v"]
