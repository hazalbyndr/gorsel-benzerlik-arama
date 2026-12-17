from PIL import Image

from color_similarity import calculate_color_similarity, color_histogram, color_sample, read_rgb
from product_comparison import compare_shapes, compare_textures, describe_product
from project_paths import catalog_image_path


TEXTURE_WEIGHT = 0.05
SHAPE_WEIGHT = 0.05


def image_similarity(clip, color, texture=None, shape=None):
    # Missing signals contribute the previous CLIP/color score for the same pair.
    baseline = 0.75 * clip + 0.25 * color
    texture_adjustment = TEXTURE_WEIGHT * (texture - baseline) if texture is not None else 0
    shape_adjustment = SHAPE_WEIGHT * (shape - baseline) if shape is not None else 0
    return baseline + texture_adjustment + shape_adjustment


def read_features(path, *, describe, include_texture=True, retry_mask=False):
    rgb = read_rgb(path)
    sample, mask = color_sample(rgb, retry_mask=retry_mask)
    color = color_histogram(rgb, sample, mask)
    texture, shape = (
        describe_product(rgb, mask, include_texture=include_texture) if describe else (None, None)
    )
    return color, texture, shape


def rerank_images(query_path, candidates):
    query_color, query_texture, query_shape = read_features(query_path, describe=True)
    has_descriptors = query_texture is not None or query_shape is not None
    ranked = []
    for candidate in candidates:
        path = catalog_image_path(candidate["image_path"])
        try:
            color, texture, shape = read_features(path, describe=has_descriptors)
        except (OSError, Image.DecompressionBombError):
            continue

        clip_score = candidate["score"]
        color_score = calculate_color_similarity(query_color, color)
        texture_match = compare_textures(query_texture, texture)
        texture_score = texture_match.score if texture_match is not None else None
        shape_score = compare_shapes(query_shape, shape)
        ranked.append({
            **candidate,
            "clip_score": clip_score,
            "color_score": color_score,
            "texture_score": texture_score,
            "shape_score": shape_score,
            "score": image_similarity(clip_score, color_score, texture_score, shape_score),
        })

    return sorted(ranked, key=lambda candidate: candidate["score"], reverse=True)
