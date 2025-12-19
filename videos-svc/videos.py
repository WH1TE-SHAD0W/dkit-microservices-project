import json
import os
import redis
import uuid
from flask import  request, redirect, url_for, make_response

from resources.MicroService import MicroService

class VideosService(MicroService):
    def __init__(self):
        super().__init__("videos-svc")
        self.app.add_url_rule('/ready', 'ready', self.ready)
        self.app.add_url_rule('/videos', 'videos', self.show_videos)
        self.app.add_url_rule('/videos/<username>', 'channel', self.channel)
        self.app.add_url_rule('/get-videos', 'get-videos', self.get_videos)
        self.app.add_url_rule('/get-video/<video_id>', 'get-video', self.get_video)
        self.app.add_url_rule('/add-video', 'add-video', self.add_video)
        self.app.add_url_rule('/get-videos/<username>', 'get-videos-by-user', self.user_videos)
        self.app.add_url_rule('/delete-video/<video_id>', 'delete-video', self.delete_video)
        self.app.add_url_rule('/search', 'search', self.search)
        self.app.add_url_rule('/', 'index', self.index)


    def index(self):
        """
        Redirect to the videos page.

        Returns:
            Response: A redirect response to the videos page.
        """
        return make_response(redirect(url_for('show_videos')))

    def process_videos(self, media):
        """
        Process video metadata and generate image URLs.

        Args:
            media (dict): A dictionary of video metadata.

        Returns:
            list: A sorted list of processed video metadata.
        """
        images = {}
        self.logger.info("Parsing video metadata...")
        for uid, video in media.items():
            if video != {}:
                if video['thumbnail_filename'] is None:
                    self.logger.info(f"Video {uid} has no thumbnail, using default image")
                    image_url = f'/root/app/data/images/ImageNotFound.png'
                else:
                    image_url = f'{self.app.static_folder}/images/{video["username"]}/{video["thumbnail_filename"]}'
                try:
                    images[uid] = {
                        'uid': uid,
                        'title': video['title'],
                        'url': image_url,
                        'author': video['username'],
                        'date_uploaded': video['date_uploaded'],
                    }
                except Exception as e:
                    self.logger.error(f"Video metadata error: {e}")
        if images:
            sorted_images = sorted(images.values(), key=lambda item: item['date_uploaded'], reverse=True)
            self.logger.info(f"Found {len(sorted_images)} images")
            return sorted_images
        self.logger.info("No images found")
        return []


    def ready(self):
        if redis is None:
            self.logger.error("db not ready, videos svc not ready")
            return "db not ready"
        self.logger.info("db ready, videos svc ready")
        video_dir = f"/root/app/data/videos/"
        if not os.access(video_dir, os.W_OK):
            self.logger.error(f"Directory not writable: {video_dir}")
            return "Storage directory not accessible", 500
        redis.ping()
        return "ok"

    def show_videos(self, media=None):
        """
        Display all videos.

        Retrieves all videos from the database, processes them, and renders the videos page.

        Returns:
            Response: The rendered videos page with a list of videos.
        """
        # return query
        self.logger.info("Retrieving videos...")
        cookie_username = request.cookies.get('username')
        auth = 'Guest' if cookie_username is None else cookie_username
        if media is None:
            self.logger.info("Retrieving all videos from the database")
            media = self.get_videos()
        self.logger.info(f"Found {len(media)} videos, passing into metadata parser")
        sorted_images = self.process_videos(media)
        output = self.env.get_template('videos.html.j2').render(images=sorted_images, auth=auth, request=request)
        return output

    def channel(self, username):
        """
        Display videos for a specific user.

        Retrieves videos for a specific user from the database, processes them, and renders the user's channel page.

        Args:
            username (str): The username of the user whose videos are to be displayed.

        Returns:
            Response: The rendered channel page with a list of the user's videos.
        """
        self.logger.info(f"Retrieving videos for {username}")
        cookie_username = request.cookies.get('username')
        auth = 'Guest' if cookie_username is None else cookie_username
        self.logger.info(f"Retrieving videos for {username} from the database")
        channel_videos = self.user_videos(username)
        sorted_images = self.process_videos(channel_videos)
        output = self.env.get_template('channel.html.j2').render(videos=sorted_images, username=username, auth=auth, request=request)
        return output

    def get_videos(self)->dict:
        """
        Retrieve all videos from the database.

        Returns:
            dict: A dictionary of all videos with their metadata.
        """
        try:
            data = self.redis.hgetall('media')
            decoded_data = {key.decode('utf-8'): json.loads(value) for key, value in data.items()}
            return decoded_data
        except Exception as e:
            self.logger.error(f"Couldn't get videos, error: {e}")


    def get_video(self, video_id)->dict:
        """
        Retrieve a specific video from the database.

        Args:
            video_id (str): The ID of the video to retrieve.

        Returns:
            dict: The metadata of the requested video.
        """
        data = json.loads(self.redis.hget('media', video_id))
        if data is None:
            return {}
        return data

    def add_video(self):
        """
        Add a new video to the database.

        The video data is expected to be in the request body as JSON.

        Returns:
            dict: A status message indicating the result of the operation.
        """
        try:
            video=request.json
            self.redis.hset('media', uuid.uuid4().__str__(), json.dumps(video))
            return {"status": "ok"}
        except Exception as e:
            self.logger.error(f"Couldn't add video, error: {e}")


    def user_videos(self, username):
        """
        Retrieve videos for a specific user from the database.

        Args:
            username (str): The username of the user whose videos are to be retrieved.

        Returns:
            dict: A dictionary of the user's videos with their metadata.
        """
        all_videos = self.get_videos()
        user_videos = {key: value for key, value in all_videos.items() if value.get('username') == username}
        return user_videos

    def delete_video(self, video_id):
        """
        Delete a video from the database.

        Args:
            video_id (str): The ID of the video to delete.

        Returns:
            dict: A status message indicating the result of the operation.
        """
        try:
            self.logger.info(f"Deleting video {video_id}")
            self.redis.hdel('media', video_id)
            return redirect(url_for('show_videos'))
        except Exception as e:
            self.logger.error(f"Couldn't delete video, error: {e}")


    def search(self):
        """
        Search for videos based on a query.

        The search query is expected to be in the request body as JSON.

        Returns:
            Response: A redirect response to the search results page.
        """
        self.logger.info("Searching for videos...")
        query = request.args.get('query', '')
        all_videos = self.get_videos()
        matching_videos = {key: value for key, value in all_videos.items() if query.lower() in value.get('title', '').lower()}
        return self.show_videos(matching_videos)

service = VideosService()
app = service.app

if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=5000)
