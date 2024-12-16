# flask app to display data from media-svc
import logging
import os

import redis
from flask import Flask, render_template, request, redirect, url_for, json, make_response
from flask_redis import FlaskRedis
from jinja2 import FileSystemLoader, Environment

app = Flask(__name__)

redis_client = FlaskRedis(app)
redis = redis.Redis(host='users-db', port=6379, db=0)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        user = {
            "username": request.form['Username'],
            "password": request.form['Password']
        }
        user_json = json.dumps(user)
        redis.set(user['username'], user_json)
        response = make_response(redirect('http://localhost:6543/videos'))
        response.set_cookie('username', user['username'])
        return response
    if request.cookies.get('username') is not None:
        return make_response(redirect('http://localhost:6543/videos'))
    env = Environment(loader = FileSystemLoader(['/root/app/templates', '/root/app/resources'], followlinks=True))
    base_template = env.get_template('layout.html.j2')
    # Load the child template that extends the base template
    child_template = env.get_template('login.html.j2')
    # Render the child template with variables
    output = child_template.render()
    return output

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = {
            "username": request.form['Username'],
            "password": request.form['Password']
        }
        stored_user = redis.get(user['username'])
        if stored_user:
            stored_user = json.loads(stored_user.decode('utf-8'))
            if stored_user['username'] == user['username'] and stored_user['password'] == user['password']:
                response = make_response(redirect('http://localhost:6543/videos'))
                response.set_cookie('username', user['username'])
                return response
            else:
                return "Invalid credentials, please try again."
    if request.cookies.get('username') is not None:
        return make_response(redirect('http://localhost:6543/videos'))
    return render_template('login.html.j2')

if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=5000)
