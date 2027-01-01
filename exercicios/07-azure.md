# Fase 7 — Azure: o mesmo container em Container Apps

**Objetivo:** perceber que os conceitos se repetem e só os nomes mudam.

## ⚠️ Antes de tudo: o relógio dos créditos

O crédito da conta gratuita da Azure vale por **30 dias**. Por isso, **só crie a conta quando você estiver pronta para esta fase** e faça a fase num bloco concentrado. Depois disso sobram alguns serviços grátis por 12 meses, mas a conta precisa ser convertida para pay-as-you-go.

O que custa neste lab: ACR Basic (diária fixa, pequena), Log Analytics (por GB, com cota diária de 0.1 GB configurada), Container Apps (com `min_replicas = 0`, fica perto de zero quando ocioso).

## 7.1 Conta e acesso

1. Criar a conta, ativar MFA.
2. `az login` e depois `az account show`

## 7.2 Bootstrap

```bash
cd infra/azure/bootstrap
terraform init
terraform apply \
  -var subscription_id=$(az account show --query id -o tsv) \
  -var github_repo=USUARIO/cloud-lab \
  -var alert_email=ELA@exemplo.com
terraform output
```

Leia:
- Por que a CI tem `Contributor` **só no resource group da app**, e não na assinatura?
- Por que `shared_access_key_enabled = false` no storage e `admin_enabled = false` no ACR?
- Como o Container App puxa imagem do ACR **sem senha**? (identidade gerenciada + `AcrPull`)

## 7.3 Configurar o GitHub

| Tipo | Nome | Valor |
|---|---|---|
| Variables | `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `TF_STATE_STORAGE_ACCOUNT`, `ACR_NAME`, `ACR_LOGIN_SERVER` | outputs do bootstrap |
| Variable | `AZURE_ENABLED` | `true` |
| Secret | `ALLOWED_CIDRS` | o mesmo da AWS |

## 7.4 Deploy

*Actions → azure → Run workflow → apply*. A URL aparece no resumo do workflow.

Teste: `curl <url>/health`. Repare que a primeira chamada demora. Por quê? (`min_replicas = 0`, cold start)

## 7.5 Exercícios

1. **Tabela de equivalências**, preencha:

| AWS | Azure |
|---|---|
| Conta | Assinatura (+ tenant) |
| IAM role + OIDC provider | App registration + federated credential |
| Política IAM | Role assignment (RBAC) com escopo |
| S3 (state) | Storage account + container |
| ECR | ACR |
| VPC + subnets | ? (Container Apps cria uma gerenciada; dá para trazer a sua VNet) |
| ECS cluster | Container Apps environment |
| Task definition + service + ALB | Container App (ingress incluso) |
| Security group no ALB | `ip_security_restriction` no ingress |
| CloudWatch Logs | Log Analytics |
| AWS Budgets | Cost Management budgets |

2. **Logs:** no portal, Log Analytics → Logs:
   ```kusto
   ContainerAppConsoleLogs_CL
   | where Log_s contains "ERROR"
   | order by TimeGenerated desc
   ```
   Compare com o CloudWatch Logs Insights da Fase 6.
3. **Escala:** gere carga com `hey` e veja as réplicas subirem (*Revisions and replicas*). Depois de alguns minutos sem tráfego, elas voltam a zero.
4. **Revisões:** troque `revision_mode` para `Multiple` e faça um canary de 80/20 entre duas versões.
5. **Reflexão:** o que foi mais fácil em cada nuvem? O que a Azure abstrai que a AWS deixa explícito, e vice-versa?

## ✅ Fim do lab
Se você chegou até aqui, já tem material para um portfólio: repositório com app, IaC multi-cloud, CI/CD com OIDC e observabilidade. Próximos passos possíveis: certificação AWS Cloud Practitioner ou AZ-900, e depois EKS/AKS.
