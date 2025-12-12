from locust import HttpUser, task, between

class UploadUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        # Simulate login cookie required by /upload
        self.client.cookies.set("username", "test")

    # method to hit videos endpoint
    @task(1)
    def get_videos(self):
        self.client.get("/videos", name="GET /videos")


    @task(2)
    def upload_video(self):
        with open("placeholder.mp4", "rb") as f, open("ImageNotFound.png", "rb") as t:
            files = {
                "video": ("placeholder.mp4", f, "video/mp4"),
                "thumbnail": ("ImageNotFound.png", t, "image/jpeg"),
            }
            data = {"title": "lt", "description": "load"}
            self.client.post("/upload", files=files, data=data, name="POST /upload")