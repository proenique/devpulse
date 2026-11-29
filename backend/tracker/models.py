import secrets
from django.contrib.auth.models import User
from django.db import models

class UserToken(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="api_token")
    key = models.CharField(max_length=64, unique=True, default=secrets.token_hex)

    def __str__(self):
        return f"{self.user.username} token"

class Entry(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="entries")
    title = models.CharField(max_length=200)
    category = models.CharField(max_length=50, default="General")
    created_at = models.DateTimeField(auto_now_add=True)

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "category": self.category,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M"),
        }
