FastAPI Microservices with RabbitMQ
A complete microservices architecture with FastAPI, RabbitMQ for async messaging, HTTP for sync communication, Docker, and Kubernetes with AWS ELB integration.

Architecture
User Service (Port 8000): Manages users and initiates orders
Order Service (Port 8001): Processes orders both synchronously and asynchronously
RabbitMQ: Message broker for async communication
Project Structure
.
├── user_service/
│   └── main.py
├── order_service/
│   └── main.py
├── kubernetes/
│   ├── namespace.yaml
│   ├── rabbitmq.yaml
│   ├── user-service.yaml
│   ├── order-service.yaml
│   └── ingress-alb.yaml
├── Dockerfile.user
├── Dockerfile.order
├── docker-compose.yml
├── requirements.txt
└── README.md
Features
Synchronous Communication (HTTP)
Direct HTTP calls between services
Immediate response
Used for: Creating users, fetching data
Asynchronous Communication (RabbitMQ)
Message queue-based communication
Non-blocking operations
Used for: Processing orders in background
Local Development with Docker
Prerequisites
Docker and Docker Compose installed
Run Services
bash
# Build and start all services
docker-compose up --build

# Run in detached mode
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
Access Services
User Service: http://localhost:8000/docs
Order Service: http://localhost:8001/docs
RabbitMQ Management: http://localhost:15672 (guest/guest)
API Examples
Create a User
bash
curl -X POST "http://localhost:8000/users" \
  -H "Content-Type: application/json" \
  -d '{
    "id": 1,
    "name": "John Doe",
    "email": "john@example.com"
  }'
Get User
bash
curl "http://localhost:8000/users/1"
Create Order (Synchronous)
bash
curl -X POST "http://localhost:8000/users/1/orders/sync?product=laptop&quantity=2"
Create Order (Asynchronous via RabbitMQ)
bash
curl -X POST "http://localhost:8000/users/1/orders/async?product=phone&quantity=1"
Get All Orders
bash
curl "http://localhost:8001/orders"
Kubernetes Deployment
Prerequisites
Kubernetes cluster (EKS recommended for AWS)
kubectl configured
AWS Load Balancer Controller installed (for ALB/NLB)
Build and Push Docker Images
bash
# Build images
docker build -f Dockerfile.user -t your-registry/user-service:latest .
docker build -f Dockerfile.order -t your-registry/order-service:latest .

# Push to registry
docker push your-registry/user-service:latest
docker push your-registry/order-service:latest
Deploy to Kubernetes
bash
# Create namespace
kubectl apply -f kubernetes/namespace.yaml

# Deploy RabbitMQ
kubectl apply -f kubernetes/rabbitmq.yaml

# Deploy services
kubectl apply -f kubernetes/user-service.yaml
kubectl apply -f kubernetes/order-service.yaml

# Deploy ingress (optional - for single ALB)
kubectl apply -f kubernetes/ingress-alb.yaml
Check Deployment Status
bash
# Check pods
kubectl get pods -n microservices

# Check services
kubectl get svc -n microservices

# Get Load Balancer URLs
kubectl get svc user-service -n microservices -o jsonpath='{.status.loadBalancer.ingress[0].hostname}'
kubectl get svc order-service -n microservices -o jsonpath='{.status.loadBalancer.ingress[0].hostname}'

# Check ingress
kubectl get ingress -n microservices
AWS ELB Integration
Network Load Balancer (NLB)
The services are configured with type: LoadBalancer which creates AWS NLB automatically:

Low latency
Handles millions of requests per second
Static IP addresses
Best for TCP/UDP traffic
Application Load Balancer (ALB)
Using the ingress configuration with AWS Load Balancer Controller:

Path-based routing
Host-based routing
WebSocket support
Better for HTTP/HTTPS traffic
Install AWS Load Balancer Controller
bash
# Add IAM policy
curl -o iam_policy.json https://raw.githubusercontent.com/kubernetes-sigs/aws-load-balancer-controller/v2.6.0/docs/install/iam_policy.json

aws iam create-policy \
    --policy-name AWSLoadBalancerControllerIAMPolicy \
    --policy-document file://iam_policy.json

# Install using Helm
helm repo add eks https://aws.github.io/eks-charts
helm repo update

helm install aws-load-balancer-controller eks/aws-load-balancer-controller \
  -n kube-system \
  --set clusterName=your-cluster-name \
  --set serviceAccount.create=true \
  --set serviceAccount.name=aws-load-balancer-controller
Monitoring
View Logs
bash
# Docker
docker-compose logs -f user-service
docker-compose logs -f order-service

# Kubernetes
kubectl logs -f deployment/user-service -n microservices
kubectl logs -f deployment/order-service -n microservices
Health Checks
bash
# User Service
curl http://<load-balancer-url>/health

# Order Service
curl http://<load-balancer-url>/health
Scaling
Docker Compose
bash
docker-compose up --scale user-service=3 --scale order-service=3
Kubernetes
bash
kubectl scale deployment user-service --replicas=5 -n microservices
kubectl scale deployment order-service --replicas=5 -n microservices

# Auto-scaling
kubectl autoscale deployment user-service --cpu-percent=70 --min=3 --max=10 -n microservices
Production Considerations
Security
Use secrets for RabbitMQ credentials
Enable TLS/SSL
Use private subnets for internal services
Persistence
Add persistent volumes for RabbitMQ
Use managed database (RDS) instead of in-memory storage
Monitoring
Add Prometheus and Grafana
Configure CloudWatch for AWS
Set up alerts
High Availability
Deploy RabbitMQ cluster
Multiple replicas across availability zones
Use RDS Multi-AZ
CI/CD
Automate builds with GitHub Actions/GitLab CI
Implement rolling updates
Add integration tests
Troubleshooting
RabbitMQ Connection Issues
bash
# Check RabbitMQ is running
docker ps | grep rabbitmq
kubectl get pods -n microservices | grep rabbitmq

# Check RabbitMQ logs
docker logs rabbitmq
kubectl logs -n microservices deployment/rabbitmq
Service Discovery Issues
bash
# Test connectivity between services
kubectl exec -it deployment/user-service -n microservices -- curl http://order-service/health
Load Balancer Issues
bash
# Check LB status
kubectl describe svc user-service -n microservices

# Check ingress events
kubectl describe ingress microservices-ingress -n microservices
License
MIT

