# Use the official Nginx image as a parent image
FROM nginx:latest

# Copy the nginx.conf file into the container at /etc/nginx/nginx.conf
COPY /deployment/prod/ingress/nginx.conf /etc/nginx/nginx.conf

# Expose port 80 to the outside world
EXPOSE 80

# Start Nginx when the container launches
CMD ["nginx", "-g", "daemon off;"]

