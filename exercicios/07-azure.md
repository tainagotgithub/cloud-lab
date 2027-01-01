# Fase 7 — Azure: a mesma app na outra nuvem

**Objetivo:** perceber que os conceitos se repetem e só os nomes mudam.

## ⚠️ Antes de tudo: o relógio dos créditos

O crédito da conta gratuita da Azure vale por **30 dias**. Por isso, **só crie a conta quando você estiver pronta para esta fase** e faça a fase num bloco concentrado. Depois disso sobram alguns serviços grátis por 12 meses, mas a conta precisa virar pay-as-you-go.

O que cobra neste lab: o registry (ACR Basic, diária pequena), os logs (Log Analytics, com cota diária configurada) e os containers (Container Apps com `min_replicas = 0` — escala para zero e não cobra quando ninguém usa).

## Tradução AWS ↔ Azure

Se na AWS o load balancer era o ALB e o orquestrador o ECS, na Azure os nomes mudam mas os papéis são os mesmos:

| AWS | Azure | O papel |
|---|---|---|
| Conta | Assinatura (+ tenant) | quem paga a conta |
| IAM role + OIDC provider | App registration + federated credential | a identidade temporária da CI |
| Política IAM | Role assignment (RBAC) com escopo | a lista do que a identidade pode |
| S3 (state) | Storage account + container | onde o Terraform guarda o state |
| ECR | ACR | o registry de imagens |
| VPC + subnets | gerenciada pela plataforma (dá para trazer a sua VNet) | a rede |
| ECS cluster | Container Apps environment | onde os containers rodam |
| Task + service + ALB | Container App (ingress incluso) | a app + a entrada de tráfego |
| Security group no ALB | `ip_security_restriction` no ingress | o firewall |
| CloudWatch Logs | Log Analytics | os logs |
| AWS Budgets | Cost Management budgets | o alerta de gasto |

**Docs desta fase:** [Terraform — Azure provider](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs) · [Container Apps](https://learn.microsoft.com/azure/container-apps/overview) · [Azure CLI](https://learn.microsoft.com/cli/azure/) · [Kusto (KQL)](https://learn.microsoft.com/azure/data-explorer/kusto/query/)

## 7.1 Conta e acesso

1. Criar a conta, ativar MFA.
2. `az login` e depois `az account show` (o "quem sou eu?" da Azure).

## 7.2 O bootstrap

```bash
cd infra/azure/bootstrap
terraform init
terraform apply \
  -var subscription_id=$(az account show --query id -o tsv) \
  -var github_repo=USUARIO/cloud-lab \
  -var alert_email=VOCE@exemplo.com
terraform output
```

Leia:
- Por que a CI tem `Contributor` **só no resource group da app**, e não na assinatura inteira?
- Por que `shared_access_key_enabled = false` e `admin_enabled = false`? (dica: desliga todos os caminhos de autenticação por chave — só entra identidade)
- Como o Container App baixa a imagem do ACR **sem senha**? (dica: ele tem uma identidade própria — a managed identity + `AcrPull`)

## 7.3 Configurar o GitHub

| Tipo | Nome | Valor |
|---|---|---|
| Variables | `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `TF_STATE_STORAGE_ACCOUNT`, `ACR_NAME`, `ACR_LOGIN_SERVER` | outputs do bootstrap |
| Variable | `AZURE_ENABLED` | `true` |
| Secret | `ALLOWED_CIDRS` | o mesmo da AWS |

## 7.4 Deploy

*Actions → azure → Run workflow → apply*. A URL aparece no resumo do workflow.

Teste: `curl <url>/health`. Repare que a primeira chamada demora. Por quê? (`min_replicas = 0` — a app escala para zero para não cobrar, e subir de novo leva uns segundos. É o *cold start*: economia tem um custo em latência.)

## 7.5 Exercícios

1. **Tabela de equivalências** — num papel, preencha a coluna Azure de cabeça, depois confira com a tabela de cima:

| AWS | Azure (sua resposta) |
|---|---|
| Conta | ? |
| IAM role + OIDC provider | ? |
| Política IAM | ? |
| S3 (state) | ? |
| ECR | ? |
| VPC + subnets | ? |
| ECS cluster | ? |
| Task definition + service + ALB | ? |
| Security group no ALB | ? |
| CloudWatch Logs | ? |
| AWS Budgets | ? |

2. **Logs:** no portal, Log Analytics → Logs:
   ```kusto
   ContainerAppConsoleLogs_CL
   | where Log_s contains "ERROR"
   | order by TimeGenerated desc
   ```
   Compare com o CloudWatch Logs Insights da Fase 6 — mesma ideia, outra linguagem de query.
3. **Escala:** gere carga com `hey` e veja as réplicas subirem (*Revisions and replicas*). Depois de alguns minutos sem tráfego, voltam a zero.
4. **Revisões:** troque `revision_mode` para `Multiple` e faça um deploy canary 80/20 entre duas versões — 80% do tráfego para a estável e 20% para a nova, antes de promover.
5. **Reflexão:** o que foi mais fácil em cada nuvem? O que a Azure abstrai que a AWS deixa você montar na mão, e vice-versa?

## ✅ Fim do lab
Se você chegou até aqui, já tem um portfólio de respeito: repositório com app, infraestrutura como código em duas nuvens, CI/CD com identidades temporárias e observabilidade completa. Próximos passos possíveis: certificação AWS Cloud Practitioner ou AZ-900, e depois EKS/AKS.
