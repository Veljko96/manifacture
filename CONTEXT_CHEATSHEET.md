# Kubernetes Context Cheat Sheet

Quick reference for managing multiple Kubernetes contexts.

## Essential Commands

```bash
# Show current context
kubectl config current-context

# List all contexts
kubectl config get-contexts

# Switch context
kubectl config use-context <context-name>

# Switch to minikube
kubectl config use-context manufacturing-assignment

# Verify you're on the right cluster
kubectl get nodes
kubectl cluster-info
```

## Before Running Commands

**Always check which cluster you're on:**
```bash
kubectl config current-context
```

## Shell Aliases (Add to ~/.bashrc or ~/.zshrc)

```bash
# Context shortcuts
alias kc='kubectl config use-context'
alias kcc='kubectl config current-context'
alias kcl='kubectl config get-contexts'

# Quick switches
alias kc-mini='kubectl config use-context manufacturing-assignment'
alias kc-work='kubectl config use-context <your-work-cluster>'

# Safety check before dangerous operations
alias k='kubectl config current-context && kubectl'
```

## Visual Indicators

### Option 1: Show context in prompt
```bash
# Add to ~/.bashrc or ~/.zshrc
export PS1='[\$(kubectl config current-context)] \$ '
# Result: [manufacturing-assignment] $
```

### Option 2: Use kubectx + kube-ps1
```bash
# Install
brew install kubectx

# Add to ~/.zshrc
source "/usr/local/opt/kube-ps1/share/kube-ps1.sh"
PS1='$(kube_ps1)'$PS1
```

## Project-Specific Commands

```bash
# Setup minikube
make setup

# Check which context you're using
make context

# Start working (auto-switches to minikube)
make start

# When done, switch back
kubectl config use-context <your-original-context>
```

## Safety Checklist

Before running kubectl commands:
- [ ] Check current context: `kubectl config current-context`
- [ ] Verify cluster: `kubectl get nodes`
- [ ] Confirm namespace: `kubectl config view --minify | grep namespace`

## Emergency: "I'm on the wrong cluster!"

```bash
# STOP immediately
# Check where you are
kubectl config current-context
kubectl get nodes

# Switch to correct context
kubectl config use-context <correct-context>

# Verify
kubectl config current-context
```

## Minikube-Specific

```bash
# Start minikube (creates/uses manufacturing-assignment context)
./setup-minikube.sh

# Check minikube status
minikube status -p manufacturing-assignment

# Stop minikube (context remains for quick restart)
minikube stop -p manufacturing-assignment

# Delete minikube completely
minikube delete -p manufacturing-assignment
```

## Common Patterns

### Pattern 1: Quick Task
```bash
kc-mini                    # Switch to minikube
kubectl get pods -n manufacturing
kc-work                    # Switch back
```

### Pattern 2: Long Session
```bash
# Terminal 1 (Minikube)
kubectl config use-context manufacturing-assignment
kubectl logs -f -n manufacturing -l app=http-server

# Terminal 2 (Your cluster)
kubectl config use-context production
kubectl get pods
```

### Pattern 3: Script Safety
```bash
#!/bin/bash
EXPECTED_CONTEXT="manufacturing-assignment"
CURRENT_CONTEXT=$(kubectl config current-context)

if [[ "$CURRENT_CONTEXT" != "$EXPECTED_CONTEXT" ]]; then
    echo "Wrong context! Expected: $EXPECTED_CONTEXT, Got: $CURRENT_CONTEXT"
    exit 1
fi

# Safe to run commands now
kubectl apply -f manifest.yaml
```

## Troubleshooting

### Context doesn't exist
```bash
# List available contexts
kubectl config get-contexts

# Recreate minikube context
./setup-minikube.sh
```

### Can't connect to cluster
```bash
# Check minikube status
minikube status -p manufacturing-assignment

# Restart if needed
minikube start -p manufacturing-assignment
```

### Wrong cluster still showing
```bash
# Force context switch
kubectl config use-context manufacturing-assignment

# Verify
kubectl config current-context
kubectl cluster-info
```

## Resources

- Full guide: [KUBECONFIG_GUIDE.md](KUBECONFIG_GUIDE.md)
- kubectx tool: https://github.com/ahmetb/kubectx
- Kubernetes docs: https://kubernetes.io/docs/tasks/access-application-cluster/configure-access-multiple-clusters/