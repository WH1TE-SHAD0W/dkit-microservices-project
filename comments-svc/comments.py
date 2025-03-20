import os
from venv import logger

import redis
from flask import Flask, request, json
from jinja2 import FileSystemLoader, Environment

app = Flask(__name__, static_url_path='/root/app/data', static_folder='/root/app/data')
env = Environment(loader = FileSystemLoader(['/root/app/templates', '/root/app/resources'], followlinks=True))

host = os.getenv('REDIS_HOST', 'comments-db')
port = os.getenv('REDIS_PORT', 6379)
password = os.getenv('REDIS_PASS', 'NGm85GpwMxAW7Dgd5kup')



redis = redis.Redis(host=host, port=port, password=password)

@app.route('/set-comment/<video_id>', methods=['POST'])
def set_comment(video_id):
    comment = request.json
    redis.rpush(f'comments:{video_id}', json.dumps(comment))
    return {"status": "ok"}

@app.route('/get-comment/<video_id>', methods=['GET'])
def get_comment(video_id):
    comments = redis.lrange(f'comments:{video_id}', 0, -1)
    if not comments:
        return {}
    decoded_comments = [comment.decode('utf-8') for comment in comments]
    return json.dumps(decoded_comments)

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
