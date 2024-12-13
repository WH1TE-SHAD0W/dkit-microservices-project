# flask app for product catalog
import json
import redis
import requests
from flask import Flask, request, render_template, redirect, url_for, make_response

app = Flask(__name__)

@app.route('/upload', methods=['GET', 'POST'])
def upload():
    username = request.cookies.get('username')
    if username is None:
        return  make_response(redirect('http://localhost:6545/login'))
    if request.method == 'POST':
        video_file = request.files.get('video')
        thumbnail_file = request.files.get('thumbnail')
        upload = {
            "title": request.form['title'],
            "username": username,
            "description": request.form['description'],
            "video_filename": video_file.filename,
            "thumbnail_filename": thumbnail_file.filename if thumbnail_file else None
        }
        # video_file.save(f"./videos-db/media/{username}/{video_file.filename}")
        # if thumbnail_file:
        #     thumbnail_file.save(f"./videos-db/media/{username}/{thumbnail_file.filename}")
        # return upload
        requests.post('http://videos:5000/add-video', json=upload, timeout=5)
        return make_response(redirect('http://localhost:6543/videos'))
    # media = requests.get('http://videos:5000/get-videos', timeout=5)
    # return media
    # images = {}
    # for video in media.values():
    #     if video is not None:
    #         # if images[video['title']] is not None:
    #         # return video
    #         images[video['title']] = {'title': [video['title']], 'url': [video['image']]}
    return render_template('upload.html.j2')

# Route to add new product to catalog
# @app.route('/add-video', methods=['POST'])
# def add_video():
#     # Add the new product to the catalog
#     product = {
#         "make": request.json['make'],
#         "model": request.json['model'],
#         "price": request.json['price']
#     }
#     key = request.json['make'] + '-' + request.json['model']
#     # store key and value in redis
#     r.hset("catalog", key=key, value=json.dumps(product))
#     return {"status": "ok"}


if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=5000)
