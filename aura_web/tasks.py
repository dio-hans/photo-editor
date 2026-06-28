import base64
import cv2
import numpy as np
from io import BytesIO
from django.core.files.base import ContentFile
from celery import shared_task
from .models import PhotoEdit

@shared_task
def process_photo_task(photo_edit_id, mask_base64_string=None):
    """
    Asynchronous worker task to process image manipulation via OpenCV
    without blocking the primary web application threads.
    """
    try:
        # Fetch the model directly using the UUID string
        instance = PhotoEdit.objects.get(id=photo_edit_id)
        instance.status = 'PROCESSING'
        instance.save()

        # Load the original image file into an OpenCV-compatible format
        original_path = instance.original_image.path
        img = cv2.imread(original_path)
        
        if img is None:
            raise ValueError("Failed to load image file path correctly.")

        h, w, _ = img.shape

        # Execute processing logic based on user selection
        if instance.edit_type == 'REMOVE_PERSON':
            if mask_base64_string:
                # 1. Decode the drawing mask sent from the frontend JavaScript canvas
                format, imgstr = mask_base64_string.split(';base64,')
                mask_bytes = base64.b64decode(imgstr)
                
                # Convert mask data to OpenCV grayscale format
                nparr = np.frombuffer(mask_bytes, np.uint8)
                mask_img = cv2.imdecode(nparr, cv2.IMREAD_UNCHANGED)
                
                # Extract the alpha channel (where the user drew) and resize to match original image
                raw_mask = mask_img[:, :, 3] 
                resized_mask = cv2.resize(raw_mask, (w, h), interpolation=cv2.INTER_NEAREST)
                _, final_mask = cv2.threshold(resized_mask, 50, 255, cv2.THRESH_BINARY)
                
                # 2. Execute professional inpainting to fill space based on surrounding pixels
                processed_img = cv2.inpaint(img, final_mask, inpaintRadius=7, flags=cv2.INPAINT_TELEA)
            else:
                processed_img = img
                
        elif instance.edit_type == 'FIX_SHADOWS':
            # Convert to YCrCb color space to adjust illumination without altering true colors
            ycrcb = cv2.cvtColor(img, cv2.COLOR_BGR2YCrCb)
            y, cr, cb = cv2.split(ycrcb)
            
            # Apply CLAHE (Contrast Limited Adaptive Histogram Equalization) to balance harsh shadows
            clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
            cl = clahe.apply(y)
            
            # Merge channels back and convert back to BGR
            processed_ycrcb = cv2.merge((cl, cr, cb))
            processed_img = cv2.cvtColor(processed_ycrcb, cv2.COLOR_YCrCb2BGR)

        elif instance.edit_type == 'FULL_PREMIUM':
            # Run background exposure and saturation curves for rapid tuning
            # Automatically balance shadows and give a slight contrast boost
            lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            cl = clahe.apply(l)
            processed_lab = cv2.merge((cl, a, b))
            enhanced_img = cv2.cvtColor(processed_lab, cv2.COLOR_LAB2BGR)
            
            # Slight vivid/saturation adjustment
            processed_img = cv2.convertScaleAbs(enhanced_img, alpha=1.05, beta=5)
        else:
            processed_img = img

        # 3. Convert the processed image matrix back into a Django-savable file stream
        _, buffer = cv2.imencode('.jpg', processed_img, [cv2.IMWRITE_JPEG_QUALITY, 95])
        content_file = ContentFile(buffer.tobytes(), name=f"processed_{instance.id}.jpg")
        
        # Save output back into our secure model fields
        instance.processed_image = content_file
        instance.status = 'COMPLETED'
        instance.save()

    except Exception as e:
        # Gracefully log system errors back into the instance dashboard for tracking
        if 'instance' in locals():
            instance.status = 'FAILED'
            instance.error_message = str(e)
            instance.save()
        raise e
    