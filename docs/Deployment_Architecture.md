# Deployment Architecture Specification
## AI-Native Enterprise Software Engineering Platform (AI-SEP)

### Document Metadata
* **Version:** 1.0.0
* **Author:** Principal Software Architect
* **Status:** Finalized for Phase 2
* **Date:** July 2, 2026

---

## 1. Production Kubernetes Topology

For commercial SaaS deployments in AWS/Azure/GCP, AI-SEP implements a multi-availability zone (AZ) container orchestration topology running in Amazon EKS (or GKE/AKS):

```
+------------------------------------------------------------------------------------------+
|                                    AWS Cloud VPC                                         |
|  +------------------------------------------------------------------------------------+  |
|  |                          Public Subnet (Multi-AZ)                                  |  |
|  |  +--------------------+   +-----------------------+   +-------------------------+  |  |
|  |  | Route53 DNS Config |   | CloudFront CDN Assets |   | Application Load Balance|  |  |
|  |  +--------------------+   +-----------------------+   +-------------------------+  |  |
|  +-------------------------------------+----------------------------------------------+  |
|                                        |                                                 |
|  +-------------------------------------v----------------------------------------------+  |
|  |                          Private Subnets (Multi-AZ)                                |  |
|  |                                                                                    |  |
|  |  +------------------------------------------------------------------------------+  |  |
|  |  |                            EKS Cluster (v1.28+)                              |  |  |
|  |  |  +------------------+  +--------------------+  +--------------------------+  |  |  |
|  |  |  | Nginx Ingress    |  | core-api-service   |  | ai-review-service        |  |  |  |
|  |  |  | Controller Pods  |  | Replicas (HPA)     |  | Replicas (GPU Group)     |  |  |  |
|  |  |  +--------+---------+  +---------+----------+  +------------+-------------+  |  |  |
|  |  |           |                      |                          |                |  |  |
|  |  |  +--------v---------+            v                          v                |  |  |
|  |  |  | Celery default   |     +------+-------------+   +--------+-------------+  |  |  |
|  |  |  | Workers Pods     |     | Celery qa-runners  |   | Prometheus/Grafana   |  |  |  |
|  |  |  +------------------+     +--------------------+   +----------------------+  |  |  |
|  |  +------------------------------------------------------------------------------+  |  |
|  |                                                                                    |  |
|  |  +------------------------------------------------------------------------------+  |  |
|  |  |                             Isolated Data Subnets                            |  |  |
|  |  |  +-------------------+  +--------------------+  +-------------------------+  |  |  |
|  |  |  | Aurora PostgreSQL |  | MongoDB Atlas      |  | Elasticache Redis       |  |  |  |
|  |  |  | Primary-Replica   |  | Sharded Cluster    |  | Multi-AZ Replication    |  |  |  |
|  |  |  +-------------------+  +--------------------+  +-------------------------+  |  |  |
|  |  +------------------------------------------------------------------------------+  |  |
|  +------------------------------------------------------------------------------------+  |
+------------------------------------------------------------------------------------------+
```

---

## 2. Cluster Node Group Allocations

To optimize compute costs and performance, the EKS cluster uses three distinct node groups:

1. **General Purpose Node Group (`m6i.xlarge` - CPU Optimized)**:
   * **Targets**: Runs Nginx Ingress, `core-api-service` pods, `notification-service` pods, and the monitoring stack (Prometheus/Grafana).
   * **Scaling**: Configured with Kubernetes Horizontal Pod Autoscaler (HPA) to scale between 3 to 10 instances based on CPU utilization > 70%.
2. **GPU Node Group (`g5.2xlarge` - NVIDIA GPU Optimized)**:
   * **Targets**: Runs local `ai-review-service` and local **Ollama** containers running `codegemma` or `llama3` models.
   * **Scaling**: Dynamically provisions instances using Karpenter depending on pending AI queue job workloads.
3. **Execution Node Group (`c6i.2xlarge` - High Memory/Compute)**:
   * **Targets**: Dedicated to execution workers (`celery-qa-runners`). Requires high memory limits to spawn Playwright browser instances and execute concurrent Locust performance tests.

---

## 3. Storage Architecture

* **Persistent Volumes (PV) & Claims (PVC)**: Vector database indices (FAISS) are saved to persistent files. We map these to AWS EFS (Elastic File System) utilizing the EFS CSI Driver, enabling multi-pod read/write access (`ReadWriteMany`).
* **Object Storage**: High-volume file attachments, source code snippets, and exported report packages reside in AWS S3 (or Google Cloud Storage). S3 buckets have Lifecycle Rules configured to transition temporary report exports to Glacier or delete them after 30 days.

---

## 4. Ingress, Load Balancing, and DNS Routing
* **Route 53**: Handles global DNS resolution and routes traffic to CloudFront (for CDN-cached static frontend resources).
* **AWS Application Load Balancer (ALB)**: Routes API traffic down to the internal Kubernetes Nginx Ingress Controller.
* **Nginx Ingress**: Manages path-based routing (e.g. `/api/v1/` to the backend gateway, `/ws/` to the WebSocket channels) and enforces SSL termination using Let's Encrypt certificates managed by cert-manager.
