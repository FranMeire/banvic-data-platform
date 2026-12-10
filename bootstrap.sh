#!/bin/bash
set -e
echo "=== 1. VALIDANDO FERRAMENTAS ==="
docker --version && kind --version && kubectl version --client && terraform --version
echo "=== 2. CRIANDO CLUSTER KIND (SE NAO EXISTIR) ==="
kind get clusters | grep -q "banvic-cluster" || kind create cluster --name banvic-cluster --config kind-config.yaml
echo "=== 3. CONSTRUINDO E CARREGANDO IMAGEM DOCKER ==="
docker build -t banvic-airflow:1.0 -f airflow/Dockerfile .
kind load docker-image banvic-airflow:1.0 --name banvic-cluster
echo "=== 4. PROVISIONANDO INFRAESTRUTURA COM TERRAFORM ==="
cd terraform && terraform init && terraform apply -auto-approve && cd ..
echo "=== DEPLOY CONCLUIDO! ==="
kubectl get pods -n banvic-platform
