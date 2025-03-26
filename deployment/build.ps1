Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope agimus

# Set the context to the root of the repository
cd ..

# Build service images from root Dockerfiles
docker build -t culak/auth-svc:v1.0 -f auth-svc/prod.Dockerfile .
docker build -t culak/comments-svc:v1.0 -f comments-svc/prod.Dockerfile .
docker build -t culak/videos-svc:v1.0 -f videos-svc/prod.Dockerfile .
docker build -t culak/upload-svc:v1.0 -f uplaod-svc/prod.Dockerfile .
docker build -t culak/view-svc:v1.0 -f view-svc/prod.Dockerfile .

# Build gateway image for AKS
docker build -t culak/nginx-gateway-docker:v1.0 -f gateway/nginx.Dockerfile .
docker build -t culak/nginx-gateway-aks:v1.0 -f deployment/prod/ingress/nginx.Dockerfile .

# Build Redis images from subdirectories
docker build -t culak/auth-db:v1.0 -f users-db/users-redis.dockerfile ./users-db
docker build -t culak/comments-db:v1.0 -f comments-db/comments-redis.dockerfile ./comments-db
docker build -t culak/videos-db:v1.0 -f videos-db/videos-redis.dockerfile ./videos-db

# Push service images
docker image push culak/auth-svc:v1.0
docker image push culak/comments-svc:v1.0
docker image push culak/videos-svc:v1.0
docker image push culak/upload-svc:v1.0
docker image push culak/view-svc:v1.0

# Push gateway image
docker image push culak/nginx-gateway-docker:v1.0
docker image push culak/nginx-gateway-aks:v1.0

# Push Redis images
docker image push culak/auth-db:v1.0
docker image push culak/comments-db:v1.0
docker image push culak/videos-db:v1.0