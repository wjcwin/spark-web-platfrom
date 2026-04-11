"""Alert sending service for various notification channels."""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Any

import httpx

from src.lib.logging import get_logger

logger = get_logger(__name__)


class AlertSender:
    """Service for sending alerts through various channels."""

    async def send_email(
        self,
        smtp_server: str,
        smtp_port: int,
        username: str,
        password: str,
        to_address: str,
        subject: str,
        body: str,
    ) -> bool:
        """Send email alert."""
        try:
            msg = MIMEMultipart()
            msg['From'] = username
            msg['To'] = to_address
            msg['Subject'] = subject
            msg.attach(MIMEText(body, 'plain'))

            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                server.login(username, password)
                server.send_message(msg)

            logger.info(f"Email sent to {to_address}")
            return True
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False

    async def send_wecom(self, webhook_url: str, message: str) -> bool:
        """Send WeChat Work (企业微信) alert."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    webhook_url,
                    json={
                        "msgtype": "text",
                        "text": {"content": message}
                    }
                )
                return response.status_code == 200
        except Exception as e:
            logger.error(f"Failed to send WeChat alert: {e}")
            return False

    async def send_dingtalk(self, webhook_url: str, message: str) -> bool:
        """Send DingTalk (钉钉) alert."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    webhook_url,
                    json={
                        "msgtype": "text",
                        "text": {"content": message}
                    }
                )
                return response.status_code == 200
        except Exception as e:
            logger.error(f"Failed to send DingTalk alert: {e}")
            return False

    async def send_feishu(self, webhook_url: str, message: str) -> bool:
        """Send Feishu (飞书) alert."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    webhook_url,
                    json={
                        "msg_type": "text",
                        "content": {"text": message}
                    }
                )
                return response.status_code == 200
        except Exception as e:
            logger.error(f"Failed to send Feishu alert: {e}")
            return False

    async def send_alert(
        self,
        channel_type: str,
        config: dict[str, Any],
        message: str,
    ) -> bool:
        """Send alert through specified channel."""
        if channel_type == "email":
            return await self.send_email(
                smtp_server=config.get("smtp_server", "smtp.example.com"),
                smtp_port=config.get("smtp_port", 587),
                username=config.get("username", ""),
                password=config.get("password", ""),
                to_address=config.get("to_address", ""),
                subject="Spark Task Alert",
                body=message,
            )
        elif channel_type == "wecom":
            return await self.send_wecom(
                webhook_url=config.get("webhook_url", ""),
                message=message,
            )
        elif channel_type == "dingtalk":
            return await self.send_dingtalk(
                webhook_url=config.get("webhook_url", ""),
                message=message,
            )
        elif channel_type == "feishu":
            return await self.send_feishu(
                webhook_url=config.get("webhook_url", ""),
                message=message,
            )
        else:
            logger.error(f"Unknown alert channel type: {channel_type}")
            return False