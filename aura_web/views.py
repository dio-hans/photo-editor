from django.shortcuts import render

# Create your views here.
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from .forms import PhotoEditForm
from .models import PhotoEdit
# We will create this celery task in the next step
# from .tasks import process_photo_task 

def upload_photo_view(request):
    if request.method == 'POST':
        form = PhotoEditForm(request.POST, request.FILES)
        if form.is_valid():
            photo_edit = form.save(commit=False)
            photo_edit.user = request.user
            photo_edit.status = 'PENDING'
            photo_edit.save()
            
            # TRIGGER CELERY ENGINE: .delay() breaks the execution flow 
            # and passes it immediately to Redis as an asynchronous background ticket.
            process_photo_task.delay(str(photo_edit.id), form.cleaned_data.get('mask_data'))
            
            return redirect('processing_dashboard', pk=photo_edit.id)
    else:
        form = PhotoEditForm()
    
    return render(request, 'editor/upload.html', {'form': form})
def processing_dashboard_view(request, pk):
    """Dashboard page where user watches the loading state"""
    photo_edit = get_object_or_404(PhotoEdit, pk=pk, user=request.user)
    return render(request, 'editor/dashboard.html', {'photo_edit': photo_edit})

def check_edit_status_api(request, pk):
    """API endpoint called via JavaScript AJAX to poll for status updates"""
    photo_edit = get_object_or_404(PhotoEdit, pk=pk, user=request.user)
    
    data = {
        'status': photo_edit.status,
        'processed_url': photo_edit.processed_image.url if photo_edit.processed_image else None,
        'error': photo_edit.error_message
    }
    return JsonResponse(data)