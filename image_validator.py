import torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor


MODEL_NAME = "openai/clip-vit-base-patch32"

# Desteklenen kategoriler
SUPPORTED_LABELS = [
    "a photo of a clothing item",
    "a photo of a shirt or t-shirt",
    "a photo of a sweater or sweatshirt",
    "a photo of trousers or jeans",
    "a photo of a dress or skirt",
    "a photo of a jacket or coat",
    "a photo of shoes or sneakers",
    "a photo of boots or sandals"
]

# Desteklenmeyen kategoriler
UNSUPPORTED_LABELS = [
    "a photo of a vegetable or fruit",
    "a photo of food",
    "a photo of a car or vehicle",
    "a photo of an animal",
    "a photo of an electronic device",
    "a photo of furniture",
    "a photo of a landscape",
    "a photo of a building",
    "a photo of a bag",
    "a photo of a household object"
]


def validate_image(image_path, model, processor):

    labels = SUPPORTED_LABELS + UNSUPPORTED_LABELS

    with Image.open(image_path) as image:
        image = image.convert("RGB")

    inputs = processor(
        text=labels,
        images=image,
        return_tensors="pt",
        padding=True
    )

    with torch.no_grad():
        outputs = model(**inputs)

    probabilities = outputs.logits_per_image.softmax(dim=1)[0]

    best_index = int(probabilities.argmax().item())
    best_label = labels[best_index]
    confidence = float(probabilities[best_index].item())

    is_supported = best_index < len(SUPPORTED_LABELS)

    return {
        "is_supported": is_supported,
        "label": best_label,
        "confidence": confidence
    }