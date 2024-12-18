from venv import logger

import redis
import requests
from flask import Flask, request, url_for, json
from jinja2 import FileSystemLoader, Environment

app = Flask(__name__, static_url_path='/root/app/data', static_folder='/root/app/data')
env = Environment(loader = FileSystemLoader(['/root/app/templates', '/root/app/resources'], followlinks=True))
redis = redis.Redis(host='comments-db', port=6379)

@app.route('/set-comment/<video_id>', methods=['POST'])
def set_comment(video_id):
    comment = request.json
    logger.info(print(comment))
    # return comment
    redis.rpush(f'comments:{video_id}', json.dumps(comment))
    return {"response": "200"}

@app.route('/get-comment/<video_id>', methods=['GET'])
def get_comment(video_id):
    comments = redis.lrange(f'comments:{video_id}', 0, -1)
    if not comments:
        return {}
    # return json.dumps(comments)
    decoded_comments = [comment.decode('utf-8') for comment in comments]
    logger.info(print(decoded_comments))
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
