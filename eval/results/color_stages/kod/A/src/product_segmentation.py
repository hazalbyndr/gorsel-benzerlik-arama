import cv2
import numpy as np


MASK_MAX_SIDE = 128
MASK_MIN_SIDE = 12


def product_mask(rgb, *, retry=False):
    """Return a boolean foreground mask, or None when foreground is uncertain."""
    height, width = rgb.shape[:2]
    scale = min(1, MASK_MAX_SIDE / max(height, width))
    size = (round(width * scale), round(height * scale))
    if min(size) < MASK_MIN_SIDE:
        return None

    small = cv2.resize(rgb, size, interpolation=cv2.INTER_AREA)
    segmented = flat_background_foreground(small)
    mask = reliable_foreground(segmented)
    if segmented is None or (mask is None and retry):
        mask = reliable_foreground(grabcut_foreground(small))
    if mask is None:
        return None

    mask = remove_peripheral_skin(small, mask)
    return cv2.resize(mask.astype(np.uint8), (width, height), interpolation=cv2.INTER_NEAREST).astype(bool)


def reliable_foreground(segmented):
    if segmented is None:
        return None
    count, components, stats, _ = cv2.connectedComponentsWithStats(segmented)
    if count == 1:
        return None

    # Require a dominant, centrally located object with room around its edges.
    largest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    mask = components == largest
    coverage = mask.mean()
    small_height, small_width = mask.shape
    center = mask[
        small_height // 3: 2 * small_height // 3,
        small_width // 3: 2 * small_width // 3,
    ]
    if not 0.06 <= coverage <= 0.78 or center.mean() < 0.25:
        return None

    rim = np.concatenate((mask[0], mask[-1], mask[1:-1, 0], mask[1:-1, -1]))
    if rim.mean() > 0.35:
        return None

    return mask


def flat_background_foreground(rgb):
    # An even backdrop can be thresholded directly, including products near an edge.
    lab = cv2.cvtColor(rgb.astype(np.float32) / 255.0, cv2.COLOR_RGB2LAB)
    perimeter = np.concatenate((lab[0], lab[-1], lab[1:-1, 0], lab[1:-1, -1]))
    background = np.median(perimeter, axis=0)
    spread = np.percentile(np.linalg.norm(perimeter - background, axis=1), 75)
    if spread > 12:
        return None

    distance = np.linalg.norm(lab - background, axis=2)
    foreground = (distance > max(11, 2.5 * spread)).astype(np.uint8)
    return cv2.morphologyEx(foreground, cv2.MORPH_CLOSE, np.ones((3, 3), dtype=np.uint8))


def grabcut_foreground(rgb):
    height, width = rgb.shape[:2]
    border_x = max(1, round(0.04 * width))
    border_y = max(1, round(0.04 * height))
    rect = (border_x, border_y, width - 2 * border_x, height - 2 * border_y)
    labels = np.zeros(rgb.shape[:2], dtype=np.uint8)
    model = np.zeros((1, 65), dtype=np.float64)
    cv2.setRNGSeed(42)
    try:
        cv2.grabCut(rgb, labels, rect, model, np.zeros_like(model), 2, cv2.GC_INIT_WITH_RECT)
    except cv2.error:
        return None

    # Reject a mask that fills an entire dimension of the seeded rectangle.
    masked = (labels == cv2.GC_FGD) | (labels == cv2.GC_PR_FGD)
    if (
        (masked[:, border_x].any() and masked[:, width - 1 - border_x].any())
        or (masked[border_y].any() and masked[height - 1 - border_y].any())
    ):
        return None
    return masked.astype(np.uint8)


def remove_peripheral_skin(rgb, mask):
    """Suppress small skin-like regions at the outline while protecting the object core."""
    y, cr, cb = cv2.split(cv2.cvtColor(rgb, cv2.COLOR_RGB2YCrCb))
    skin = mask & (y > 35) & (cr >= 133) & (cr <= 180) & (cb >= 77) & (cb <= 135)
    if not skin.any() or skin.sum() > 0.32 * mask.sum():
        return mask

    distance = cv2.distanceTransform(mask.astype(np.uint8), cv2.DIST_L2, 5)
    core = distance >= 0.65 * distance.max()
    if skin[core].mean() > 0.15:
        return mask

    _, components = cv2.connectedComponents(skin.astype(np.uint8))
    outline = mask & (distance <= 2)
    edge_ids = np.unique(components[outline & skin])
    core_ids = np.unique(components[core & skin])
    removable = np.setdiff1d(edge_ids, core_ids)
    if not removable.size:
        return mask

    return mask & ~np.isin(components, removable)
