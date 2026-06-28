import uuid
from django.db import models
from django.contrib.auth.models import User

class PhotoEdit(models.Model):
    # Use UUIDs instead of standard IDs (1, 2, 3) for security so users can't guess image URLs
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Link the photo to the user who uploaded it
    user = models.ForeignKey(User, related_name='edits', on_delete=models.CASCADE)
    
    # Store the images (In production, these go to AWS S3, but local is fine for today)
    original_image = models.ImageField(upload_to='uploads/originals/')
    processed_image = models.ImageField(upload_to='uploads/processed/', null=True, blank=True)
    
    # Track exactly what the user wants done
    TASK_CHOICES = [
        ('REMOVE_PERSON', 'Remove Background Person'),
        ('FIX_SHADOWS', 'Fix Overhead Shadows'),
        ('FULL_PREMIUM', 'Full Premium Retouch')
    ]
    edit_type = models.CharField(max_length=20, choices=TASK_CHOICES)
    
    # The heartbeat of the app: Tracking the processing state
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed')
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    
    # Metadata for the dashboard
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    error_message = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} - {self.edit_type} - {self.status}"