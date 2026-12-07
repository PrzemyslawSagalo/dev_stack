# Architecture & Deployment

## Project Kick-off Checklist

Core architectural and operational questions to resolve before starting a new project:

- [ ] **Cloud & Account:** Which provider (AWS, GCP, Azure)? Existing client account or new?
- [ ] **Authentication & Authorization:** What is the primary auth model for cloud services (IAM Roles, Workload Identity, Service Accounts)?

## Architecture & Modeling

- **C4 Model:** Use the [C4 model](https://c4model.com/) to model system architecture; author blueprints in [Structurizr](https://structurizr.com/).
- **Diagrams as Code:** Use [Mermaid](https://mermaid.js.org/) for graphs, architecture blueprints, and flowcharts.

## Deployment Strategies

| Deployment Method | Mechanism | Primary Use Case |
| :--- | :--- | :--- |
| **Blue/Green** | Two identical production environments; instantaneous traffic cutover via load balancer or DNS. | Critical systems requiring zero-downtime and instant rollbacks. |
| **Canary** | Incremental traffic routing to the new version validated against metric baselines. | High-scale consumer and SaaS services validating changes under live traffic. |
| **Rolling** | Step-by-step phased replacement across pods or server clusters. | Stateless containerized services with capacity headroom. |
| **Recreate** | Full teardown of the existing version followed by a fresh deploy. | Development/testing environments or breaking database schema shifts. |
