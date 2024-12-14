# flask app for product catalog
import json
import logging
import os
from importlib.resources import files

import redis
import requests
from flask import Flask, request, render_template, redirect, url_for, make_response

app = Flask(__name__, static_url_path='/root/app/data', static_folder='/root/app/data')

@app.route('/view/<author>/<video_id>', methods=['GET'])
def view(author, video_id):
    video_data = requests.get(f'http://videos:5000/get-video/{video_id}').json()
    # return video_data.json()
    # Check if video data is found
    if not video_data:
        return "Video not found", 404

    # Pass the video data to the template
    return render_template('view.html.j2', video=video_data)

if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=5000)
