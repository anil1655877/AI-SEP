from abc import ABC, abstractmethod
from typing import List
from app.core.logging import logger

class BaseNotification(ABC):
    """
    Abstract Base Class defining alerting interfaces.
    """
    @abstractmethod
    async def send_email(self, recipient_email: str, subject: str, html_body: str) -> None:
        pass

    @abstractmethod
    async def send_broadcast(self, topic: str, message_payload: dict) -> None:
        pass

class NotificationService(BaseNotification):
    """
    Concrete notification service that logs output in logs and dispatches
    payloads asynchronously (to be configured with SMTP/WebSockets later).
    """
    async def send_email(self, recipient_email: str, subject: str, html_body: str) -> None:
        logger.info(
            f"Notification: Email queued for dispatch: To: {recipient_email} | Sub: {subject}",
            extra={"extra": {"recipient": recipient_email, "subject": subject}}
        )

    async def send_broadcast(self, topic: str, message_payload: dict) -> None:
        logger.info(
            f"Notification: WebSocket broadcast published on topic: {topic}",
            extra={"extra": {"topic": topic, "payload": message_payload}}
        )
