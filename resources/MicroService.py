import logging
import os
import sys
import time
import redis

from uuid import uuid4
from flask import Flask
from prometheus_flask_exporter import PrometheusMetrics
from jinja2 import Environment, FileSystemLoader


class MicroService:
    """Pre-defined class of a MicroService.
    This class provides a basic structure with metrics, name, and redis_connector attributes.

    Attributes:
        metrics (str): The name of the user.
        name (str): The email of the user.
        redis_connector (str): The password of the person.
    """
    env = Environment(loader=FileSystemLoader(['/usr/app/templates', '/usr/app/resources'], followlinks=True))

    def __init__(self, service_name: str):
        """
        Initializes the MicroService class.

        Args:
            metrics (str)
            name (str)
            redis_connector (str)

        Example:
            user = MicroService("John", "john@doe.com", "password")
        """

        # init flask app
        self.SERVICE_NAME = service_name
        self.app = Flask(__name__, static_url_path='/root/app/data', static_folder='/root/app/data')
        self.app.secret_key = uuid4().hex

        # init prometheus metrics
        self.metrics = PrometheusMetrics(self.app)
        self.metrics.info("app_info", "Application info", service=self.SERVICE_NAME)

        # init redis connection
        self.REDIS_HOST = os.getenv('REDIS_HOST', None)
        if self.REDIS_HOST:
            self.REDIS_PORT = int(os.getenv('REDIS_PORT', 6379))
            self.REDIS_PASSWORD = os.getenv('REDIS_PASS', None)
            self.redis = self.connect_to_redis()
        else:
            self.REDIS_PORT = None
            self.REDIS_PASSWORD = None
            self.redis = None

        # logging
        logging.basicConfig(
            stream=sys.stdout,
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        )
        self.logger = logging.getLogger(self.SERVICE_NAME)

        self.app.add_url_rule('/healthz', 'healthz', self.healthz)


    def connect_to_redis(self):
        while True:
            try:
                redis_client = redis.Redis(host=self.REDIS_HOST, port=self.REDIS_PORT, password=self.REDIS_PASSWORD)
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

    def healthz(self):
        self.app.add_url_rule('/healthz', 'healthz', self.healthz)
        return "ok"

    def ready(self):
        self.app.add_url_rule('/ready', 'ready', self.ready)
        return "ok"

    def __str__(self):
        """
            Returns a string of the MicroService object in a user-readable format.

            Example:
                print(user)
                #User with name: John has email 'john@doe.com'
        """
        return f"MicroService with name: {self.metrics} has email '{self.name}'"

    def __repr__(self):
        """
        Returns a string of the MicroService object in a developer-usable format.
        """
        metrics = getattr(self, "metrics", None)
        name = getattr(self, "name", None)
        redis_connector = getattr(self, "redis_connector", None)
        masked = "***" if redis_connector is not None else None
        return f"MicroService['metrics':{metrics!r}, 'name':{name!r}, 'redis_connector':{masked!r}]"

    def __format__(self, format_spec: str):
        """
            Returns a string of the MicroService object, based on the format provided.

            Example:
                print(user.__format__("simple"))
                #MicroService named: John
        """
        match format_spec.lower():
            case "simple":
                return f"MicroService named: {self.SERVICE_NAME}"
            case _:
                return self.__str__()

    def __eq__(self, other):
        """
            Compares two MicroService objects. Returns True if they are equal.

            Argument:
                other: MicroService object to compare with.

            Example:
                other_user = MicroService("David", "david@dan.com", "password")
                print(user.__eq__(other_user))
                #False
        """
        return self.SERVICE_NAME == other.SERVICE_NAME and self.app == other.app

    def __ne__(self, other):
        """
            Compares two MicroService objects. Returns True if they are not equal.

            Argument:
                other: MicroService object to compare with.

            Example:
                print(user.__ne__(other_user))
                #True
        """
        return self.SERVICE_NAME != other.SERVICE_NAME or self.app != other.app

    def __hash__(self):
        """
            Generates an ID as a string of the MicroService object based on the user attributes.

            Example:
                print(user.__hash__())
                #-9223372036854775808
        """
        return hash(self.SERVICE_NAME)
