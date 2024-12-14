import json
import logging
import uuid

import redis
import requests

r = redis.Redis(host='localhost', port=6381)

video = {
    "title": "Sample Video",
    "username": "admin",
    "description": "This is a sample video",
    "video_filename": "sample.mp4",
    "thumbnail_filename": "sample.jpg"
}
# unique_id = uuid.uuid4().__str__()
print(json.dumps(video))
print(str(video))
# r.hset('media', uuid.uuid4().__str__(), json.dumps(video))
logging.info("Video uploaded")
requests.post('http://localhost:6543/add-video', json=video, timeout=5)