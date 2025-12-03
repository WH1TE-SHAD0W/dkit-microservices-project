# flask app to display data from media-svc
from prometheus_flask_exporter import PrometheusMetrics
import logging
import os
import sys
from uuid import uuid4

import flask
import redis
from flask import Flask, render_template, request, redirect, url_for, json, make_response, flash
from flask_redis import FlaskRedis
from jinja2 import FileSystemLoader, Environment
import time

app = Flask(__name__)

redis_client = FlaskRedis(app)

host = os.getenv('REDIS_HOST', 'users-db')
port = os.getenv('REDIS_PORT', 6379)
password = os.getenv('REDIS_PASS', 'PyagSKhw3Pdd9LAr2p9P')
SERVICE_NAME = "auth-svc"

env = Environment(loader = FileSystemLoader(['/root/app/templates', '/root/app/resources'], followlinks=True))
app.secret_key = uuid4().hex
metrics = PrometheusMetrics(app)
metrics.info("app_info", "Application info", version="1.0.0", service=SERVICE_NAME)

logging.basicConfig(
    stream=sys.stdout,
    level=logging.INFO,
    format=f'%(asctime)s - {SERVICE_NAME} - %(levelname)s - %(message)s',
)

def connect_to_redis():
    while True:
        try:
            redis_client = redis.Redis(host=host, port=port, password=password)
            redis_client.ping()  # Test the connection
            logging.info("Successfully connected to Redis")
            return redis_client
        except redis.exceptions.ConnectionError as e:
            logging.error(f"Couldn't connect to redis: {e}")
            time.sleep(5)  # Wait 5 seconds before retrying
            continue
        except Exception as e:
            logging.error(f"Unexpected error connecting to Redis: {e}")
            time.sleep(5)  # Wait 5 seconds before retrying
            continue

redis = connect_to_redis()


@app.route('/healthz')
def healthz():
    return "ok"

@app.route('/ready')
def ready():
    if redis is None:
        logging.error("db not ready, auth svc not ready")
        return "db not ready"
    redis.ping()
    logging.info("db ready")
    return "ok"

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
    logging.info("Registering user...")
    try:
        error_message=None
        if request.method == 'POST':
            user = {
                "username": request.form['Username'],
                "password": request.form['Password']
            }
            try:
                logging.info(f"Verifying user username: {user['username']}")
                verification = verify_user_db(user['username'])
                if verification:
                    error_message = verification
                else:
                    try:
                        add_user(user)
                    except RedisError as e:
                        logging.error(f"Error adding user to database {e}")
                    response = make_response(redirect('/videos'))
                    logging.info(f"Setting cookie for user {user['username']}")
                    response.set_cookie('username', user['username'])
                    return response
            except RedisError as e:
                logging.error(f"Error verifying user in database {e}")
        if get_username_cookie() is not None:
            logging.info(f"User {get_username_cookie()} registered.")
            return make_response(redirect('/videos'))
        logging.info(f"Rendering registration page.")
        output = env.get_template('register.html.j2').render(request=request, error=error_message)
        return output
    except Exception as e:
        logging.error(f"An error occurred during registration: {e}")
        return make_response(redirect('/register'))


def verify_user_db(username):
    """
    Verify if a username already exists in the Redis database.

    Args:
        username (str): The username to check.

    Returns:
        str: Error message if the username exists, otherwise False.
    """
    try:
        logging.info(f"Verifying username: {username} from database.")
        if redis.get(username) is not None:
            error_message = "Username already exists, please try again."
            return error_message
        return False
    except redis.exceptions.ResponseError as e:
        logging.error(e)
        raise RedisError
    except redis.exceptions.ConnectionError as e:
        logging.error(e)
        raise RedisError


def add_user(user):
    """
    Add a new user to the Redis database.

    Args:
        user (dict): A dictionary containing the user's username and password.

    Returns:
        None
    """
    try:
        logging.info(f"Adding user: {user['username']} to database.")
        user_json = json.dumps(user)
        redis.set(user['username'], user_json)
    except redis.exceptions.ResponseError as e:
        logging.error(e)
        raise RedisError
    except redis.exceptions.ConnectionError as e:
        logging.error(e)
        raise RedisError


@app.route('/login', methods=['GET', 'POST'])
def login(): 
    """ Handle user login.
    GET: Render the login page.
    POST: Verify user credentials and set a cookie if valid.
    
    Returns:
        Response: Redirects to the videos page if login is successful,
                  otherwise renders the login page with an error message.
    """  
    logging.info("Processing login request...")
    try:
        error_message = None
        if request.method == 'POST':
            try:
                username = verify_user()
                if username:
                    logging.info(f"User {username} logged in successfully")
                    response = make_response(redirect('/videos'))
                    response.set_cookie('username', username)
                    return response
                else:
                    error_message = "Invalid username or password, please try again."
                    logging.warning("Login attempt failed - invalid credentials")
            except RedisError as e:
                logging.error(f"Redis error during login verification: {e}")
                error_message = "An error occurred during login. Please try again."
    
        if get_username_cookie() is not None:
            logging.info(f"User {get_username_cookie()} already logged in")
            return make_response(redirect('/videos'))
    
        logging.info("Rendering login page")
        output = env.get_template('login.html.j2').render(request=request, error=error_message)
        return output
    except Exception as e:
        logging.error(f"An error occurred during login: {e}")
        return make_response(redirect('/login'))




def verify_user():
    """
    Verify user credentials against stored data in Redis.

    Returns:
        str: Username if credentials are valid.
        bool: False if credentials are invalid.
    """

    try:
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
    except redis.exceptions.ResponseError as e:
        logging.error(e)
        raise RedisError
    except redis.exceptions.ConnectionError as e:
        logging.error(e)
        raise RedisError
    except json.decoder.JSONDecodeError as e:
        logging.error(e)
    except Exception as e:
        logging.error(e)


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
    response = make_response(redirect('/videos'))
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

def change_password():
    """
    Change the password for the current user.

    Returns:
        None
    """
    username = get_username_cookie()
    user_data = json.loads(redis.get(username).decode('utf-8'))
    user_data['password'] = request.form['new_password']
    redis.set(username, json.dumps(user_data))

def verify_password():
    """
    Verify the current user's password.

    Returns:
        bool: True if the password is correct, otherwise False.
    """
    username = get_username_cookie()
    user_data = json.loads(redis.get(username).decode('utf-8'))
    if user_data['password'] == request.form['old_password']:
        return False
    return True

def password_confirmed():
    """
    Verify that the new password and confirmation match.

    Returns:
        bool: True if the passwords match, otherwise False.
    """
    if request.form['new_password'] == request.form['confirm_password']:
        return False
    return True

@app.route('/settings/<username>', methods=['GET', 'POST'])
def settings(username):
    """ Handle user settings updates.</username>
    GET: Render the settings page.
    POST: Update user password if verification passes.

    Args:
        username (str): The username of the settings to display/modify.

    Returns:
        Response: Renders the settings page if authorized,
                 otherwise redirects to the user's videos page.
    """
    logging.info(f"Processing settings request for user: {username}")
    try:
        error_message = None
        success = None
        if request.method == 'POST':
            try:
                if not password_confirmed():
                    error_message = "New password and confirmation do not match, please try again."
                    logging.warning(f"Password change failed - confirmation mismatch for user: {username}")
                elif not verify_password():
                    error_message = "Incorrect password, please try again."
                    logging.warning(f"Password change failed - incorrect current password for user: {username}")
                else:
                    change_password()
                    success = 'Password changed successfully'
                    logging.info(f"Password successfully changed for user: {username}")
            except RedisError as e:
                logging.error(f"Redis error during password change: {e}")
                error_message = "An error occurred while changing password. Please try again."

        username_cookie = request.cookies.get('username')
        if username_cookie and username == username_cookie:
            try:
                user_data = user(username)
                output = env.get_template('settings.html.j2').render(
                    user=user_data,
                    error=error_message,
                    success=success,
                    request=request
                )
                return output
            except Exception as e:
                logging.error(f"Error rendering settings page: {e}")
                return make_response(redirect(f'/videos/{username}'))
        else:
            logging.warning(f"Unauthorized settings access attempt for user: {username}")
            return make_response(redirect(f'/videos/{username}'))
    except Exception as e:
        logging.error(f"An error occurred in settings: {e}")
        return make_response(redirect(f'/videos/{username}'))

class RedisError(Exception):
    logging.error('Redis error occurred')

if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=5000)
