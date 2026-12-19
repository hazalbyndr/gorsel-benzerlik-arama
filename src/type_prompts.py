"""FashionCLIP ile otomatik ürün türü tanıma: ayrıntılı tür tarifleri (eval/type_recognition deneyindeki yöntem).

Sorgu görselinin FashionCLIP vektörü, her türün tarif cümlelerinin ortalama metin vektörüyle karşılaştırılır
ve softmax(100 * kosinüs) ile tür olasılıkları bulunur. Olasılık güvenilirlik kanıtıdır; doğruluk oranı değildir.
"""
import torch
import torch.nn.functional as F

_DESCRIPTIONS = {
    "sweater": ["a knitted pullover sweater", "a knit jumper with long sleeves and ribbed cuffs", "a cable-knit or fine-knit sweater pulled over the head", "a turtleneck or crew neck knitwear top made of wool yarn"],
    "cardigan": ["an open-front knit cardigan", "a long cardigan worn open over a top", "a button-front knitted cardigan"],
    "sweatshirt": ["a fleece sweatshirt with ribbed hem and cuffs", "a hoodie with a drawstring hood", "a french terry crew neck sweatshirt", "a zip-up hooded sweatshirt"],
    "t-shirt": ["a short-sleeve cotton t-shirt", "a thin jersey tee", "a sleeveless tank top", "a polo t-shirt"],
    "shirt": ["a button-down shirt with a collar", "a woven dress shirt with buttons down the front", "a blouse made of light woven fabric", "a flannel or denim button-up shirt"],
    "jacket": ["a jacket", "a coat or blazer", "a leather or bomber jacket"],
    "trousers": ["a pair of trousers", "a pair of jeans", "long pants"],
    "dress": ["a dress", "a one-piece dress for women"],
    "skirt": ["a skirt"], "shorts": ["a pair of shorts"], "jumpsuit": ["a jumpsuit or romper"],
    "leggings": ["a pair of tight leggings"],
    "sneakers": ["a pair of sneakers", "athletic running shoes"], "boots": ["a pair of boots"],
    "sandals": ["a pair of open sandals"], "flats": ["a pair of flat ballet shoes"],
    "heels": ["a pair of high heel shoes"], "loafers": ["a pair of loafers or moccasins"],
}
KIND_PROMPTS = {
    kind: [f"a product photo of {t}" for t in texts] + [f"a photo of a person wearing {t}" for t in texts]
    for kind, texts in _DESCRIPTIONS.items()
}


def kind_probabilities(model, processor, features):
    """features: (1, d) birim uzunluklu FashionCLIP görsel vektörü. {tür: olasılık} döndürür."""
    rows = []
    with torch.inference_mode():
        for prompts in KIND_PROMPTS.values():
            inputs = processor(text=prompts, return_tensors="pt", padding=True)
            out = model.text_model(input_ids=inputs["input_ids"], attention_mask=inputs["attention_mask"])
            vectors = F.normalize(model.text_projection(out.pooler_output), dim=-1)
            rows.append(F.normalize(vectors.mean(0), dim=-1))
        probabilities = torch.softmax(100 * features[0] @ torch.stack(rows).T, dim=0)
    return dict(zip(KIND_PROMPTS, probabilities.tolist()))
