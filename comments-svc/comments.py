from prometheus_flask_exporter import PrometheusMetrics
import logging
import os
import sys
from venv import logger

import redis
from flask import Flask, request, json
from jinja2 import FileSystemLoader, Environment
import time

app = Flask(__name__, static_url_path='/root/app/data', static_folder='/root/app/data')
env = Environment(loader = FileSystemLoader(['/root/app/templates', '/root/app/resources'], followlinks=True))

host = os.getenv('REDIS_HOST', 'comments-db')
port = os.getenv('REDIS_PORT', 6379)
password = os.getenv('REDIS_PASS', 'NGm85GpwMxAW7Dgd5kup')

metrics = PrometheusMetrics(app)
metrics.info("app_info", "Application info", version="1.0.0", service="upload-svc")

SERVICE_NAME = "comments-svc"
logging.basicConfig(
    stream=sys.stdout,
    level=logging.INFO,
    format=f'%(asctime)s - {SERVICE_NAME} - %(levelname)s - %(message)s',
)
def connect_to_redis():
    while True:
        try:
            redis_client = redis.Redis(host=host, port=port, password=password)
            redis_client.ping()  # Test the connection
            logging.info("Successfully connected to Redis")
            return redis_client
        except redis.exceptions.ConnectionError as e:
            logging.error(f"Couldn't connect to redis: {e}")
            time.sleep(5)  # Wait 5 seconds before retrying
            continue
        except Exception as e:
            logging.error(f"Unexpected error connecting to Redis: {e}")
            time.sleep(5)  # Wait 5 seconds before retrying
            continue

redis = connect_to_redis()

@app.route('/set-comment/<video_id>', methods=['POST'])
def set_comment(video_id):
    try:
        logging.info("creating comment from request")
        comment = request.json
        logging.info("putting comment in redis")
        redis.rpush(f'comments:{video_id}', json.dumps(comment))
        return {"status": "ok"}
    except Exception as e:
        logging.error(f"Couldn't set comment: {e}")

@app.route('/get-comment/<video_id>', methods=['GET'])
def get_comment(video_id):
    logging.info("getting comment from redis")
    try:
        comments = redis.lrange(f'comments:{video_id}', 0, -1)
        if not comments:
            logging.info("no comments")
            return {}
        decoded_comments = [comment.decode('utf-8') for comment in comments]
        return json.dumps(decoded_comments)
    except Exception as e:
        logging.error(f"Couldn't get comment: {video_id}, error: {e}")

@app.route('/healthz')
def healthz():
    return "ok"

@app.route('/ready')
def ready():
    if redis is None:
        logging.error("db not ready, comments svc not ready")
        return "db not ready"
    logging.info("db ready, comments svc ready")
    redis.ping()
    return "ok"

@app.route('/get-comments', methods=['GET'])
def get_comments():
    all_comments = []
    for key in redis.scan_iter("comments:*"):
        comments = redis.lrange(key, 0, -1)
        for comment in comments:
            all_comments.append(json.loads(comment))
    return all_comments

if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=5000)
