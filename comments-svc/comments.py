import json
from flask import request
from resources.MicroService import MicroService


class CommentsService(MicroService):
    def __init__(self):
        super().__init__("comments-svc")
        self.app.add_url_rule('/ready', 'ready', self.ready)
        self.app.add_url_rule('/set-comment/<video_id>', 'set-comment', self.set_comment, methods=['POST'])
        self.app.add_url_rule('/get-comment/<video_id>', 'get-comment', self.get_comment, methods=['GET'])
        self.app.add_url_rule('/get-comments', 'get-comments', self.get_comments, methods=['GET'])
        

    def ready(self):
        if self.redis is None:
            self.logger.error("db not ready, comments svc not ready")
            return "db not ready"
        self.logger.info("db ready, comments svc ready")
        self.redis.ping()
        return "ok"
    
    def set_comment(self, video_id):
        try:
            self.logger.info("creating comment from request")
            comment = request.json
            self.logger.info("putting comment in redis")
            self.redis.rpush(f'comments:{video_id}', json.dumps(comment))
            return {"status": "ok"}
        except Exception as e:
            self.logger.error(f"Couldn't set comment: {e}")
    
    def get_comment(self, video_id):
        self.logger.info("getting comment from redis")
        try:
            comments = self.redis.lrange(f'comments:{video_id}', 0, -1)
            if not comments:
                self.logger.info("no comments")
                return {}
            decoded_comments = [comment.decode('utf-8') for comment in comments]
            return json.dumps(decoded_comments)
        except Exception as e:
            self.logger.error(f"Couldn't get comment: {video_id}, error: {e}")
    
    def get_comments(self):
        all_comments = []
        for key in self.redis.scan_iter("comments:*"):
            comments = self.redis.lrange(key, 0, -1)
            for comment in comments:
                all_comments.append(json.loads(comment))
        return all_comments

service = CommentsService()
app = service.app


if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=5000)
