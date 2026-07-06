import requests
import os
import uuid

def download_image_from_url(url, upload_folder):
    try:
        response = requests.get(url, timeout=10, stream=True)
        response.raise_for_status()

        content_type = response.headers.get("content-type", "")
        if "image" not in content_type:
            return None

        ext = content_type.split("/")[-1].split(";")[0]
        if ext not in ["jpeg", "jpg", "png", "webp", "gif"]:
            ext = "jpg"

        filename = f"{uuid.uuid4().hex}.{ext}"
        filepath = os.path.join(upload_folder, filename)

        with open(filepath, "wb") as f:
            for chunk in response.iter_content(1024):
                f.write(chunk)

        return f"images/uploads/{filename}"
    except Exception as e:
        print(f"Image download failed: {e}")
        return None


def save_uploaded_image(file, upload_folder):
    try:
        ext = file.filename.rsplit(".", 1)[-1].lower()
        if ext not in ["jpg", "jpeg", "png", "webp", "gif"]:
            return None
        filename = f"{uuid.uuid4().hex}.{ext}"
        filepath = os.path.join(upload_folder, filename)
        file.save(filepath)
        return f"images/uploads/{filename}"
    except Exception as e:
        print(f"Image save failed: {e}")
        return None