# BanVic Data Platform - Pipeline ELT & Infraestrutura como Código

POC de infraestrutura e pipeline de ingestão de dados desenvolvida para a **Certificação Data Engineer e AI (Indicium AI)**, centralizando os dados do **Banco Vitória S.A. (BanVic)** para eliminar planilhas manuais e habilitar análises de transações por cliente e prevenção de churn.

## Arquitetura da Solução

```mermaid
flowchart LR
    A[(banvic_data.zip\n7 Tabelas CSV)] -->|Volume Mount| B[Cluster Kubernetes Local - Kind]
    subgraph B [banvic-cluster]
        C[Apache Airflow 2.9\nFileSensor & Orquestração] -->|Executa| D[Meltano ELT\ntap-csv -> target-postgres]
        D -->|Carga Idempotente| E[(PostgreSQL 15\nSchema: raw_banvic)]
        F[Kubernetes Secrets] -.->|Credenciais| C
        F -.->|Credenciais| E
    end
    G[Terraform IaC] -->|Provisiona| B
```

## Escolhas Técnicas e Estratégia ELT
* **Infraestrutura como Código (Terraform + Kind):** Provisionamento declarativo e reproduzível do namespace (`banvic-platform`), Secrets, Deployments e Services em Kubernetes local.
* **Segurança (Kubernetes Secrets):** Credenciais do banco gerenciadas via `kubernetes_secret` e injetadas via `env_from`, sem senhas expostas no código.
* **Ingestão ELT (Meltano):** Extração via `tap-csv` e carga via `target-postgres` no schema `raw_banvic` com chaves primárias (`keys`) definidas para garantir **idempotência**.
* **Orquestração e Resiliência (Airflow):** DAG `banvic_elt_ingestion` com `FileSensor`, `retries=3`, extração automática do `.zip` e validação final das 7 tabelas no PostgreSQL.

## Como Executar Localmente
1. `kind create cluster --name banvic-cluster --config kind-config.yaml`
2. `docker build -t banvic-airflow:1.0 -f airflow/Dockerfile . && kind load docker-image banvic-airflow:1.0 --name banvic-cluster`
3. `cd terraform && terraform init && terraform apply -auto-approve && cd ..`
4. `kubectl port-forward -n banvic-platform svc/banvic-airflow 8080:8080`
