import json
import logging
import os
import requests
from flask import Flask, request, render_template, redirect, url_for, make_response
from resources.MicroService import MicroService


class ViewService(MicroService):
    def __init__(self):
        super().__init__("view-svc")
        self.app.add_url_rule('/ready', 'ready', self.ready)
        self.app.add_url_rule('/view/<video_id>', 'view', self.view, methods=['GET'])
        self.app.add_url_rule('/view/comment/<video_id>', 'comment', self.comment, methods=['POST'])
        self.VIDEOS_HOST = os.getenv('VIDEOS_HOST', 'videos')
        self.COMMENTS_HOST = os.getenv('COMMENTS_HOST', 'comments')

    def ready(self):
        logging.info("db ready")
        video_dir = f"/root/app/data/videos/"
        if not os.access(video_dir, os.W_OK):
            logging.error(f"Directory not writable: {video_dir}")
            return "Storage directory not accessible", 500
        try:
            requests.get(f'http://{self.VIDEOS_HOST}:5000/healthz')
        except requests.exceptions.RequestException:
            logging.error(f"Couldn't connect to videos svc at {self.VIDEOS_HOST}:5000")
            return "Videos svc not ready", 500
        try:
            requests.get(f'http://{self.COMMENTS_HOST}:5000/healthz')
        except requests.exceptions.RequestException:
            logging.error(f"Couldn't connect to comments svc at {self.COMMENTS_HOST}:5000")
            return "Comments svc not ready", 500

        return "ok"

    def view(self, video_id):
        decoded_comments=[]
        try:
            video_data = requests.get(f'http://{self.VIDEOS_HOST}:5000/get-video/{video_id}').json()
        except requests.exceptions.RequestException:
            logging.error(f"Couldn't get video data for {video_id}")
            return "Video not found", 404
        try:
            comments = requests.get(f'http://{self.COMMENTS_HOST}:5000/get-comment/{video_id}').json()
            if comments:
                for comment in comments:
                    decoded_comments.append(json.loads(comment))
        except requests.exceptions.RequestException:
            logging.error(f"Couldn't get comments for video {video_id}")
        video_url = url_for('static', filename='videos/' + video_data['username'] + '/' + video_data['video_filename'])
        output = env.get_template('view.html.j2').render(
            request=request,
            video=video_data,
            video_url=video_url,
            video_id=video_id,
            comments=decoded_comments)
        return output

    def comment(self, video_id):
        username = request.cookies.get('username')
        if username is None:
            return  make_response(redirect('/login'))
        comment = {"text": request.form['comment']}
        user = request.cookies.get('username')
        comment["user"] = user
        logging.info(f"Comment for {video_id}, {comment}")
        requests.post(f'http://{self.COMMENTS_HOST}:5000/set-comment/{video_id}', json=comment)
        return make_response(redirect(f'/view/{video_id}'))

service = ViewService()
app = service.app

if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=5000)
