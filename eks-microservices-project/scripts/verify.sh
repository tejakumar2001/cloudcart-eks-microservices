#!/usr/bin/env bash
set -euo pipefail
kubectl get nodes -o wide
kubectl get pods -n cloudcart -o wide
kubectl get svc,ingress -n cloudcart
kubectl rollout status deployment --all -n cloudcart
