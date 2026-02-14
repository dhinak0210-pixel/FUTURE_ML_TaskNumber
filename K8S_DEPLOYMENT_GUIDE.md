# 🧮 KUBERNETES DEPLOYMENT GUIDE

**Goal**: Scale the Luxury Demand Forecasting System to a production-grade Kubernetes cluster (EKS, GKE, AKS, or On-prem).

---

## 🏗️ CLUSTER PRE-REQUISITES

1. **Managed Redis/DB**: For production, it is highly recommended to use managed services (e.g., AWS ElastiCache, Google Cloud SQL) instead of self-hosting in K8s.
2. **Container Registry**: Push your docker image to a registry (DockerHub, ECR, GCR).

---

## 🏗️ INFRASTRUCTURE AS CODE (TERRAFORM)

The system includes a complete Terraform suite to provision a production VPC, EKS Cluster, RDS Postgres, and ElastiCache Redis.

```bash
cd deployment/terraform
terraform init
terraform apply -var="db_password=your_secure_password"
```

## 🚢 HELM DEPLOYMENT

For managed releases and easy updates, use the provided Helm chart.

```bash
# Update kubeconfig to point to your new cluster
aws eks update-kubeconfig --name luxury-intelligence-cluster

# Deploy the application
helm upgrade --install luxury-intelligence ./deployment/helm/luxury-forecasting
```

## 🚀 CI/CD AUTOMATION

A **GitHub Actions** workflow is provided in `.github/workflows/cloud-deploy.yml`. 
Simply push to `main` to:
1.  **Build** and push the production Docker image.
2.  **Provision** or update cloud infrastructure via Terraform.
3.  **Deploy** the latest model to EKS via Helm.

---

## 📈 SCALING STRATEGIES

### **Vertical Scaling**
If you are running large ensemble models (e.g., DeepAR or TFT), increase the resource memory limits in `api-deployment.yaml`:
```yaml
resources:
  limits:
    memory: "4Gi"
    cpu: "2000m"
```

### **Horizontal Scaling**
The included `hpa.yaml` will automatically scale your API from **2 to 10 instances** based on CPU (70%) or Memory (80%) pressure. Use this to handle seasonally high demand (e.g., Black Friday, Holiday Season).

---

## 🔍 OBSERVABILITY IN K8S

*   **Logs**: `kubectl logs -f deployment/luxury-api -n luxury-forecasting`
*   **Status**: `kubectl get pods -n luxury-forecasting`
*   **Metrics**: Prometheus will automatically discover these pods if you have the **Prometheus Operator** installed.

---

## 💎 WHY KUBERNETES FOR LUXURY?
- **High Availability**: If a node fails, K8s restarts your forecaster on a healthy node automatically.
- **Zero-Downtime Updates**: Update your models with "Rolling Updates" so the business never loses prediction capabilities.
- **Cost Optimization**: Scale down at night, scale up during business hours.
