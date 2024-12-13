# flask app for product catalog
import json
import logging
from crypt import methods

import redis
import uuid
from flask import Flask, request, render_template

app = Flask(__name__)

r = redis.Redis(host='videos-db', port=6379)



@app.route('/videos')
def show_videos():
    username = request.cookies.get('username')
    if username is None:
        auth = 'Guest'
    else:
        auth = username
    media = get_videos()
    return media
    images = {}
    for video in media.values():
        if video != {}:
            # if images[video['title']] is not None:
            logging.log(logging.INFO, video)
            images[video['title']] = {'title': [video['title']], 'url': [video['image']]}
            return video
    return render_template('videos.html.j2', images=images, auth=auth)


@app.route('/get-videos')
def get_videos()->dict:
    data = r.hgetall('media')
    # convert stored string to json
    for key in data.keys():
        data[key] = json.loads(data[key])
    data = {"media": data}
    # return json.dumps(data)
    return data

# Route to add new product to catalog
@app.route('/add-video', methods=['POST', 'GET'])
def add_video():
    # Add the new product to the catalog
    # return request.json
    video=request.json
    unique_id = uuid.uuid4()
    r.hset('media', key=unique_id, value=json.dumps(video))
    # return unique_id, video
    return {"status": "ok"}


if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=5000)
