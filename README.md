# BanVic Data Platform — Arquitetura de Dados & Pipeline ELT

POC de engenharia de dados desenvolvida para a **Certificação Data Engineer e AI (Indicium AI)**, estruturando uma plataforma centralizada, reproduzível e segura para o **Banco Vitória S.A. (BanVic)**.

---

## Arquitetura da Solução

```mermaid
flowchart LR
    subgraph ORIGEM["1. ORIGEM DE DADOS (On-Premise Simulado)"]
        ZIP[("banvic_data.zip\n(7 Tabelas CSV)")]
        VOL["Host Volume Mount\n/data/input -> /opt/airflow/data"]
        ZIP --- VOL
    end

    subgraph INFRA["2. INFRAESTRUTURA COMO CÓDIGO"]
        TF["Terraform (IaC)\nNamespace: banvic-platform"]
        DK["Docker Image Customizada\nbanvic-airflow:1.0\n(Airflow 2.9 + Meltano Venv)"]
        TF --> DK
    end

    subgraph K8S["3. CLUSTER KUBERNETES LOCAL (Kind - banvic-cluster)"]
        SEC["Kubernetes Secrets\nbanvic-postgres-secret\n(Credenciais Isoladas)"]
        
        subgraph AF["Apache Airflow 2.9 (Porta 8080)"]
            DAG["DAG: banvic_elt_ingestion\nSchedule: @daily | Retries: 3"]
            T1["1. FileSensor\n(wait_for_banvic_zip)"] --> T2["2. PythonOperator\n(unzip_banvic_data)"]
            T2 --> T3["3. BashOperator\n(Meltano: tap-csv -> target-postgres)"]
            T3 --> T4["4. PythonOperator\n(validate_postgres_tables)"]
        end

        PG[("PostgreSQL 15\nDatabase: banvic_dw\nSchema: raw_banvic\nPorta: 5432")]

        SEC -.->|"env_from"| AF
        SEC -.->|"env_from"| PG
        T3 ==>|"Carga Idempotente (PKs)"| PG
        T4 -.->|"Auditoria COUNT(*)"| PG
    end

    ORIGEM ==>|"Leitura via Volume"| T1
    INFRA ==>|"Provisiona & Deploy"| K8S
```

---

## Princípios Arquiteturais da POC
* **Infraestrutura como Código (IaC):** Todo o ambiente (namespace, secrets, deployments e services) é declarado via Terraform (`terraform/main.tf.json`), garantindo reprodutibilidade total.
* **Isolamento de Dependências:** O Meltano executa dentro de um ambiente virtual Python dedicado (`/opt/airflow/meltano_venv`) dentro da imagem Docker, evitando conflitos de bibliotecas com o Apache Airflow.
* **Segurança e Zero Credenciais Expostas:** Senhas do PostgreSQL são gerenciadas via `terraform.tfvars` (ignorado no `.gitignore`) e injetadas nos containers via `Kubernetes Secrets`.
* **Idempotência e Resiliência:** O `target-postgres` utiliza as chaves primárias de cada entidade (`cod_agencia`, `cod_cliente`, `num_conta`, `cod_proposta`, `cod_transacao`, etc.) para evitar duplicação em reexecuções, combinado com `retries=3` no Airflow.

---

## Entidades Ingeridas (`schema: raw_banvic`)

| Tabela | Chave Primária | Registros Carregados | Descrição de Negócio |
| :--- | :--- | :---: | :--- |
| `agencias` | `cod_agencia` | 10 | Unidades físicas e digitais do BanVic |
| `clientes` | `cod_cliente` | 998 | Base cadastral de clientes |
| `colaboradores` | `cod_colaborador` | 100 | Equipe interna do banco |
| `colaborador_agencia` | `cod_colaborador, cod_agencia` | 100 | Vínculo entre colaboradores e agências |
| `contas` | `num_conta` | 999 | Contas correntes e saldos dos clientes |
| `propostas_credito` | `cod_proposta` | 2.000 | Histórico de solicitações de crédito |
| `transacoes` | `cod_transacao` | 71.999 | Movimentações financeiras (base para análise de churn) |

---

## Como Executar Localmente

1. **Criar o cluster Kubernetes local com mapeamento de volume:**
   ```bash
   kind create cluster --name banvic-cluster --config kind-config.yaml
   ```
2. **Construir a imagem Docker customizada e carregar no Kind:**
   ```bash
   docker build -t banvic-airflow:1.0 -f airflow/Dockerfile .
   kind load docker-image banvic-airflow:1.0 --name banvic-cluster
   ```
3. **Provisionar infraestrutura e secrets via Terraform:**
   ```bash
   cd terraform && terraform init && terraform apply -auto-approve && cd ..
   ```
4. **Acessar o Airflow e executar a DAG `banvic_elt_ingestion`:**
   ```bash
   kubectl port-forward -n banvic-platform svc/banvic-airflow 8080:8080
   ```
5. **Validar ambiente e volumetria via script automatizado:**
   ```bash
   ./verify.sh
   ```
