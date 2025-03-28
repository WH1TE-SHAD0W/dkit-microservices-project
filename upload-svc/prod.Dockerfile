# Use an official Python runtime as a parent image
FROM python:3.9-alpine3.19

# Install ffmpeg and other dependencies
RUN apk add --no-cache ffmpeg libmagic

# Set the working directory in the container
WORKDIR /root/app

# Copy the current directory contents into the container at /root/app
COPY ./upload-svc /root/app

# Ensure the resources directory exists and copy the specific file
COPY /resources /root/app/resources/

# Install any needed packages specified in requirements.txt
RUN pip install --no-cache-dir -r requirements.txt && \
    addgroup -S dockeruser && \
    adduser -S dockeruser -G dockeruser && \
    chown -R dockeruser:dockeruser /root/app

# Make port 5000 available to the world outside this container
EXPOSE 5000

# Define environment variable
ENV FLASK_APP=upload.py

# Run app.py when the container launches
CMD ["flask", "run", "--host=0.0.0.0", "--port=5000"]