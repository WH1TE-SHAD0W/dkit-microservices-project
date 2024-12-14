# flask app for product catalog
import json
import logging
import os

import redis
import uuid
from flask import Flask, request, render_template

app = Flask(__name__, static_url_path='/root/app/data', static_folder='/root/app/data')

r = redis.Redis(host='videos-db', port=6379)



@app.route('/videos')
def show_videos():
    username = request.cookies.get('username')
    if username is None:
        auth = 'Guest'
    else:
        auth = username
    media = get_videos()
    # return media
    images = {}
    images_path = os.path.abspath('/root/app/data/images')
    # return str(images_path)
    for uid, video in media.items():
        if video != {}:
            image_url = f'{app.static_folder}/images/{video['username']}/{video['thumbnail_filename']}'
            # return image_url
            images[uid] = {'title': video['title'], 'url': image_url, 'author': video['username']}
    # return images
    return render_template('videos.html.j2', images=images, auth=auth)


@app.route('/get-videos', methods=['GET'])
def get_videos()->dict:
    data = r.hgetall('media')
    decoded_data = {key.decode('utf-8'): json.loads(value) for key, value in data.items()}
    return decoded_data

@app.route('/get-video/<video_id>', methods=['GET'])
def get_video(video_id)->dict:
    data = json.loads(r.hget('media', video_id))
    return data
    decoded_data = {key.decode('utf-8'): json.loads(value) for key, value in data.items()}
    return decoded_data


# Route to add new product to catalog
@app.route('/add-video', methods=['POST', 'GET'])
def add_video():
    # Add the new product to the catalog
    # return request.json
    video=request.json
    unique_id = uuid.uuid4().__str__()
    r.hset('media', uuid.uuid4().__str__(), json.dumps(video))

    # return unique_id, video
    return {"status": "ok"}


if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=5000)
