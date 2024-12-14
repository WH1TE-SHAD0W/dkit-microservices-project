# flask app for product catalog
import json
import logging
import os

import redis
import uuid
from flask import Flask, request, render_template

app = Flask(__name__, static_url_path='/static', static_folder='/root/app/data')

r = redis.Redis(host='videos-db', port=6379)



@app.route('/videos')
def show_videos():
    username = request.cookies.get('username')
    if username is None:
        auth = 'Guest'
    else:
        auth = username
    media = get_videos()
    images = {}
    images_path = os.path.abspath('/root/app/data/images')
    # return str(images_path)
    for uid, video in media.items():
        if video != {}:
            image_url = f'{app.static_folder}/images/{video['username']}/{video['thumbnail_filename']}'
            # return image_url
            images[uid] = {'title': video['title'], 'url': image_url}
    return render_template('videos.html.j2', images=images, auth=auth)


@app.route('/get-videos')
def get_videos()->dict:
    # data = r.hgetall('media')
    # # convert stored string to json
    # for key in data.keys():
    #     data[key] = json.loads(data[key])
    # data = {"media": data}
    # # return json.dumps(data)
    # return data

    data = r.hgetall('media')
    # convert stored string to json and decode keys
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
