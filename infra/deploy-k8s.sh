#!/bin/bash
# Kubernetes deployment script for SSL Certificate Checker

set -e

echo "Deploying cert-checker to Kubernetes..."

# Check if minikube is running
if ! minikube status &> /dev/null; then
    echo "Starting minikube..."
    minikube start
fi

# Enable minikube Docker daemon
echo "Configuring Docker for minikube..."
eval $(minikube docker-env)

echo "Building Docker image..."
cd "$(dirname "$0")"
./build.sh

echo "Applying Kubernetes manifests..."
kubectl apply -f k8s-deployment.yaml
kubectl apply -f k8s-service.yaml

echo "Deployment completed!"
echo ""
echo "To check status:"
echo "  kubectl get pods -l app=cert-checker"
echo "  kubectl logs -l app=cert-checker"
echo ""
echo "To access the web interface:"
echo "  minikube service cert-checker-service"
echo "  # or use port-forward: kubectl port-forward service/cert-checker-service 8080:80"

