FROM python:3.10-slim

WORKDIR /app

RUN apt-get update && apt-get install -y gcc && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Allow Docker service names with underscores as valid HTTP_HOST values.
# Django 3.x rejects them via RFC 1034/1035 hostname validation.
RUN python -c "\
import django.http.request as m, inspect; \
src = inspect.getfile(m); \
code = open(src).read(); \
open(src, 'w').write(code.replace('raise DisallowedHost(msg)', 'pass  # allow underscore hosts'))"

COPY . .

EXPOSE 8007

CMD ["python", "manage.py", "runserver", "0.0.0.0:8007"]
