# BanVic Data Platform — Arquitetura de Dados & Pipeline ELT

POC de engenharia de dados desenvolvida para a **Certificação Data Engineer e AI (Indicium AI)**, estruturando uma plataforma centralizada, reproduzível e segura para o **Banco Vitória S.A. (BanVic)**.

---

## Arquitetura da Solução

```mermaid
flowchart LR
    subgraph SRC["1. ORIGEM"]
        Z[("banvic_data.zip\n7 CSVs")] --- V["Volume\n/data/input"]
    end
    subgraph IAC["2. INFRA (IaC)"]
        T["Terraform\nK8s"] --> D["Docker\nAirflow + Meltano"]
    end
    subgraph KUBE["3. KUBERNETES (Kind)"]
        S["Secrets\nCredenciais"]
        subgraph AIR["Airflow 2.9 (23 Tasks)"]
            E["extract_banvic_zip"] --> F["7x FileSensor"] --> M["7x Meltano ELT"] --> Q["7x Validação"] --> R["summarize_ingestion"]
        end
        P[("Postgres 15\nraw_banvic")]
        S -.-> AIR
        S -.-> P
        M ==>|"PKs"| P
        Q -.->|"CSV=PG"| P
    end
    SRC ==> E
    IAC ==> KUBE
    style SRC fill:#292524,stroke:#f59e0b,color:#fbbf24
    style IAC fill:#1e1b4b,stroke:#818cf8,color:#c7d2fe
    style KUBE fill:#0f172a,stroke:#38bdf8,color:#7dd3fc
    style AIR fill:#172554,stroke:#60a5fa,color:#93c5fd
    style P fill:#14532d,stroke:#4ade80,color:#dcfce7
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
