# Fase 6 — AWS: ECS Fargate com Terraform

**Objetivo:** o mesmo container rodando atrás de um load balancer na AWS, com a infraestrutura 100% em código e o deploy pela CI.

## ⚠️ Antes de tudo: custo

- Conta nova da AWS = plano Free com créditos por até 6 meses. **Não entre em nenhuma AWS Organization**: isso converte a conta para paga e os créditos somem.
- O que custa neste lab: ALB (por hora), Fargate (por hora por task), IPv4 público (por hora por IP), CloudWatch Logs. Com créditos, uma tarde de lab sai por centavos. Esquecer ligado por um mês já não.
- **Regra de ouro:** terminou a sessão, `destroy`. O workflow `nightly-destroy` é só a rede de segurança.

## 6.1 Conta e acesso (console, ~40 min)

1. Criar a conta e ativar **MFA no usuário root**. Depois disso o root não é mais usado.
2. Ativar o **IAM Identity Center** e criar um usuário para você com permission set `AdministratorAccess` (é a sua conta, só para o lab).
3. `aws configure sso`, depois `aws sso login` e `aws sts get-caller-identity`.

**Pergunta:** por que não criar um IAM user com access key? (veja as dicas da própria AWS sobre chaves vazadas)

## 6.2 Bootstrap (uma vez só)

```bash
cd infra/aws/bootstrap
terraform init
terraform plan -var github_repo=USUARIO/cloud-lab -var alert_email=ELA@exemplo.com
terraform apply -var github_repo=USUARIO/cloud-lab -var alert_email=ELA@exemplo.com
terraform output
```

Leia o `main.tf`, **especialmente a trust policy da role**:
- O que impede **outro** repositório do GitHub de assumir essa role?
- Por que a CI só pode criar roles com prefixo `cloud-lab-ecs-*`?

Confirme o e-mail de inscrição do AWS Budgets que vai chegar.

## 6.3 Configurar o GitHub

*Settings → Secrets and variables → Actions*:

| Tipo | Nome | Valor |
|---|---|---|
| Variable | `AWS_ROLE_ARN` | output `github_role_arn` |
| Variable | `TF_STATE_BUCKET` | output `state_bucket` |
| Variable | `ECR_REPOSITORY_URL` | output `ecr_repository_url` |
| Variable | `AWS_ENABLED` | `true` |
| Secret | `ALLOWED_CIDRS` | `["SEU.IP.PUBLICO/32"]` (`curl ifconfig.me`) |

> IP residencial muda de vez em quando. Se a API parar de responder com timeout, atualize o secret e rode `apply` de novo. Vira um ótimo cenário de troubleshooting.

## 6.4 Primeiro deploy pela máquina (para entender)

```bash
cd infra/aws/app
cp terraform.tfvars.example terraform.tfvars   # preencha allowed_cidrs
# build e push manual da imagem:
aws ecr get-login-password | docker login --username AWS --password-stdin <ECR_URL>
docker build -t <ECR_URL>:local-1 ../../../app && docker push <ECR_URL>:local-1
# ajuste image no tfvars
terraform init -backend-config="bucket=<STATE_BUCKET>"
terraform plan    # LEIA o plan inteiro: quantos recursos? quais?
terraform apply
curl $(terraform output -raw url)/health
```

Depois explore no console: ECS → cluster → service → tasks → logs; EC2 → Target Groups → targets *healthy*; CloudWatch Logs `/ecs/cloud-lab`.

Finalize com `terraform destroy`.

## 6.5 Deploy pela CI (o jeito "de verdade")

*Actions → aws → Run workflow → apply*. Depois abra um PR mudando `desired_count` e veja o `plan` rodar sozinho.

## 6.6 Exercícios

1. **Desenhar** a arquitetura (VPC, subnets, IGW, ALB, SGs, tasks) antes de olhar qualquer diagrama pronto.
2. **Rastrear um pacote:** do seu `curl` até o container. Quais security groups ele atravessa? Por que a task aceita tráfego só do SG do ALB?
3. **Circuit breaker:** mude o health check do target group para `/nao-existe`, faça deploy e veja o ECS fazer rollback sozinho.
4. **Logs:** gere erros com `/error` e encontre no CloudWatch Logs Insights:
   `fields @timestamp, @message | filter @message like /ERROR/ | sort @timestamp desc`
5. **Observabilidade:** ligue `container_insights = true`, compare com o dashboard do Grafana local e discuta o que tem e o que falta.
6. **Produção de verdade:** redesenhe com subnets privadas + NAT Gateway (ou VPC endpoints) + HTTPS via ACM. Use o [AWS Pricing Calculator](https://calculator.aws/) para estimar o custo mensal de cada versão.
7. **Bônus:** trocar Fargate por ECS on EC2 (capacity provider + Auto Scaling Group). Quais as diferenças operacionais?

## ✅ Pronto quando você conseguir
- explicar o `terraform plan` linha a linha
- explicar por que a CI não tem access key
- derrubar e recriar o ambiente inteiro sem ajuda
