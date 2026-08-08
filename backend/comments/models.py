from django.db import models
from django.conf import settings
from requests_app.models import Request


class RequestComment(models.Model):
    request = models.ForeignKey(
        Request,
        on_delete=models.CASCADE,
        related_name="comments",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="comments",
    )
    body = models.TextField()
    is_internal = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        type_str = "Internal" if self.is_internal else "Public"
        return f"Comment by {self.author.email} on REQ-{self.request.id} ({type_str})"
