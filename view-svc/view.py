# flask app for product catalog
import json
import logging
import os
from importlib.resources import files
from typing import List

import redis
import requests
from flask import Flask, request, render_template, redirect, url_for, make_response
from jinja2 import FileSystemLoader, Environment

app = Flask(__name__, static_url_path='/root/app/data', static_folder='/root/app/data')
env = Environment(loader = FileSystemLoader(['/root/app/templates', '/root/app/resources'], followlinks=True))

@app.route('/view/<video_id>', methods=['GET'])
def view(video_id):
    # video_data = {}
    try:
        video_data = requests.get(f'http://videos:5000/get-video/{video_id}').json()
    except requests.exceptions.RequestException as e:
        return "Video not found", 404
    # return video_data
    if not video_data:
        pass
    comments = requests.get(f'http://comments:5000/get-comment/{video_id}').json()
    logging.info(print(comments))
    decoded_comments=[]
    if comments:
        for comment in comments:
            # comments=json.loads(comments)
            decoded_comments.append(json.loads(comment))
    # return decoded_comments[1]['text']
    video_url = url_for('static', filename='videos/' + video_data['username'] + '/' + video_data['video_filename'])
    output = env.get_template('view.html.j2').render(request=request, video=video_data, video_url=video_url, video_id=video_id, comments=decoded_comments)
    return output

@app.route('/view/comment/<video_id>', methods=['POST'])
def comment(video_id):
    username = request.cookies.get('username')
    if username is None:
        return  make_response(redirect('http://localhost:6545/login'))
    comment = {}
    comment["text"] = request.form['comment']
    user = request.cookies.get('username')
    comment["user"] = user
    requests.post(f'http://comments:5000/set-comment/{video_id}', json=comment)
    return make_response(redirect(f'http://localhost:6546/view/{video_id}'))

if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=5000)
