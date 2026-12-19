"""SigLIP2 parçalarından ayrı FAISS indeksi ve eşleşme kataloğu kurar (build_fashionclip_index.py ile aynı kontroller)."""
import build_fashionclip_index as builder

builder.OUT = builder.SHARED_EMBEDDINGS / "siglip2"
builder.main()
