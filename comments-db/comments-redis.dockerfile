FROM redis:7.2.3-alpine

COPY ./redis.conf /usr/local/etc/redis/redis.conf

# Set default password if not provided
ENV REDIS_PASSWORD=NGm85GpwMxAW7Dgd5kup

# Use environment variable directly in command
CMD [ "sh", "-c", "redis-server /usr/local/etc/redis/redis.conf --requirepass ${REDIS_PASSWORD}" ]