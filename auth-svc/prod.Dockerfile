# Build stage
FROM python:3.12-alpine as build

# Install build dependencies
RUN apk add --no-cache \
    build-base \
    gcc \
    python3-dev

# Install dependencies
COPY ./auth-svc/requirements.txt .

RUN python -m venv /root/app/venv \
 && . /root/app/venv/bin/activate \
 && pip install --upgrade pip \
 && pip install --no-cache-dir -r requirements.txt

# Development stage
FROM build as dev
WORKDIR /root/app
COPY --from=build /root/app/venv ./venv
COPY ./auth-svc .
ENV PATH="/root/app/venv/bin:$PATH"
ENV FLASK_APP=auth.py
ENV FLASK_ENV=development
EXPOSE 5000
CMD ["flask", "run", "--host=0.0.0.0", "--port=5000"]

# Production stage
FROM python:3.12-alpine as prod
RUN addgroup -S appuser && \
    adduser -S appuser -G appuser

WORKDIR /root/app
COPY --from=build /root/app/venv ./venv
COPY ./auth-svc .
COPY ./resources ./resources

RUN chown -R appuser:appuser /root/app
USER appuser

ENV PATH="/root/app/venv/bin:$PATH"
ENV FLASK_APP=auth.py
ENV FLASK_ENV=production
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "auth:app"]

# Final stage selection
FROM ${BUILD_ENV:-prod} AS final