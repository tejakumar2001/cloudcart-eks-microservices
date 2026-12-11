#!/usr/bin/env bash
set -euo pipefail
REGION=ap-south-1
for service in frontend user-service product-service order-service payment-service notification-service; do
  aws ecr describe-repositories --repository-names "$service" --region "$REGION" >/dev/null 2>&1 || \
    aws ecr create-repository --repository-name "$service" --image-scanning-configuration scanOnPush=true --encryption-configuration encryptionType=AES256 --region "$REGION"
done
