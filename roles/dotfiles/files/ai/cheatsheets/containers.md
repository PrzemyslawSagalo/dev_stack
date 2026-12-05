# Containers & OpenShift (`docker`, `podman` & `oc`)

Runbook for Docker and Podman container inspection, daemon recovery, and OpenShift image registry workflows.

> **Rootless Execution:** Prefer rootless namespaces or Podman user sockets over running container daemons as root.

## Container Runtime Inspection & Management

### Docker

```bash
# Inspect disk usage across images, containers, and build cache
docker system df
docker system df -v

# Live resource utilization snapshot
docker stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}"

# Container process table and bidirectional file copy
docker top <container_id_or_name>
docker cp ./config.json <container_id>:/app/config.json
docker cp <container_id>:/var/log/app.log ./app.log
```

### Podman

```bash
# Inspect disk usage across images, containers, and build cache
podman system df
podman system df -v

# Live resource utilization snapshot (rootless compatible)
podman stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}"

# Container process table and bidirectional file copy
podman top <container_id_or_name>
podman cp ./config.json <container_id>:/app/config.json
podman cp <container_id>:/var/log/app.log ./app.log
```

## Incident Recovery & Lifecycle

1. **Check Host Disk & Inodes:** Inspect root partition space (`df -h`) and overlay2/volume usage.
2. **Prune Stale Build Cache Safely:** Keep active image layers intact while removing older BuildKit cache:
   ```bash
   docker builder prune -a --filter "until=24h"
   ```
3. **Verify Daemon Socket Health:**
   ```bash
   systemctl status docker
   ```

## OpenShift CLI (`oc`) Registry Workflows

### 1. Cluster Authentication

```bash
oc login --server=<cluster-api-url> --token=<auth-token>
```

### 2. Private / Self-Signed Registry Configuration

If the internal OpenShift image registry route uses an internal enterprise certificate, configure `/etc/docker/daemon.json` and restart Docker:

```json
{
  "insecure-registries": [
    "default-route-openshift-image-registry.<cluster-domain>.com"
  ]
}
```

```bash
systemctl daemon-reload
systemctl restart docker
```

### 3. Registry Login via Active `oc` Session

```bash
docker login -u openshift -p "$(oc whoami -t)" default-route-openshift-image-registry.<cluster-domain>.com
```
