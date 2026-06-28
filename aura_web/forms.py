from django import forms
from .models import PhotoEdit

class PhotoEditForm(forms.ModelForm):
    # Hidden field to capture the canvas drawing mask as a Base64 string from JavaScript
    mask_data = forms.CharField(widget=forms.HiddenInput(), required=False)

    class Meta:
        model = PhotoEdit
        fields = ['original_image', 'edit_type']
        widgets = {
            'edit_type': forms.Select(attrs={'class': 'form-select premium-input'}),
            'original_image': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        }