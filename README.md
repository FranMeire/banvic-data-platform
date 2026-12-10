# BanVic Data Platform — Arquitetura de Dados & Pipeline ELT

POC de engenharia de dados desenvolvida para a **Certificação Data Engineer e AI (Indicium AI)**, estruturando uma plataforma centralizada, reproduzível e segura para o **Banco Vitória S.A. (BanVic)**.

---

## Arquitetura da Solução

```mermaid
flowchart LR
    subgraph ORIGEM["1. ORIGEM DE DADOS"]
        ZIP[("banvic_data.zip\n(7 Tabelas CSV)")]
        VOL["Host Volume\n/data/input"]
        ZIP --- VOL
    end

    subgraph INFRA["2. INFRAESTRUTURA (IaC)"]
        TF["Terraform\nbanvic-platform"]
        DK["Docker Image\nbanvic-airflow:1.0"]
        TF --> DK
    end

    subgraph K8S["3. KUBERNETES LOCAL (Kind - banvic-cluster)"]
        SEC["K8s Secrets\nCredenciais Seguras"]

        subgraph AF["Apache Airflow 2.9 (Porta 8080)"]
            DAG["DAG: banvic_elt_ingestion (@daily | Retries: 3)"]
            T1["1. FileSensor"] --> T2["2. Unzip"] --> T3["3. Meltano ELT"] --> T4["4. Validação"]
        end

        PG[("PostgreSQL 15\nbanvic_dw.raw_banvic\nPorta: 5432")]

        SEC -.-> AF
        SEC -.-> PG
        T3 ==>|"Idempotente"| PG
        T4 -.->|"COUNT(*)"| PG
    end

    ORIGEM ==> T1
    INFRA ==> K8S

    style ORIGEM fill:#292524,stroke:#f59e0b,stroke-width:2px,color:#fbbf24
    style INFRA fill:#1e1b4b,stroke:#818cf8,stroke-width:2px,color:#c7d2fe
    style K8S fill:#0f172a,stroke:#38bdf8,stroke-width:2px,color:#7dd3fc
    style AF fill:#172554,stroke:#60a5fa,stroke-width:2px,color:#93c5fd
    style ZIP fill:#78350f,stroke:#f59e0b,color:#fef3c7
    style VOL fill:#451a03,stroke:#d97706,color:#fde68a
    style TF fill:#312e81,stroke:#818cf8,color:#e0e7ff
    style DK fill:#1e3a8a,stroke:#3b82f6,color:#dbeafe
    style SEC fill:#7f1d1d,stroke:#f87171,color:#fee2e2
    style DAG fill:#1d4ed8,stroke:#93c5fd,color:#ffffff
    style T1 fill:#065f46,stroke:#34d399,color:#ecfdf5
    style T2 fill:#065f46,stroke:#34d399,color:#ecfdf5
    style T3 fill:#065f46,stroke:#34d399,color:#ecfdf5
    style T4 fill:#065f46,stroke:#34d399,color:#ecfdf5
    style PG fill:#14532d,stroke:#4ade80,stroke-width:2px,color:#dcfce7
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
