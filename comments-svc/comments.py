from venv import logger

import redis
import requests
from flask import Flask, request, url_for, json
from jinja2 import FileSystemLoader, Environment

app = Flask(__name__, static_url_path='/root/app/data', static_folder='/root/app/data')
env = Environment(loader = FileSystemLoader(['/root/app/templates', '/root/app/resources'], followlinks=True))
redis = redis.Redis(host='comments-db', port=6379)

@app.route('/set-comment/<video_id>/<comment>', methods=['POST'])
def set_comment(video_id, comment):
    # comment = request.json
    logger.info(print(comment))
    # redis.rpush(f'comments', comment)
    redis.rpush(f'comments:{video_id}', comment)
    return "Comment added"

    return {}

@app.route('/get-comment/<video_id>', methods=['GET'])
def get_comment(video_id):
    comments = redis.lrange(f'comments:{video_id}', 0, -1)
    if not comments:
        return {}
    logger.info(print(comments))
    return json.dumps(comments)

if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=5000)
