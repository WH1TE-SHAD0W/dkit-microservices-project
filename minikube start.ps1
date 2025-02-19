# Start Minikube
minikube start

# Open the Kubernetes dashboard
minikube dashboard

minikube addons enable ingress

# Create a tunnel to access LoadBalancer services
minikube tunnel