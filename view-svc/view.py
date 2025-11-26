# flask app for product catalog
from prometheus_flask_exporter import PrometheusMetrics
import json
import logging
import os
import sys
from importlib.resources import files
from typing import List

import redis
import requests
from flask import Flask, request, render_template, redirect, url_for, make_response
from jinja2 import FileSystemLoader, Environment

app = Flask(__name__, static_url_path='/root/app/data', static_folder='/root/app/data')
env = Environment(loader = FileSystemLoader(['/root/app/templates', '/root/app/resources'], followlinks=True))

videos_host = os.getenv('VIDEOS_HOST', 'videos')
comment_host = os.getenv('COMMENTS_HOST', 'comments')
metrics = PrometheusMetrics(app)
metrics.info("app_info", "Application info", version="1.0.0", service="upload-svc")

SERVICE_NAME = "auth-svc"
logging.basicConfig(
    stream=sys.stdout,
    level=logging.INFO,
    format=f'%(asctime)s - {SERVICE_NAME} - %(levelname)s - %(message)s',
)
@app.route('/healthz')
def healthz():
    return "ok"

@app.route('/ready')
def ready():
    logging.info("db ready")
    video_dir = f"/root/app/data/videos/"
    if not os.access(video_dir, os.W_OK):
        logging.error(f"Directory not writable: {video_dir}")
        return "Storage directory not accessible", 500
    try:
        requests.get(f'http://{videos_host}:5000/healthz')
    except requests.exceptions.RequestException:
        logging.error(f"Couldn't connect to videos svc at {videos_host}:5000")
        return "Videos svc not ready", 500
    try:
        requests.get(f'http://{comment_host}:5000/healthz')
    except requests.exceptions.RequestException:
        logging.error(f"Couldn't connect to comments svc at {comment_host}:5000")
        return "Comments svc not ready", 500

    return "ok"

@app.route('/view/<video_id>', methods=['GET'])
def view(video_id):
    decoded_comments=[]
    try:
        video_data = requests.get(f'http://{videos_host}:5000/get-video/{video_id}').json()
    except requests.exceptions.RequestException:
        logging.error(f"Couldn't get video data for {video_id}")
        return "Video not found", 404
    try:
        comments = requests.get(f'http://{comment_host}:5000/get-comment/{video_id}').json()
        if comments:
            for comment in comments:
                decoded_comments.append(json.loads(comment))
    except:
        logging.error(f"Couldn't get comments for video {video_id}")
    video_url = url_for('static', filename='videos/' + video_data['username'] + '/' + video_data['video_filename'])
    output = env.get_template('view.html.j2').render(
        request=request,
        video=video_data,
        video_url=video_url,
        video_id=video_id,
        comments=decoded_comments)
    return output

@app.route('/view/comment/<video_id>', methods=['POST'])
def comment(video_id):
    username = request.cookies.get('username')
    if username is None:
        return  make_response(redirect('/login'))
    comment = {}
    comment["text"] = request.form['comment']
    user = request.cookies.get('username')
    comment["user"] = user
    logging.info(f"Comment for {video_id}, {comment}")
    requests.post(f'http://{comment_host}:5000/set-comment/{video_id}', json=comment)
    return make_response(redirect(f'/view/{video_id}'))

if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=5000)
