# Working with Multiple Kubernetes Contexts

This guide explains how to safely use Minikube alongside your existing Kubernetes clusters.

## Overview

Minikube **adds** a new context to your existing `~/.kube/config` file - it doesn't overwrite or delete anything. You can safely switch between contexts.

## Quick Reference

```bash
# See current context
kubectl config current-context

# List all contexts
kubectl config get-contexts

# Switch to minikube
kubectl config use-context manufacturing-assignment

# Switch back to your cluster
kubectl config use-context <your-cluster-name>

# See which cluster you're connected to
kubectl cluster-info
```

## Initial Setup

### 1. Check Your Current Setup
```bash
# Save your current context name
kubectl config current-context > ~/my-original-context.txt

# List all contexts
kubectl config get-contexts
```

### 2. Start Minikube (Safe)
```bash
./setup-minikube.sh
```

This creates a **new** context called `manufacturing-assignment` without touching your existing ones.

### 3. Verify Separation
```bash
# You're now on minikube
kubectl config current-context
# Output: manufacturing-assignment

# See nodes (should be minikube node)
kubectl get nodes
# Output: manufacturing-assignment   Ready   control-plane   1m   v1.28.0
```

## Switching Contexts

### Option 1: kubectl (built-in)
```bash
# Switch to minikube
kubectl config use-context manufacturing-assignment

# Switch back
kubectl config use-context production-cluster
```

### Option 2: kubectx (recommended tool)
```bash
# Install kubectx
brew install kubectx  # macOS
# or https://github.com/ahmetb/kubectx

# Usage
kubectx                           # List contexts
kubectx manufacturing-assignment  # Switch to minikube
kubectx -                        # Switch to previous context
```

### Option 3: Shell Aliases
Add to your `~/.bashrc` or `~/.zshrc`:
```bash
alias kc='kubectl config use-context'
alias kcc='kubectl config current-context'
alias kcl='kubectl config get-contexts'

# Quick switches
alias kc-mini='kubectl config use-context manufacturing-assignment'
alias kc-prod='kubectl config use-context production-cluster'
```

Usage:
```bash
kc-mini    # Switch to minikube
kc-prod    # Switch to production
kcc        # Show current context
```

## Safety Checks

All scripts in this project check the context before running:

```bash
./build.sh    # Automatically switches to manufacturing-assignment
./deploy.sh   # Automatically switches to manufacturing-assignment
make start    # Handles context switching
```

## Viewing Your Kubeconfig

```bash
# View entire config
kubectl config view

# View just contexts
kubectl config get-contexts

# See which file is being used
echo $KUBECONFIG
# If empty, using default: ~/.kube/config
```

## Advanced: Separate KUBECONFIG File

If you want **complete isolation**, use a separate file:

### Setup
```bash
# Create separate directory
mkdir -p ~/.kube/minikube-configs

# Set environment variable
export KUBECONFIG=~/.kube/minikube-configs/config

# Start minikube (uses this config)
minikube start -p manufacturing-assignment --cpus=4 --memory=8192

# All kubectl commands use this config
kubectl get nodes
```

### Helper Function
Add to `~/.bashrc` or `~/.zshrc`:
```bash
use-minikube() {
    export KUBECONFIG=~/.kube/minikube-configs/config
    export PS1="(minikube) $PS1"
    echo "Using Minikube config: $KUBECONFIG"
}

use-default() {
    unset KUBECONFIG
    export PS1="${PS1#(minikube) }"
    echo "Using default config: ~/.kube/config"
}
```

Usage:
```bash
use-minikube   # Switch to minikube config (new terminal session)
use-default    # Switch back to default config
```

## Common Scenarios

### Scenario 1: Working on Assignment
```bash
# Morning: Start working
./setup-minikube.sh        # Sets context to minikube
make start                 # Build and deploy
make logs                  # View logs

# Afternoon: Check production cluster
kubectl config use-context production-cluster
kubectl get pods -n my-app

# Back to assignment
kubectl config use-context manufacturing-assignment
```

### Scenario 2: Multiple Terminal Windows
Each terminal window needs the context set:

**Terminal 1 (Assignment):**
```bash
kubectl config use-context manufacturing-assignment
kubectl logs -f -n manufacturing -l app=http-server
```

**Terminal 2 (Production):**
```bash
kubectl config use-context production-cluster
kubectl get pods -n production
```

### Scenario 3: Accidentally on Wrong Context

**Prevention:**
```bash
# Add context to shell prompt
# Add to ~/.bashrc or ~/.zshrc:
KUBE_PS1='$(kubectl config current-context 2>/dev/null)'
PS1="[\$KUBE_PS1] $PS1"

# Now your prompt shows: [manufacturing-assignment] $
```

**Recovery:**
```bash
# If you accidentally ran commands on wrong cluster
kubectl config current-context    # Check where you are
kubectl config use-context <correct-context>  # Switch
```

## Cleanup

### Remove Minikube Context (Keep Cluster)
```bash
# Stop but keep the cluster
minikube stop -p manufacturing-assignment

# Context remains in kubeconfig for quick restart
minikube start -p manufacturing-assignment
```

### Complete Removal
```bash
# Delete cluster completely
minikube delete -p manufacturing-assignment

# Manually remove context from kubeconfig (optional)
kubectl config delete-context manufacturing-assignment
kubectl config delete-cluster manufacturing-assignment
kubectl config unset users.manufacturing-assignment
```

## Troubleshooting

### "Context not found"
```bash
# List contexts
kubectl config get-contexts

# If manufacturing-assignment missing, recreate it
./setup-minikube.sh
```

### "Cannot connect to cluster"
```bash
# Check minikube status
minikube status -p manufacturing-assignment

# Restart if needed
minikube start -p manufacturing-assignment
```

### "Using wrong cluster!"
```bash
# Double-check before dangerous operations
kubectl config current-context
kubectl get nodes
kubectl cluster-info

# If wrong, switch immediately
kubectl config use-context <correct-context>
```

## Best Practices

1. ✅ **Always check context** before running kubectl commands
2. ✅ **Use context in prompt** for visual confirmation
3. ✅ **Use kubectx** for faster switching
4. ✅ **Separate KUBECONFIG** for high-risk production work
5. ✅ **Test context switching** before production use

## Resources

- [Kubernetes Contexts Documentation](https://kubernetes.io/docs/tasks/access-application-cluster/configure-access-multiple-clusters/)
- [kubectx Tool](https://github.com/ahmetb/kubectx)
- [Minikube Profiles](https://minikube.sigs.k8s.io/docs/commands/profile/)