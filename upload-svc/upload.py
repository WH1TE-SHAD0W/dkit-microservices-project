import os
import random
from datetime import datetime
from flask import Flask, request, render_template, redirect, url_for, make_response
from jinja2 import Environment, FileSystemLoader
from moviepy import VideoFileClip
import requests

from resources.MicroService import MicroService


class UploadService(MicroService):
    def __init__(self):
        super().__init__("upload-svc")
        self.VIDEOS_HOST = os.environ.get('VIDEOS_HOST', 'videos')
        self.app.add_url_rule('/ready', 'ready', self.ready)
        self.app.add_url_rule('/upload', 'upload', self.upload, methods=['GET', 'POST'])

    def ready(self):
        video_dir = f"/root/app/data/videos/"
        if not os.access(video_dir, os.W_OK):
            self.logger.error(f"Directory not writable: {video_dir}")
            return "Storage directory not accessible", 500
        try:
            requests.get(f'http://{self.VIDEOS_HOST}:5000/healthz')
        except requests.exceptions.RequestException:
            self.logger.error(f"Couldn't connect to videos svc at {self.VIDEOS_HOST}:5000")
            return "Videos svc not ready", 500
        return "ok"

    def upload(self):
        try:
            username = request.cookies.get('username')
            if username is None:
                self.logger.info('No username cookie, redirecting to login')
                return make_response(redirect('/login'))

            if request.method == 'POST':
                try:
                    video_file = request.files.get('video')
                    thumbnail_file = request.files.get('thumbnail')

                    if not video_file:
                        self.logger.error("No video file provided")
                        return "No video file provided", 400

                    upload_data = {
                        "title": request.form.get('title', ''),
                        "username": username,
                        "description": request.form.get('description', ''),
                        "video_filename": video_file.filename,
                        "thumbnail_filename": thumbnail_file.filename if thumbnail_file else None,
                        "date_uploaded": datetime.now().isoformat()
                    }

                    video_dir = f"/root/app/data/videos/{username}"
                    image_dir = f"/root/app/data/images/{username}"

                    try:
                        os.makedirs(video_dir, exist_ok=True)
                        os.makedirs(image_dir, exist_ok=True)
                    except OSError as e:
                        self.logger.error(f"Failed to create directories: {e}")
                        return "Failed to create storage directories", 500

                    video_path = os.path.join(video_dir, video_file.filename)
                    try:
                        video_file.save(video_path)
                    except Exception as e:
                        self.logger.error(f"Failed to save video file: {e}")
                        return "Failed to save video file", 500

                    if thumbnail_file:
                        try:
                            thumbnail_file.save(os.path.join(image_dir, thumbnail_file.filename))
                        except Exception as e:
                            self.logger.error(f"Failed to save thumbnail: {e}")
                            return "Failed to save thumbnail", 500
                    else:
                        try:
                            thumbnail_path = os.path.join(image_dir, f"{os.path.splitext(video_file.filename)[0]}.png")
                            self.generate_thumbnail(video_path, thumbnail_path)
                            upload_data["thumbnail_filename"] = os.path.basename(thumbnail_path)
                        except Exception as e:
                            self.logger.error(f"Failed to generate thumbnail: {e}")
                            return "Failed to generate thumbnail", 500

                    try:
                        response = requests.post(f'http://{self.VIDEOS_HOST}:5000/add-video', json=upload_data, timeout=5)
                        response.raise_for_status()
                    except requests.exceptions.RequestException as e:
                        self.logger.error(f"Failed to notify videos service: {e}")
                        return "Failed to process upload", 500

                    self.logger.info("Video uploaded successfully")
                    return make_response(redirect('/videos'))

                except Exception as e:
                    self.logger.error(f"Upload error: {e}")
                    return "Upload failed", 500

            self.logger.info("GET request, loading upload page")
            output = self.env.get_template('upload.html.j2').render(request=request)
            return output

        except Exception as e:
            self.logger.error(f"Unexpected error in upload: {e}")
            return "Internal server error", 500

    @staticmethod
    def generate_thumbnail(self, video_path, thumbnail_path):
        self.logger.info(f"Generating thumbnail for {video_path}")
        try:
            with VideoFileClip(video_path) as video:
                duration = video.duration or 1
                random_time = random.uniform(0, duration)
                self.logger.info(f"Random time for thumbnail: {random_time}")
                video.save_frame(thumbnail_path, t=random_time)
                self.logger.info(f"Thumbnail generated at {thumbnail_path}")
        except Exception as e:
            self.logger.exception(f"Couldn't generate thumbnail for {video_path} -> {thumbnail_path}: {e}")
            raise

service = UploadService()
app = service.app

if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=5000)
