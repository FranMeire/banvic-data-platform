#!/bin/bash
echo "=== 1. VERIFICANDO PODS E SECRETS NO KUBERNETES ==="
kubectl get pods,secrets -n banvic-platform
echo ""
echo "=== 2. VERIFICANDO TABELAS E VOLUMETRIA NO POSTGRESQL (SCHEMA: raw_banvic) ==="
kubectl exec -n banvic-platform deployment/banvic-postgres -- psql -U banvic_admin -d banvic_dw -c "SELECT table_name, (xpath('/row/cnt/text()', xml_count))[1]::text::int AS total_linhas FROM (SELECT table_name, query_to_xml(format('SELECT count(*) AS cnt FROM raw_banvic.%I', table_name), false, true, '') AS xml_count FROM information_schema.tables WHERE table_schema = 'raw_banvic') t ORDER BY table_name;"
