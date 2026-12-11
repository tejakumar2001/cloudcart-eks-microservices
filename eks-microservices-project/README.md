# CloudCart: AWS EKS FastAPI Microservices

A learning/portfolio reference implementation for AWS Mumbai (`ap-south-1`): six FastAPI services, Docker, ECR, EKS Managed Node Groups, GitHub Actions CI, Argo CD GitOps CD, ALB ingress, HPA, Prometheus/Grafana, Fluent Bit/CloudWatch, Trivy and Secrets Manager integration.

> **Important scope:** This repository is a runnable application and deployment baseline, not a fully audited production system. The demo APIs use static in-memory data; payment is simulated and must never process real payment details. RDS, authentication, durable messaging, backups, WAF, private-only cluster access, multi-account separation and operational policies are deliberate follow-on hardening tasks. Never store credentials in Git.

## 0. Naming and prerequisites

Defaults: cluster `cloudcart-eks`, region `ap-south-1`, namespace `cloudcart`, Git branch `main`. Use AWS CloudShell or a workstation with AWS CLI v2, kubectl compatible with the cluster minor version, Docker, Helm, Git and Kustomize. Confirm identity: `aws sts get-caller-identity`. Use an administrative deployment role only for bootstrap; do not use root credentials.

## Phase 1 – Application development (start here)

Six services are in `services/`: `frontend`, `user-service`, `product-service`, `order-service`, `payment-service`, `notification-service`. Each has a Dockerfile, pinned Python dependencies, tests, `/healthz` and `/readyz`. The frontend calls the other five through relative paths.

Local test (run from repository root):

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
for d in services/*; do (cd "$d" && pip install -r requirements-dev.txt && PYTHONPATH=. pytest -q); done
```

Build and run one service: `docker build -t user-service:local services/user-service && docker run --rm -p 8000:8000 user-service:local`; test `http://localhost:8000/healthz` and `/users`. Build all images with a loop over `services/*`. Frontend local preview needs the services available at matching relative paths; Kubernetes ingress provides that routing.

## Phase 2 – GitHub

1. Create a private GitHub repository, e.g. `cloudcart-eks-microservices`; push this project to branch `main`.
2. Keep application source and GitOps manifests in this same repo for a compact demo. In a larger organization, split them into separate repositories.
3. Protect `main`: require pull requests, passing tests and review. Pin third-party Actions to reviewed commit SHAs in a hardened production workflow; this sample uses version tags for readability.
4. GitHub Actions needs repository variables/secrets: `AWS_GITHUB_ACTIONS_ROLE_ARN` and `AWS_ACCOUNT_ID`. The role ARN is a GitHub Actions secret; account ID is not secret but can be a variable.

## Phase 3 – AWS networking, IAM and EKS (Console-first)

### VPC

In VPC Console > Your VPCs > Create VPC, create a VPC with at least two AZs. Use public subnets for ALB and private subnets for nodes across at least two AZs. Enable DNS resolution and DNS hostnames. Associate public subnets with an Internet Gateway route (`0.0.0.0/0`). Associate private subnet route tables with NAT Gateway egress. For production resilience, one NAT Gateway per AZ is preferred but costs more; a single NAT is a cheaper lab compromise with an AZ dependency. Add subnet tags: public `kubernetes.io/role/elb=1`; private `kubernetes.io/role/internal-elb=1`; tag both with `kubernetes.io/cluster/cloudcart-eks=shared`. Ensure subnets have sufficient free IP addresses; VPC CNI consumes VPC IPs for pods.

### IAM roles

Create a cluster role trusted by `eks.amazonaws.com` with `AmazonEKSClusterPolicy`. Create a node role trusted by `ec2.amazonaws.com` with `AmazonEKSWorkerNodePolicy` and `AmazonEC2ContainerRegistryPullOnly` (or `AmazonEC2ContainerRegistryReadOnly` if required by your account setup). Attach VPC CNI permissions to the VPC CNI add-on's dedicated Pod Identity/IRSA role rather than broadly to the node role. Create separate workload roles for AWS Load Balancer Controller, External Secrets and any S3 access.

### EKS cluster

EKS Console > Clusters > Create cluster. Select Custom configuration (not Auto Mode), name `cloudcart-eks`, choose a supported Kubernetes version available in Mumbai, choose the cluster IAM role, enable control-plane logging for api/audit/authenticator/controllerManager/scheduler as appropriate for budget, and select your VPC/private and public subnets. For a cost-aware portfolio setup, enable public API endpoint restricted to your trusted office/home IP and private endpoint access; for production use private endpoint access via VPN/Direct Connect/bastion/CloudShell-in-VPC and restrict public access. Create cluster and wait for `ACTIVE`.

### Managed node group

EKS > cluster > Compute > Add node group. Use node role, private subnets only, On-Demand `t3.large` or `m6i.large` as a starting point (verify workload fit and region availability), desired 2, min 2, max 4, disk 30–50 GiB gp3. Two nodes across AZs are a learning baseline, not a high-availability guarantee. For lower cost use a smaller instance only after checking memory requests and pod density. Consider Spot only for fault-tolerant non-critical workloads.

### Connect

From CloudShell or your workstation: `aws eks update-kubeconfig --region ap-south-1 --name cloudcart-eks`; then `kubectl get nodes`. Ensure the IAM principal has an EKS access entry and Kubernetes access policy/RBAC permissions.

## Phase 4 – EKS add-ons

EKS Console > cluster > Add-ons: verify/install VPC CNI, CoreDNS, kube-proxy, EBS CSI driver, and EKS Pod Identity Agent (if using Pod Identity). Manage add-on versions compatible with the chosen Kubernetes version. Enable cluster OIDC provider if using IRSA. Create a Pod Identity association or IRSA role for the VPC CNI add-on and attach `AmazonEKS_CNI_Policy`; remove that policy from node role after verifying CNI role works. EBS CSI needs its AWS-managed CSI policy on a dedicated role. Install Metrics Server (not always an EKS managed add-on) using its official release manifest/Helm and verify `kubectl top nodes`.

## Phase 5 – ECR

Create six private ECR repositories named exactly after services. Console: ECR > Private registry > Repositories > Create repository; enable scan on push and encryption. Or run `bash scripts/create-ecr-repositories.sh`. Record account ID: `aws sts get-caller-identity --query Account --output text`. Update `deploy/overlays/prod/kustomization.yaml` replacing `ACCOUNT_ID`.

## Phase 6 – GitHub Actions OIDC CI

Create an IAM OIDC provider for `https://token.actions.githubusercontent.com` (audience `sts.amazonaws.com`). Create role trust policy restricted to your exact GitHub organization/repository and branch `main`, e.g. `repo:ORG/REPO:ref:refs/heads/main`. Grant only ECR push actions for the six named repositories (`ecr:GetAuthorizationToken` on `*`; layer upload/check/put image actions scoped to repository ARNs). Add role ARN and account ID as GitHub Actions secret/variable. Workflow `.github/workflows/ci.yaml` tests, builds, scans CRITICAL/HIGH vulnerabilities with Trivy and pushes SHA-tagged images. A scan failure blocks deployment. Tune vulnerability exceptions only through documented, time-bound review.

Note: the sample workflow builds all six services on every service change for clarity. Optimize with path filters/change detection later. The workflow pushes image tags and commits the new Kustomize image tags to the same repository; Argo CD then syncs.

## Phase 7 – Argo CD and Kubernetes deployment

For a self-managed Argo CD installation, run `kubectl create namespace argocd` then `kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml`; production should pin a reviewed release tag instead of `stable`, use HA mode when justified, and secure access. Alternatively use the managed EKS Argo CD capability if your account has AWS IAM Identity Center configured and the capability is available in your region. The managed capability has distinct prerequisites and setup; do not apply the self-managed install steps to it. For the self-managed option, follow upstream Argo CD install docs and secure its UI (private access/SSO; do not expose the admin service publicly).

Update `argocd/application.yaml` with your GitHub repository URL. For a private repo, configure repository credentials in Argo CD using a fine-scoped read-only deploy key or supported secret integration. Apply: `kubectl apply -f argocd/application.yaml`. Verify `argocd app get cloudcart-prod` (CLI) or Argo CD UI. The app syncs `deploy/overlays/prod`; auto-sync, prune and self-heal are enabled. Check `kubectl get pods -n cloudcart`.

## Phase 8 – ALB, DNS and HTTPS

Create a dedicated IAM role for AWS Load Balancer Controller using the official AWS policy for the controller version and bind it with EKS Pod Identity or IRSA. Install controller via Helm with cluster name, region `ap-south-1`, and VPC ID. Example CloudShell workflow after creating the controller IAM role and associating it through IRSA/Pod Identity (replace values):

```bash
helm repo add eks https://aws.github.io/eks-charts
helm repo update
helm upgrade --install aws-load-balancer-controller eks/aws-load-balancer-controller \
  -n kube-system --set clusterName=cloudcart-eks \
  --set region=ap-south-1 --set vpcId=YOUR_VPC_ID \
  --set serviceAccount.create=false \
  --set serviceAccount.name=aws-load-balancer-controller
```

The service account must already be annotated for IRSA or have a Pod Identity association with the controller role. Obtain the exact IAM policy JSON matching the controller release from the AWS Load Balancer Controller installation guide; do not use a broad administrator policy. Ensure public subnets carry the ELB role tag and have at least two AZs. The ingress manifest currently creates HTTP listener 80 for initial smoke testing only. Before production, add an ACM certificate ARN, HTTPS 443 listener, redirect 80 to 443, Route 53 alias record, WAF if needed, access logs and appropriate security groups. Do not leave customer traffic on plain HTTP.

## Phase 9 – Observability, security and secrets

Install `kube-prometheus-stack` via Helm in `monitoring` namespace for Prometheus, Grafana, Alertmanager and kube-state-metrics:

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
kubectl create namespace monitoring
helm upgrade --install monitoring prometheus-community/kube-prometheus-stack -n monitoring \
  --set grafana.adminPassword='CHANGE-THIS-IMMEDIATELY' \
  --set prometheus.prometheusSpec.retention=7d
```

For real use, store Grafana credentials in a secret manager rather than command history, and configure persistent volumes/retention deliberately. Keep Grafana internal (port-forward/VPN/SSO proxy); change default credentials and configure persistent storage if retaining dashboards. Install Fluent Bit using AWS for Fluent Bit/CloudWatch container insights guidance, with a dedicated IAM role; verify log groups and retention in CloudWatch. Enable EKS control-plane logs.

Install External Secrets Operator and configure its service account with a least-privilege IAM role. Create a Secrets Manager secret and a Kubernetes `SecretStore`/`ExternalSecret` for applications that need credentials. Never commit plaintext Kubernetes Secret manifests. Network policies require a network policy-capable CNI/configuration; validate enforcement before relying on them. Add Kyverno policies for non-root, no privileged containers, required resource requests/limits and approved registries.

## Phase 10 – Autoscaling, deployment safety and validation

Metrics Server enables the HPA manifests in `deploy/base/*-hpa.yaml`. Verify `kubectl get hpa -n cloudcart` and `kubectl top pods -n cloudcart`. For node scaling, choose one: Cluster Autoscaler for managed node groups, or Karpenter with its required node IAM role/Pod Identity and EC2NodeClass/NodePool configuration. This guide starts with Cluster Autoscaler as a simpler managed-node-group fit; do not install both for the same capacity pool. Set min/max node group limits and budgets.

Validation: open ALB DNS from `kubectl get ingress -n cloudcart`; check `/`, `/users/users`, `/products/products`, `/orders/orders`, `/payments/payments`, `/notifications/notifications`. Check Argo CD app health, deployment rollouts, HPA and CloudWatch logs. Roll back by reverting the GitOps image tag commit; Argo CD reconciles the previous desired version.

## Cost controls

EKS control-plane hourly charges continue while cluster exists. EC2 nodes, EBS, NAT Gateways, ALB, public IPv4 addresses, CloudWatch ingestion/storage, ECR storage and RDS are additional. Use two small On-Demand nodes for the initial demo; schedule non-production shutdown/deletion when not in use; set CloudWatch retention; avoid installing every optional add-on; use VPC endpoints only after comparing endpoint charges against NAT traffic; clean up ALBs, EBS volumes and NAT Gateways after deleting workloads. A one-NAT design reduces cost but weakens AZ independence.

## Troubleshooting quick checks

```bash
kubectl get nodes -o wide
kubectl get pods -A
kubectl describe pod POD -n cloudcart
kubectl logs deploy/user-service -n cloudcart --tail=100
kubectl get events -n cloudcart --sort-by=.lastTimestamp
kubectl get ingress -n cloudcart
kubectl get hpa -n cloudcart
kubectl top nodes
kubectl top pods -n cloudcart
aws eks describe-cluster --name cloudcart-eks --region ap-south-1
```

Common causes: `ImagePullBackOff` = wrong ECR URI/tag or node pull policy/permissions; `Pending` = insufficient CPU/memory, subnet/IP shortage or node selectors; ALB not created = controller IAM/Pod Identity, subnet tags, ingress class or security group; HPA `<unknown>` = Metrics Server unavailable or resource requests absent; Argo OutOfSync = wrong repo/path/branch or repository credentials.

## Cleanup (avoid ongoing charges)

1. Delete Argo CD application and application workloads: `kubectl delete -f argocd/application.yaml` (or delete the Application from Argo CD).
2. Delete the EKS managed node group, then delete the EKS cluster.
3. Delete ALBs/target groups, EBS volumes, NAT Gateways and Elastic IPs; delete RDS only if created and data is no longer needed.
4. Delete ECR repositories and CloudWatch log groups if no longer required.
5. Delete VPC only after dependent resources are removed.

## Official references

- EKS console + managed node group getting started: https://docs.aws.amazon.com/eks/latest/userguide/getting-started-console.html
- EKS add-ons: https://docs.aws.amazon.com/eks/latest/userguide/eks-add-ons.html
- AWS Load Balancer Controller: https://docs.aws.amazon.com/eks/latest/userguide/aws-load-balancer-controller.html
- GitHub OIDC with AWS: https://docs.github.com/actions/security-for-github-actions/security-hardening-your-deployments/configuring-openid-connect-in-amazon-web-services
- Argo CD on EKS: https://docs.aws.amazon.com/eks/latest/userguide/argocd.html
- Argo CD install: https://argo-cd.readthedocs.io/en/stable/getting_started/
