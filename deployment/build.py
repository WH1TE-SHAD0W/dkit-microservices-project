import argparse
import subprocess
import logging
import sys
import os
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def get_build_info(custom_env):
    """Get environment and commit information"""
    try:
        env = custom_env if custom_env else os.environ.get("environment", "production")
        commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"]).strip().decode()
        return env, commit
    except subprocess.CalledProcessError as e:
        logging.error(f"Failed to get build info: {e}")
        sys.exit(1)

def build_and_push_image(repo, name, dockerfile, context, env, commit, timestamp):
    image = f"{repo}/{name}"
    version = f"{env}-{commit}"
    tags = [version, "latest", timestamp]

    # Build image with all tags
    build_cmd = ["docker", "build", "-f", dockerfile]
    for tag in tags:
        build_cmd.extend(["-t", f"{image}:{tag}"])
    build_cmd.append(context)

    logging.info(f"Building {name} with tags: {tags}")
    subprocess.run(build_cmd, check=True)

    # Push each tag
    for tag in tags:
        push_cmd = ["docker", "push", f"{image}:{tag}"]
        logging.info(f"Pushing {name}:{tag}")
        subprocess.run(push_cmd, check=True)

def main():
    parser = argparse.ArgumentParser(description="Build and push Docker images for production.")
    parser.add_argument("--env", help="Specify the environment", default=None)
    parser.add_argument("--repo", help="Specify the repository", default="culak")
    args = parser.parse_args()

    project_root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    os.chdir(project_root)

    env, commit = get_build_info(args.env)
    timestamp = datetime.now().strftime("%Y%m%d")

    if env != "prod":
        logging.warning(f"Not a production environment: {env}")
        return

    images = []
    services = ["auth-svc", "comments-svc", "videos-svc", "upload-svc", "view-svc"]
    dbs = [
        ("auth-db", "users-db", "users-redis.dockerfile"),
        ("comments-db", "comments-db", "comments-redis.dockerfile"),
        ("videos-db", "videos-db", "videos-redis.dockerfile")
    ]

    for service in services:
        service_image = (service, f"{service}/prod.Dockerfile", ".")
        images.append(service_image)

    for image_tag, folder, dockerfile in dbs:
        db_image = (image_tag, f"{folder}/{dockerfile}", f"./{folder}")
        images.append(db_image)

    failed_images = []
    for name, dockerfile, context in images:
        try:
            build_and_push_image(args.repo, name, dockerfile, context, env, commit, timestamp)
        except subprocess.CalledProcessError as e:
            logging.error(f"Failed to build/push {name}: {e}")
            failed_images.append(name)

    if failed_images:
        logging.error(f"Failed images: {', '.join(failed_images)}")
        sys.exit(1)

    logging.info("All images built and pushed successfully.")

if __name__ == "__main__":
    main()