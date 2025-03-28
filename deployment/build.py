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

def build_and_push_image(repo, name, dockerfile, context, env, git_tag):
    # Build the image tag in the format: <env>-<git_tag>
    version_tag = f"{env}-{git_tag}"
    image = f"{repo}/{name}"
    full_tag = f"{image}:{version_tag}"

    # Build image with the specified tag
    build_cmd = ["docker", "build", "-f", dockerfile, "-t", full_tag, context]
    logging.info(f"Building {name} with tag: {version_tag}")
    subprocess.run(build_cmd, check=True)

    # Push the image identified by the built tag
    push_cmd = ["docker", "push", full_tag]
    logging.info(f"Pushing {name} with tag: {version_tag}")
    subprocess.run(push_cmd, check=True)

def main():
    parser = argparse.ArgumentParser(description="Build and push Docker images for production.")
    parser.add_argument("--env", help="Specify the environment", default=None)
    parser.add_argument("--repo", help="Specify the repository", default="culak")
    parser.add_argument("--tag", help="Specify the git tag (e.g., v1.1)", required=True)
    args = parser.parse_args()

    project_root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    os.chdir(project_root)

    env, _ = get_build_info(args.env)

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
            build_and_push_image(args.repo, name, dockerfile, context, env, args.tag)
        except subprocess.CalledProcessError as e:
            logging.error(f"Failed to build/push {name}: {e}")
            failed_images.append(name)

    if failed_images:
        logging.error(f"Failed images: {', '.join(failed_images)}")
        sys.exit(1)

    logging.info("All images built and pushed successfully.")

if __name__ == "__main__":
    main()