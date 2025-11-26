from locust import HttpUser, task, between

class UploadUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        # Simulate login cookie required by /upload
        self.client.cookies.set("username", "test")

    @task(2)
    def upload_video(self):
        with open("placeholder.mp4", "rb") as f:
            files = {"video": ("placeholder.mp4", f, "video/mp4")}
            data = {"title": "lt", "description": "load"}
            self.client.post("/upload", files=files, data=data, name="POST /upload")