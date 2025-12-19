import json

from flask import request, make_response, redirect

from resources.MicroService import MicroService


class AuthService(MicroService):
    def __init__(self):
        super().__init__("auth-svc")
        self.app.add_url_rule('/ready', 'ready', self.ready)
        self.app.add_url_rule('/register', 'register', self.register, methods=['GET', 'POST'])
        self.app.add_url_rule('/login', 'login', self.login, methods=['GET', 'POST'])
        self.app.add_url_rule('/logout', 'logout', self.logout, methods=['GET'])
        self.app.add_url_rule('/get-user/<username>', 'user', self.user, methods=['GET'])
        self.app.add_url_rule('/settings/<username>', 'settings', self.settings, methods=['GET', 'POST'])

    def ready(self):
        if self.redis is None:
            self.logger.error("db not ready, auth svc not ready")
            return "db not ready"
        self.redis.ping()
        self.logger.info("db ready")
        return "ok"

    def register(self):
        """
        Handle user registration.

        GET: Render the registration page.
        POST: Register the user and set a cookie if successful.

        Returns:
            Response: Redirects to the videos page if registration is successful,
                      otherwise renders the registration page with an error message.
        """
        self.logger.info("Registering user...")
        try:
            error_message=None
            if request.method == 'POST':
                user = {
                    "username": request.form['Username'],
                    "password": request.form['Password']
                }
                try:
                    self.logger.info(f"Verifying user username: {user['username']}")
                    verification = self.verify_user_db(user['username'])
                    if verification:
                        error_message = verification
                    else:
                        try:
                            self.add_user(user)
                        except RedisError as e:
                            self.logger.error(f"Error adding user to database {e}")
                        response = make_response(redirect('/videos'))
                        self.logger.info(f"Setting cookie for user {user['username']}")
                        response.set_cookie('username', user['username'])
                        return response
                except RedisError as e:
                    self.logger.error(f"Error verifying user in database {e}")
            if self.get_username_cookie() is not None:
                self.logger.info(f"User {self.get_username_cookie()} registered.")
                return make_response(redirect('/videos'))
            self.logger.info(f"Rendering registration page.")
            output = self.env.get_template('register.html.j2').render(request=request, error=error_message)
            return output
        except Exception as e:
            self.logger.error(f"An error occurred during registration: {e}")
            return make_response(redirect('/register'))


    def verify_user_db(self, username):
        """
        Verify if a username already exists in the Redis database.

        Args:
            username (str): The username to check.

        Returns:
            str: Error message if the username exists, otherwise False.
        """
        try:
            self.logger.info(f"Verifying username: {username} from database.")
            if self.redis.get(username) is not None:
                error_message = "Username already exists, please try again."
                return error_message
            return False
        except self.redis.exceptions.ResponseError as e:
            self.logger.error(e)
            raise RedisError
        except self.redis.exceptions.ConnectionError as e:
            self.logger.error(e)
            raise RedisError


    def add_user(self, user):
        """
        Add a new user to the Redis database.

        Args:
            user (dict): A dictionary containing the user's username and password.

        Returns:
            None
        """
        try:
            self.logger.info(f"Adding user: {user['username']} to database.")
            user_json = json.dumps(user)
            self.redis.set(user['username'], user_json)
        except self.redis.exceptions.ResponseError as e:
            self.logger.error(e)
            raise RedisError
        except self.redis.exceptions.ConnectionError as e:
            self.logger.error(e)
            raise RedisError


    def login(self):
        """ Handle user login.
        GET: Render the login page.
        POST: Verify user credentials and set a cookie if valid.

        Returns:
            Response: Redirects to the videos page if login is successful,
                      otherwise renders the login page with an error message.
        """
        self.logger.info("Processing login request...")
        try:
            error_message = None
            if request.method == 'POST':
                try:
                    username = self.verify_user()
                    if username:
                        self.logger.info(f"User {username} logged in successfully")
                        response = make_response(redirect('/videos'))
                        response.set_cookie('username', username)
                        return response
                    else:
                        error_message = "Invalid username or password, please try again."
                        self.logger.warning("Login attempt failed - invalid credentials")
                except RedisError as e:
                    self.logger.error(f"Redis error during login verification: {e}")
                    error_message = "An error occurred during login. Please try again."

            if self.get_username_cookie() is not None:
                self.logger.info(f"User {self.get_username_cookie()} already logged in")
                return make_response(redirect('/videos'))

            self.logger.info("Rendering login page")
            output = self.env.get_template('login.html.j2').render(request=request, error=error_message)
            return output
        except Exception as e:
            self.logger.error(f"An error occurred during login: {e}")
            return make_response(redirect('/login'))




    def verify_user(self):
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
            stored_user = self.redis.get(credentials_input['username'])
            if stored_user is None:
                return False
            else:
                stored_user = json.loads(stored_user.decode('utf-8'))
            if stored_user['username'] != credentials_input['username']:
                return False
            if stored_user['password'] != credentials_input['password']:
                return False
            return credentials_input['username']
        except self.redis.exceptions.ResponseError as e:
            self.logger.error(e)
            raise RedisError
        except self.redis.exceptions.ConnectionError as e:
            self.logger.error(e)
            raise RedisError
        except json.decoder.JSONDecodeError as e:
            self.logger.error(e)
        except Exception as e:
            self.logger.error(e)


    @staticmethod
    def get_username_cookie():
        """
        Retrieve the username from the request cookies.

        Returns:
            str: Username if present in cookies, otherwise None.
        """
        username = request.cookies.get('username')
        return username

    def logout(self):
        """
        Handle user logout by deleting the username cookie.

        Returns:
            Response: Redirects to the videos page.
        """
        response = make_response(redirect('/videos'))
        response.delete_cookie('username')
        return response

    def user(self, username):
        """
        Retrieve user data from Redis.

        Args:
            username (str): The username to retrieve data for.

        Returns:
            dict: User data if username is provided, otherwise an empty dictionary.
        """
        if username is None:
            return {}
        user = json.loads(self.redis.get(username).decode('utf-8'))
        return user

    def change_password(self):
        """
        Change the password for the current user.

        Returns:
            None
        """
        username = self.get_username_cookie()
        user_data = json.loads(self.redis.get(username).decode('utf-8'))
        user_data['password'] = request.form['new_password']
        self.redis.set(username, json.dumps(user_data))

    def verify_password(self):
        """
        Verify the current user's password.

        Returns:
            bool: True if the password is correct, otherwise False.
        """
        username = self.get_username_cookie()
        user_data = json.loads(self.redis.get(username).decode('utf-8'))
        if user_data['password'] == request.form['old_password']:
            return False
        return True

    @staticmethod
    def password_confirmed():
        """
        Verify that the new password and confirmation match.

        Returns:
            bool: True if the passwords match, otherwise False.
        """
        if request.form['new_password'] == request.form['confirm_password']:
            return False
        return True

    def settings(self, username):
        """ Handle user settings updates.</username>
        GET: Render the settings page.
        POST: Update user password if verification passes.

        Args:
            username (str): The username of the settings to display/modify.

        Returns:
            Response: Renders the settings page if authorized,
                     otherwise redirects to the user's videos page.
        """
        self.logger.info(f"Processing settings request for user: {username}")
        try:
            error_message = None
            success = None
            if request.method == 'POST':
                try:
                    if not self.password_confirmed():
                        error_message = "New password and confirmation do not match, please try again."
                        self.logger.warning(f"Password change failed - confirmation mismatch for user: {username}")
                    elif not self.verify_password():
                        error_message = "Incorrect password, please try again."
                        self.logger.warning(f"Password change failed - incorrect current password for user: {username}")
                    else:
                        self.change_password()
                        success = 'Password changed successfully'
                        self.logger.info(f"Password successfully changed for user: {username}")
                except RedisError as e:
                    self.logger.error(f"Redis error during password change: {e}")
                    error_message = "An error occurred while changing password. Please try again."

            username_cookie = request.cookies.get('username')
            if username_cookie and username == username_cookie:
                try:
                    user_data = self.user(username)
                    output = self.env.get_template('settings.html.j2').render(
                        user=user_data,
                        error=error_message,
                        success=success,
                        request=request
                    )
                    return output
                except Exception as e:
                    self.logger.error(f"Error rendering settings page: {e}")
                    return make_response(redirect(f'/videos/{username}'))
            else:
                self.logger.warning(f"Unauthorized settings access attempt for user: {username}")
                return make_response(redirect(f'/videos/{username}'))
        except Exception as e:
            self.logger.error(f"An error occurred in settings: {e}")
            return make_response(redirect(f'/videos/{username}'))

class RedisError(Exception):
    import logging
    logging.error('Redis error occurred')


service = AuthService()
app = service.app

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
