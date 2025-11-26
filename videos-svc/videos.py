import json
import logging
import os
import sys
from datetime import time
from prometheus_flask_exporter import PrometheusMetrics
import redis
import uuid
from flask import Flask, request, redirect, url_for, make_response, send_from_directory
from jinja2 import Environment, FileSystemLoader

app = Flask(__name__, static_url_path='/root/app/data', static_folder='/root/app/data')

host = os.getenv('REDIS_HOST', 'videos-db')
port = os.getenv('REDIS_PORT', 6379)
password = os.getenv('REDIS_PASS', 'K53LbReaEPqvB7gHXLkp')


r = redis.Redis(host=host, port=port, password=password)
env = Environment(loader = FileSystemLoader(['/root/app/templates', '/root/app/resources'], followlinks=True))

metrics = PrometheusMetrics(app)
metrics.info("app_info", "Application info", version="1.0.0", service="upload-svc")

SERVICE_NAME = "videos-svc"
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

@app.route('/')
def index():
    """
    Redirect to the videos page.

    Returns:
        Response: A redirect response to the videos page.
    """
    return make_response(redirect(url_for('show_videos')))

def process_videos(media):
    """
    Process video metadata and generate image URLs.

    Args:
        media (dict): A dictionary of video metadata.

    Returns:
        list: A sorted list of processed video metadata.
    """
    images = {}
    logging.info("Parsing video metadata...")
    for uid, video in media.items():
        if video != {}:
            if video['thumbnail_filename'] is None:
                logging.info(f"Video {uid} has no thumbnail, using default image")
                image_url = f'/root/app/data/images/ImageNotFound.png'
            else:
                image_url = f'{app.static_folder}/images/{video["username"]}/{video["thumbnail_filename"]}'
            try:
                images[uid] = {
                    'uid': uid,
                    'title': video['title'],
                    'url': image_url,
                    'author': video['username'],
                    'date_uploaded': video['date_uploaded'],
                }
            except Exception as e:
                logging.error(f"Video metadata error: {e}")
    if images:
        sorted_images = sorted(images.values(), key=lambda item: item['date_uploaded'], reverse=True)
        logging.info(f"Found {len(sorted_images)} images")
        return sorted_images
    logging.info("No images found")
    return []


@app.route('/healthz')
def healthz():
    return "ok"

@app.route('/ready')
def ready():
    if redis is None:
        logging.error("db not ready, videos svc not ready")
        return "db not ready"
    logging.info("db ready, videos svc ready")
    video_dir = f"/root/app/data/videos/"
    if not os.access(video_dir, os.W_OK):
        logging.error(f"Directory not writable: {video_dir}")
        return "Storage directory not accessible", 500
    redis.ping()
    return "ok"

@app.route('/videos')
def show_videos(media=None):
    """
    Display all videos.

    Retrieves all videos from the database, processes them, and renders the videos page.

    Returns:
        Response: The rendered videos page with a list of videos.
    """
    # return query
    logging.info("Retrieving videos...")
    cookie_username = request.cookies.get('username')
    auth = 'Guest' if cookie_username is None else cookie_username
    if media is None:
        logging.info("Retrieving all videos from the database")
        media = get_videos()
    logging.info(f"Found {len(media)} videos, passing into metadata parser")
    sorted_images = process_videos(media)
    output = env.get_template('videos.html.j2').render(images=sorted_images, auth=auth, request=request)
    return output

@app.route('/videos/<username>', methods=['GET'])
def channel(username):
    """
    Display videos for a specific user.

    Retrieves videos for a specific user from the database, processes them, and renders the user's channel page.

    Args:
        username (str): The username of the user whose videos are to be displayed.

    Returns:
        Response: The rendered channel page with a list of the user's videos.
    """
    logging.info(f"Retrieving videos for {username}")
    cookie_username = request.cookies.get('username')
    auth = 'Guest' if cookie_username is None else cookie_username
    logging.info(f"Retrieving videos for {username} from the database")
    channel_videos = user_videos(username)
    sorted_images = process_videos(channel_videos)
    output = env.get_template('channel.html.j2').render(videos=sorted_images, username=username, auth=auth, request=request)
    return output

@app.route('/get-videos', methods=['GET'])
def get_videos()->dict:
    """
    Retrieve all videos from the database.

    Returns:
        dict: A dictionary of all videos with their metadata.
    """
    try:
        data = r.hgetall('media')
        decoded_data = {key.decode('utf-8'): json.loads(value) for key, value in data.items()}
        return decoded_data
    except Exception as e:
        logging.error(f"Couldn't get videos, error: {e}")


@app.route('/get-video/<video_id>', methods=['GET'])
def get_video(video_id)->dict:
    """
    Retrieve a specific video from the database.

    Args:
        video_id (str): The ID of the video to retrieve.

    Returns:
        dict: The metadata of the requested video.
    """
    data = json.loads(r.hget('media', video_id))
    if data is None:
        return {}
    return data

@app.route('/add-video', methods=['POST'])
def add_video():
    """
    Add a new video to the database.

    The video data is expected to be in the request body as JSON.

    Returns:
        dict: A status message indicating the result of the operation.
    """
    try:
        video=request.json
        r.hset('media', uuid.uuid4().__str__(), json.dumps(video))
        return {"status": "ok"}
    except Exception as e:
        logging.error(f"Couldn't add video, error: {e}")


@app.route('/get-videos/<username>', methods=['GET'])
def user_videos(username):
    """
    Retrieve videos for a specific user from the database.

    Args:
        username (str): The username of the user whose videos are to be retrieved.

    Returns:
        dict: A dictionary of the user's videos with their metadata.
    """
    all_videos = get_videos()
    user_videos = {key: value for key, value in all_videos.items() if value.get('username') == username}
    return user_videos

@app.route('/delete-video/<video_id>')
def delete_video(video_id):
    """
    Delete a video from the database.

    Args:
        video_id (str): The ID of the video to delete.

    Returns:
        dict: A status message indicating the result of the operation.
    """
    try:
        logging.info(f"Deleting video {video_id}")
        r.hdel('media', video_id)
        return redirect(url_for('show_videos'))
    except Exception as e:
        logging.error(f"Couldn't delete video, error: {e}")


@app.route('/search', methods=['GET'])
def search():
    """
    Search for videos based on a query.

    The search query is expected to be in the request body as JSON.

    Returns:
        Response: A redirect response to the search results page.
    """
    logging.info("Searching for videos...")
    query = request.args.get('query', '')
    all_videos = get_videos()
    matching_videos = {key: value for key, value in all_videos.items() if query.lower() in value.get('title', '').lower()}
    return show_videos(matching_videos)

if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=5000)
