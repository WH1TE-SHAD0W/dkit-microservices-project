# flask app for product catalog
import json
import logging
import os
import random
from datetime import datetime
from importlib.resources import files

import redis
import requests
from flask import Flask, request, render_template, redirect, url_for, make_response
from jinja2 import Environment, FileSystemLoader
from moviepy import VideoFileClip

app = Flask(__name__)
env = Environment(loader = FileSystemLoader(['/root/app/templates', '/root/app/resources'], followlinks=True))
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024

@app.route('/upload', methods=['GET', 'POST'])
def upload():
    username = request.cookies.get('username')
    if username is None:
        response = make_response(redirect('/login/'))
        return response
    if request.method == 'POST':
        logging.info(request.form)
        video_file = request.files.get('video')
        thumbnail_file = request.files.get('thumbnail')
        upload_data = {
            "title": request.form['title'],
            "username": username,
            "description": request.form['description'],
            "video_filename": video_file.filename,
            "thumbnail_filename": thumbnail_file.filename if thumbnail_file else None,
            "date_uploaded": datetime.now().isoformat()
        }
        logging.info(upload_data)
        video_dir = f"./app/data/videos/{username}"
        image_dir = f"./app/data/images/{username}"
        os.makedirs(video_dir, exist_ok=True)
        os.makedirs(image_dir, exist_ok=True)

        video_path = os.path.join(video_dir, video_file.filename)
        video_file.save(video_path)
        if thumbnail_file:
            thumbnail_file.save(os.path.join(image_dir, thumbnail_file.filename))
        else:
            thumbnail_path = os.path.join(image_dir, f"{os.path.splitext(video_file.filename)[0]}.png")
            generate_thumbnail(video_path, thumbnail_path)
            upload_data["thumbnail_filename"] = os.path.basename(thumbnail_path)
        requests.post('http://videos:5000/add-video', json=upload_data, timeout=5)
        logging.info( "Video uploaded")
        return make_response(redirect('/videos'))
    logging.info("GET request, loading website")
    output = env.get_template('upload.html.j2').render(request=request)
    return output

def generate_thumbnail(video_path, thumbnail_path):
    with VideoFileClip(video_path) as video:
        duration = video.duration
        random_time = random.uniform(0, duration)
        video.save_frame(video_path, t=random_time)


if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=5000)
