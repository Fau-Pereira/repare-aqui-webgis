from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import logging
import os
import smtplib

logger = logging.getLogger(__name__)


def _enviar_smtp(destinatario: str, assunto: str, corpo: str) -> bool:
    remetente = os.getenv("EMAIL_USER", "").strip()
    senha = os.getenv("EMAIL_PASS", "").strip()
    smtp_host = os.getenv("EMAIL_SMTP_HOST", "smtp.gmail.com").strip()
    smtp_port = int(os.getenv("EMAIL_SMTP_PORT", "587"))
    timeout_s = float(os.getenv("EMAIL_TIMEOUT_SECONDS", "10"))

    if not remetente or not senha:
        return False

    msg = MIMEMultipart()
    msg["From"] = remetente
    msg["To"] = destinatario
    msg["Subject"] = assunto
    msg.attach(MIMEText(corpo, "plain", "utf-8"))

    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=timeout_s) as server:
            server.starttls()
            server.login(remetente, senha)
            server.send_message(msg)
        return True
    except Exception as exc:
        logger.warning("Erro ao enviar e-mail SMTP: %s", exc)
        return False


def enviar_email_otp(destinatario: str, codigo: str, modo_dev: bool = False) -> bool:
    assunto = "RepareAqui - Código de Acesso (válido por 10 minutos)"
    corpo = (
        "Olá!\n\n"
        f"Seu código de verificação no portal RepareAqui é: {codigo}\n"
        "Este código expira em 10 minutos e não deve ser compartilhado.\n\n"
        "Equipe RepareAqui"
    )

    if _enviar_smtp(destinatario, assunto, corpo):
        return True

    if modo_dev:
        logger.info("[DEV OTP SIMULADO] Código gerado para %s: %s", destinatario, codigo)
    else:
        logger.warning("SMTP não configurado; código OTP não pôde ser enviado.")
    return False


def enviar_email_confirmacao(destinatario: str, protocolo: str, tipo: str, descricao: str) -> bool:
    assunto = f"RepareAqui - Confirmação de Solicitação ({protocolo})"
    corpo = (
        "Olá, Cidadão!\n\n"
        "Sua solicitação foi registrada com sucesso no portal RepareAqui.\n\n"
        f"Protocolo: {protocolo}\n"
        f"Tipo: {tipo}\n"
        f"Descrição: {descricao}\n"
        "Status: Aberto\n\n"
        "Você pode acompanhar o andamento do seu pedido através do portal (Minhas Solicitações).\n\n"
        "Atenciosamente,\n"
        "Equipe RepareAqui - Prefeitura de Salvador\n"
    )

    if _enviar_smtp(destinatario, assunto, corpo):
        return True

    logger.info("[SIMULAÇÃO DE E-MAIL] Confirmação registrada para protocolo %s.", protocolo)
    return True
