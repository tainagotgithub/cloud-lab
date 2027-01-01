resource "aws_lb" "app" {
  name                       = "cloud-lab"
  load_balancer_type         = "application"
  internal                   = false
  subnets                    = aws_subnet.public[*].id
  security_groups            = [aws_security_group.alb.id]
  drop_invalid_header_fields = true
}

resource "aws_lb_target_group" "app" {
  name        = "cloud-lab"
  port        = 8000
  protocol    = "HTTP"
  vpc_id      = aws_vpc.lab.id
  target_type = "ip" # Fargate (awsvpc) registra o IP da task, não uma instância

  health_check {
    path                = "/health"
    matcher             = "200"
    interval            = 15
    healthy_threshold   = 2
    unhealthy_threshold = 3
  }

  deregistration_delay = 10 # lab: não precisamos esperar os 300s padrão
}

# HTTP puro no lab. Exercício bônus: certificado no ACM + listener 443
# (precisa de um domínio próprio).
resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.app.arn
  port              = 80
  protocol          = "HTTP"

  default_action {
    type = "fixed-response"
    fixed_response {
      content_type = "text/plain"
      message_body = "not found"
      status_code  = "404"
    }
  }
}

resource "aws_lb_listener_rule" "app" {
  listener_arn = aws_lb_listener.http.arn
  priority     = 10

  action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.app.arn
  }

  condition {
    path_pattern {
      values = ["/", "/health", "/notes", "/slow", "/error"]
    }
  }
}
