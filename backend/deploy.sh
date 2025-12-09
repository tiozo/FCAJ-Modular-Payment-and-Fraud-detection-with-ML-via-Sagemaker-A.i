#!/bin/bash

echo "Building Docker image..."
docker build -t payment-worker:latest .

echo "Importing image to K3s..."
docker save payment-worker:latest | sudo k3s ctr images import -

echo "Applying K3s manifests..."
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/scylla-deployment.yaml
kubectl apply -f k8s/mongodb-deployment.yaml
kubectl apply -f k8s/temporal-deployment.yaml

echo "Waiting for services to be ready..."
kubectl wait --for=condition=ready pod -l app=scylla -n payment-system --timeout=120s
kubectl wait --for=condition=ready pod -l app=temporal -n payment-system --timeout=120s

echo "Deploying payment worker..."
kubectl apply -f k8s/worker-deployment.yaml

echo "Deployment complete!"
echo "Access Temporal UI at: http://localhost:30080"
echo ""
echo "Check status with:"
echo "  kubectl get pods -n payment-system"
echo ""
echo "View logs with:"
echo "  kubectl logs -f -l app=payment-worker -n payment-system"
