# Build stage
FROM python:3.12-alpine as build

# Install build dependencies
RUN apk add --no-cache \
    build-base \
    gcc \
    python3-dev

RUN python -m venv /usr/app/venv \
 && . /usr/app/venv/bin/activate \
 && pip install --upgrade pip \
 && pip install --no-cache-dir -r requirements.txt \

# Install dependencies
COPY ./auth-svc/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Development stage
FROM build as dev
WORKDIR /usr/app
COPY --from=build /usr/app/venv ./venv
COPY ./comments-svc .
ENV PATH="/usr/app/venv/bin:$PATH"
ENV FLASK_APP=comments.py
ENV FLASK_ENV=development
EXPOSE 5000
CMD ["flask", "run", "--host=0.0.0.0", "--port=5000"]

# Production stage
FROM python:3.10-alpine as prod
RUN addgroup -S appuser && \
    adduser -S appuser -G appuser

WORKDIR /usr/app
COPY --from=build /usr/app/venv ./venv
COPY ./comments-svc .
COPY ./resources ./resources

RUN chown -R appuser:appuser /usr/app
USER appuser

ENV PATH="/usr/app/venv/bin:$PATH"
ENV FLASK_APP=comments.py
ENV FLASK_ENV=production
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "comments:app"]

# Final stage selection
FROM ${BUILD_ENV:-prod} AS final