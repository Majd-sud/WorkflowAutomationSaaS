from django.db import models
from django.conf import settings
from organizations.models import Organization
from requests_app.models import Request


class AuditEvent(models.Model):
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name="audit_logs",
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_events",
    )
    request = models.ForeignKey(
        Request,
        on_delete=models.CASCADE,
        related_name="audit_events",
    )
    action = models.CharField(max_length=255)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        actor_email = self.actor.email if self.actor else "System"
        return f"{self.created_at}: {actor_email} - {self.action} on REQ-{self.request.id}"
