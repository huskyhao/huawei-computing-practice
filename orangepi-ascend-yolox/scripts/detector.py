"""YOLOX score gating and class-aware NMS. Coordinates are continuous xyxy in source pixels."""

from time import perf_counter_ns as tick
import cv2
import numpy as np

cv2.setNumThreads(1)
NAMES = (
    "person bicycle car motorcycle airplane bus train truck boat traffic_light fire_hydrant "
    "stop_sign parking_meter bench bird cat dog horse sheep cow elephant bear zebra giraffe "
    "backpack umbrella handbag tie suitcase frisbee skis snowboard sports_ball kite baseball_bat "
    "baseball_glove skateboard surfboard tennis_racket bottle wine_glass cup fork knife spoon "
    "bowl banana apple sandwich orange broccoli carrot hot_dog pizza donut cake chair couch "
    "potted_plant bed dining_table toilet tv laptop mouse remote keyboard cell_phone microwave "
    "oven toaster sink refrigerator book clock vase scissors teddy_bear hair_drier toothbrush"
).split()
COCO = [i for i in range(1, 91) if i not in (12, 26, 29, 30, 45, 66, 68, 69, 71, 83)]
assert len(COCO) == len(NAMES) == 80


def grid():
    cells, strides = [], []
    for step in (8, 16, 32):
        size = 416 // step
        y, x = np.mgrid[:size, :size]
        cells.append(np.stack([x.ravel(), y.ravel()], axis=1))
        strides.extend([step] * (size * size))
    return np.concatenate(cells).astype(np.float32), np.asarray(strides, np.float32)[:, None]


GRID, STEPS = grid()


def decode(b):
    im = cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
    if im is None:
        raise ValueError("image decode failed")
    return im


def prepare(im):
    h, w = im.shape[:2]
    scale = min(416 / h, 416 / w)
    nh, nw = max(1, int(h * scale)), max(1, int(w * scale))
    padded = np.full((416, 416, 3), 114, np.uint8)
    padded[:nh, :nw] = cv2.resize(im, (nw, nh), interpolation=cv2.INTER_LINEAR)
    return np.ascontiguousarray(padded.transpose(2, 0, 1)[None], dtype=np.float32), (scale, w, h)


def nms(xyxy, score, labels, threshold=0.45, limit=100):
    areas = (xyxy[:, 2] - xyxy[:, 0]) * (xyxy[:, 3] - xyxy[:, 1])
    order = np.argsort(-score, kind="stable")
    kept = []
    while len(order) and len(kept) < limit:
        top, rest = order[0], order[1:]
        kept.append(top)
        if not len(rest):
            break
        left = np.maximum(xyxy[top, :2], xyxy[rest, :2])
        right = np.minimum(xyxy[top, 2:], xyxy[rest, 2:])
        wh = np.maximum(right - left, 0)
        cross = wh[:, 0] * wh[:, 1]
        union = np.maximum(areas[top] + areas[rest] - cross, 1e-10)
        order = rest[(labels[rest] != labels[top]) | (cross <= threshold * union)]
    return kept


def post(y, geometry, threshold=0.30, gated=True):
    p = y[0]
    # Allow for numerical drift near the sigmoid bounds and the FP32 product.
    candidates = np.flatnonzero(p[:, 4] >= threshold - 2e-6) if gated else np.arange(len(p))
    if not len(candidates):
        return []
    values = p[candidates] if gated else p
    scores = values[:, 4:5] * values[:, 5:]
    categories = scores.argmax(axis=1)
    prob = scores[np.arange(len(categories)), categories]
    valid = prob >= threshold
    if not valid.any():
        return []
    idx = candidates[valid]
    labels, probs = categories[valid], prob[valid]
    scale, width, height = geometry
    center = (p[idx, :2] + GRID[idx]) * STEPS[idx]
    half = np.exp(p[idx, 2:4]) * (0.5 * STEPS[idx])
    boxes = np.concatenate([center - half, center + half], axis=1) / scale
    np.clip(boxes, 0, [width, height, width, height], out=boxes)
    nonempty = (boxes[:, 2] > boxes[:, 0]) & (boxes[:, 3] > boxes[:, 1])
    boxes, labels, probs = boxes[nonempty], labels[nonempty], probs[nonempty]
    return [[COCO[labels[i]], float(probs[i]), *boxes[i].tolist()] for i in nms(boxes, probs, labels)]


def request(engine, data, gated=True, threshold=0.30):
    start = tick()
    im = decode(data)
    decoded = tick()
    x, geometry = prepare(im)
    ready = tick()
    y, a, b = engine.infer(x)
    got = tick()
    boxes = post(y, geometry, threshold=threshold, gated=gated)
    end = tick()
    timing = dict(
        decode_ns=decoded - start,
        pre_ns=ready - decoded,
        feed_ns=a - ready,
        infer_ns=b - a,
        read_ns=got - b,
        post_ns=end - got,
        total_ns=end - start,
    )
    return boxes, timing, y, geometry
