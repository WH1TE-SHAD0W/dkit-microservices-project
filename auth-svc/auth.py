# flask app to display data from media-svc
import logging
import os
from uuid import uuid4

import redis
from flask import Flask, render_template, request, redirect, url_for, json, make_response, flash
from flask_redis import FlaskRedis
from jinja2 import FileSystemLoader, Environment

app = Flask(__name__)

redis_client = FlaskRedis(app)
redis = redis.Redis(host='users-db', port=6379, db=0)
env = Environment(loader = FileSystemLoader(['/root/app/templates', '/root/app/resources'], followlinks=True))
app.secret_key = uuid4().hex

@app.route('/register', methods=['GET', 'POST'])
def register():
    """
    Handle user registration.

    GET: Render the registration page.
    POST: Register the user and set a cookie if successful.

    Returns:
        Response: Redirects to the videos page if registration is successful,
                  otherwise renders the registration page with an error message.
    """
    error_message=None
    if request.method == 'POST':
        user = {
            "username": request.form['Username'],
            "password": request.form['Password']
        }
        verification = verify_user_db(user['username'])
        if verification:
            error_message = verification
        else:
            add_user(user)
            response = make_response(redirect('http://localhost:6543/videos'))
            response.set_cookie('username', user['username'])
            return response
    if get_username_cookie() is not None:
        return make_response(redirect('http://localhost:6543/videos'))
    output = env.get_template('register.html.j2').render(request=request, error=error_message)
    return output

def verify_user_db(username):
    """
    Verify if a username already exists in the Redis database.

    Args:
        username (str): The username to check.

    Returns:
        str: Error message if the username exists, otherwise False.
    """
    if redis.get(username) is not None:
        error_message = "Username already exists, please try again."
        return error_message
    return False


def add_user(user):
    """
    Add a new user to the Redis database.

    Args:
        user (dict): A dictionary containing the user's username and password.

    Returns:
        None
    """
    user_json = json.dumps(user)
    redis.set(user['username'], user_json)

@app.route('/login', methods=['GET', 'POST'])
def login():
    """
    Handle user login.

    GET: Render the login page.
    POST: Verify user credentials and set a cookie if valid.

    Returns:
        Response: Redirects to the videos page if login is successful,
                  otherwise renders the login page with an error message.
    """
    error_message = None
    if request.method == 'POST':
        username = verify_user()
        if username:
            response = make_response(redirect('http://localhost:6543/videos'))
            response.set_cookie('username', username)
            return response
        else:
            error_message = "Invalid username or password, please try again."
    if get_username_cookie() is not None:
        return make_response(redirect('http://localhost:6543/videos'))
    output = env.get_template('login.html.j2').render(request=request, error=error_message)
    return output



def verify_user():
    """
    Verify user credentials against stored data in Redis.

    Returns:
        str: Username if credentials are valid.
        bool: False if credentials are invalid.
    """
    credentials_input = {
        "username": request.form['Username'],
        "password": request.form['Password']
    }
    stored_user = redis.get(credentials_input['username'])
    if stored_user is None:
        return False
    else:
        stored_user = json.loads(stored_user.decode('utf-8'))
    if stored_user['username'] != credentials_input['username']:
        return False
    if stored_user['password'] != credentials_input['password']:
        return False
    return credentials_input['username']


def get_username_cookie():
    """
    Retrieve the username from the request cookies.

    Returns:
        str: Username if present in cookies, otherwise None.
    """
    username = request.cookies.get('username')
    return username

@app.route('/logout', methods=['GET'])
def logout():
    """
    Handle user logout by deleting the username cookie.

    Returns:
        Response: Redirects to the videos page.
    """
    response = make_response(redirect('http://localhost:6543/videos'))
    response.delete_cookie('username')
    return response

@app.route('/get-user/<username>', methods=['GET'])
def user(username):
    """
    Retrieve user data from Redis.

    Args:
        username (str): The username to retrieve data for.

    Returns:
        dict: User data if username is provided, otherwise an empty dictionary.
    """
    if username is None:
        return {}
    user = json.loads(redis.get(username).decode('utf-8'))
    return user

if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=5000)
