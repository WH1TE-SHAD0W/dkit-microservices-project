# flask app for product catalog
import json
import logging
import os
from datetime import datetime
from importlib.resources import files

import redis
import requests
from flask import Flask, request, render_template, redirect, url_for, make_response
from jinja2 import Environment, FileSystemLoader

app = Flask(__name__)
env = Environment(loader = FileSystemLoader(['/root/app/templates', '/root/app/resources'], followlinks=True))


@app.route('/profile/<username>', methods=['GET', 'POST'])
def profile(username):
    username_cookie = request.cookies.get('username')
    if username_cookie and username == username_cookie:
        user = (requests.get(f'http://auth:5000/get-user/{username}')).json()
        output = env.get_template('settings.html.j2').render(user=user, request=request)
        return output
    else:
        return make_response(redirect(f'http://localhost:6548/channel/{username}'))

@app.route('/channel/<username>', methods=['GET', 'POST'])
def channel(username):
    channel_videos = requests.get(f'http://videos:5000/get-videos/{username}').json()
    output = env.get_template('channel.html.j2').render(username=username, request=request)
    return output
#
if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=5000)
