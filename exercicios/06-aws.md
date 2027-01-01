# Fase 6 — AWS: a app rodando na nuvem

**Objetivo:** o mesmo container rodando atrás de um load balancer na AWS, com toda a infraestrutura definida em código (Terraform) e o deploy feito pela CI.

## ⚠️ Antes de tudo: o custo

- Conta nova da AWS = créditos por até 6 meses no plano gratuito. **Não vincule a conta a uma AWS Organization**: isso a converte para paga e os créditos somem.
- O que cobra neste lab: o load balancer (ALB, por hora), as tasks (Fargate, por hora), o IP público e os logs (CloudWatch). Com créditos, uma tarde de uso sai por centavos. Esquecer ligado por um mês, não.
- **Regra de ouro:** acabou a sessão, destrua tudo (`destroy`). O workflow `nightly-destroy` é a rede de segurança, não o plano.

## Termos novos da fase

| Termo | O que é | Pense como |
|---|---|---|
| **Terraform** | você descreve a infra num arquivo, ele provisiona | a planta da obra que se executa sozinha |
| **VPC** | a rede isolada com suas subnets | o terreno cercado na nuvem |
| **ALB** | o load balancer que recebe as requisições e distribui | a portaria do prédio |
| **ECS/Fargate** | o serviço que roda containers sem você gerenciar servidores | hospedagem gerenciada dos containers |
| **Security Group** | o firewall: quem pode bater em cada porta | o interfone com regras |
| **OIDC** | a CI se autentica com identidade temporária, sem access key | credencial de visita que expira sozinha |
| **state (S3)** | o arquivo onde o Terraform registra o que já criou | o diário de obra |

**Docs desta fase:** [Terraform — AWS provider](https://registry.terraform.io/providers/hashicorp/aws/latest/docs) · [ECS e Fargate](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/Welcome.html) · [OIDC GitHub → AWS](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws) · [aws configure sso](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sso.html)

## 6.1 Conta e acesso (console, ~40 min)

1. Criar a conta e ativar **MFA no usuário root** (a credencial mestre — depois de configurada, não se usa mais no dia a dia).
2. Ativar o **IAM Identity Center** e criar um usuário para você com permission set `AdministratorAccess` (é a sua conta, só para o lab).
3. `aws configure sso`, depois `aws sso login` e `aws sts get-caller-identity` (o "quem sou eu?" da AWS — deve responder com a sua identidade).

**Pergunta:** por que não criar um IAM user com access key? (dica: access key é uma credencial permanente — se vaza num print ou num repo, funciona até você revogar. A identidade temporária expira sozinha em minutos.)

## 6.2 O bootstrap (uma vez só)

```bash
cd infra/aws/bootstrap
terraform init
terraform plan -var github_repo=USUARIO/cloud-lab -var alert_email=VOCE@exemplo.com
terraform apply -var github_repo=USUARIO/cloud-lab -var alert_email=VOCE@exemplo.com
terraform output
```

Leia o `main.tf` **com atenção na trust policy da role**:
- O que impede que **outro** repositório do GitHub assuma essa role? (dica: a condição na `sub` diz "só tokens emitidos para o repo X")
- Por que a CI só pode criar roles com prefixo `cloud-lab-ecs-*`? (dica: sem isso, o workflow poderia criar uma role admin e escalar privilégio — o prefixo delimita o que ele pode fazer)

Confirme o e-mail de inscrição do AWS Budgets que vai chegar — é o alerta de gasto da conta.

## 6.3 Configurar o GitHub

*Settings → Secrets and variables → Actions*:

| Tipo | Nome | Valor |
|---|---|---|
| Variable | `AWS_ROLE_ARN` | output `github_role_arn` |
| Variable | `TF_STATE_BUCKET` | output `state_bucket` |
| Variable | `ECR_REPOSITORY_URL` | output `ecr_repository_url` |
| Variable | `AWS_ENABLED` | `true` |
| Secret | `ALLOWED_CIDRS` | `["SEU.IP.PUBLICO/32"]` (`curl ifconfig.me`) |

> IP residencial muda de vez em quando. Se a API parar de responder com timeout, atualize o secret e rode `apply` de novo. Vira um exercício de fase 4 de graça.

## 6.4 Primeiro deploy manual (para entender)

```bash
cd infra/aws/app
cp terraform.tfvars.example terraform.tfvars   # preencha allowed_cidrs
# builda a imagem e publica no ECR:
aws ecr get-login-password | docker login --username AWS --password-stdin <ECR_URL>
docker build -t <ECR_URL>:local-1 ../../../app && docker push <ECR_URL>:local-1
# ajuste image no tfvars
terraform init -backend-config="bucket=<STATE_BUCKET>"
terraform plan    # LEIA o plano inteiro: quantos recursos? quais?
terraform apply
curl $(terraform output -raw url)/health
```

Depois explore no console: ECS → cluster → service → tasks → logs; EC2 → Target Groups → targets *healthy*; CloudWatch Logs `/ecs/cloud-lab`.

Finalize com `terraform destroy` — derrubar a infra no fim do dia é o exercício mais importante da fase.

## 6.5 Deploy pela CI (o jeito de produção)

*Actions → aws → Run workflow → apply*. Depois abra um PR mudando `desired_count` e veja o `plan` rodar sozinho no comentário do PR.

## 6.6 Exercícios

1. **Desenhar** a infra (VPC, subnets, IGW, ALB, SGs, tasks) antes de olhar qualquer diagrama pronto.
2. **Seguir uma requisição:** do seu `curl` até o container. Quantos security groups ela atravessa? Por que a task só aceita tráfego do SG do ALB?
3. **Circuit breaker:** mude o health check do target group para `/nao-existe`, faça deploy e veja o ECS reverter o deploy sozinho — igual ao `maxUnavailable: 0` da fase 3.
4. **Logs:** gere erros com `/error` e encontre no CloudWatch Logs Insights:
   `fields @timestamp, @message | filter @message like /ERROR/ | sort @timestamp desc`
5. **Observabilidade:** ligue `container_insights = true`, compare com o Grafana local e discuta o que tem e o que falta.
6. **Versão robusta:** redesenhe com subnets privadas + NAT Gateway (ou VPC endpoints) + HTTPS via ACM. Use o [AWS Pricing Calculator](https://calculator.aws/) para estimar o custo mensal de cada versão.
7. **Bônus:** trocar Fargate por ECS on EC2 (capacity provider + Auto Scaling Group). O que muda na operação?

## ✅ Pronto quando você conseguir
- explicar o `terraform plan` linha a linha
- explicar por que a CI não usa access key (identidade temporária!)
- destruir e recriar a infra inteira sem ajuda
