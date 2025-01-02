import json
import logging
import os

import redis
import uuid
from flask import Flask, request
from jinja2 import Environment, FileSystemLoader

app = Flask(__name__, static_url_path='/root/app/data', static_folder='/root/app/data')

r = redis.Redis(host='videos-db', port=6379)
env = Environment(loader = FileSystemLoader(['/root/app/templates', '/root/app/resources'], followlinks=True))


@app.route('/videos')
def show_videos():
    username = request.cookies.get('username')
    if username is None:
        auth = 'Guest'
    else:
        auth = username
    media = get_videos()
    images = {}
    for uid, video in media.items():
        if video != {}:
            if video['thumbnail_filename'] is None:
                image_url = f'/root/app/data/images/ImageNotFound.png'
            else:
                image_url = f'{app.static_folder}/images/{video['username']}/{video['thumbnail_filename']}'
            images[uid] = {
                'uid': uid,
                'title': video['title'],
                'url': image_url,
                'author': video['username'],
                'date_uploaded': video['date_uploaded'],
            }
    if images != {}:
        sorted_images = sorted(images.values(), key=lambda item: item['date_uploaded'], reverse=True)
    output = env.get_template('videos.html.j2').render(images=sorted_images, auth=auth, request=request)
    return output

@app.route('/videos/<username>', methods=['GET'])
def channel(username):
    channel_videos = user_videos(username)
    cookie_username = request.cookies.get('username')
    if cookie_username is None:
        auth = 'Guest'
    else:
        auth = cookie_username
    media = channel_videos
    images = {}
    for uid, video in media.items():
        if video != {}:
            if video['thumbnail_filename'] is None:
                image_url = f'/root/app/data/images/ImageNotFound.png'
            else:
                image_url = f'{app.static_folder}/images/{video['username']}/{video['thumbnail_filename']}'
            images[uid] = {
                'uid': uid,
                'title': video['title'],
                'url': image_url,
                'author': video['username'],
                'date_uploaded': video['date_uploaded'],
            }
    if images != {}:
        sorted_images = sorted(images.values(), key=lambda item: item['date_uploaded'], reverse=True)
    output = env.get_template('channel.html.j2').render(videos=sorted_images, username=username, auth=auth, request=request)
    return output


@app.route('/get-videos', methods=['GET'])
def get_videos()->dict:
    data = r.hgetall('media')
    decoded_data = {key.decode('utf-8'): json.loads(value) for key, value in data.items()}
    return decoded_data

@app.route('/get-video/<video_id>', methods=['GET'])
def get_video(video_id)->dict:
    data = json.loads(r.hget('media', video_id))
    if data is None:
        return {}
    return data

@app.route('/add-video', methods=['POST'])
def add_video():
    video=request.json
    r.hset('media', uuid.uuid4().__str__(), json.dumps(video))
    return {"status": "ok"}

@app.route('/get-videos/<username>', methods=['GET'])
def user_videos(username):
    all_videos = get_videos()
    user_videos = {key: value for key, value in all_videos.items() if value.get('username') == username}
    return user_videos

if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=5000)
