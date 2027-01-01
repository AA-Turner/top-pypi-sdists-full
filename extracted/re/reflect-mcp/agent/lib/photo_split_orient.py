# <!-- @scry.entry
# id: code.photo-split-orient~82445440
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:photo-split", "photo-split", "topic:orientation",
#        "orientation", "drop-0269", "scope:agent-lib", "agent-lib",
#        "kind:code", "code", "tesseract-osd", "yunet", "exif"]
# summary: >
#   Turns a cropped print upright (drop 0269 design section 5, unit
#   U2): EXIF first, then two local cues. Tesseract OSD decides only a
#   180-degree flip, and only when the 1600 px and full-resolution
#   passes both say 180 with confidence >= 1.0. The face cue runs the
#   YuNet detector (opencv_zoo, checksum-pinned, downloaded to
#   ~/.cache/reflect) at four rotations and takes a clear winner. Haar,
#   which the design named, turned upright photos upside down. Cues
#   that disagree flag orientation_conflict; no cue leaves the crop
#   flagged orientation_unknown. Degrees are always clockwise. Also:
#   rotate photo upright, OCR rotation, face detection, sideways scan.
# rationale: >
#   OSD misses 90 and 270 degree turns on these photos and can report
#   upright with high confidence, so it may only decide a 180 flip.
# applies: >
#   changing how split photos are rotated, tuning the face or OCR
#   thresholds, debugging a sideways or upside-down output
# seeded_questions:
#   - "How does the splitter decide which way is up?"
#   - "Why does tesseract only decide 180-degree flips?"
#   - "photo split face cue margin threshold"
#   - "why YuNet instead of Haar for photo orientation"
# implements:
#   - "design.drop-0269-photo-split~1f470546#U2"
# depends_on:
#   - "lesson.tesseract-osd-unreliable-90deg-photos~fa7a575a"
# @scry.entry.end -->
"""Orientation cues for split photos. Degrees are clockwise.

OpenCV is imported when the face cue first runs. Run the splitter with
`uv run --with 'opencv-python-headless<5'`.
"""
import functools
import hashlib
import os
import re
import subprocess
import tempfile
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

OSD_LONG = 1600      # second OSD scale
OSD_MIN_CONF = 1.0
FACE_LONG = 640      # long side the face cue works at
FACE_SEEN = 0.6      # lowest detector score kept
FACE_MIN_SCORE = 0.8    # the winner's face score, with a clear lead
FACE_LEAD = 0.15
FACE_SURE = 0.9         # a very certain face needs only a small lead
FACE_SURE_LEAD = 0.04
MODEL_URL = ("https://github.com/opencv/opencv_zoo/raw/main/models/"
             "face_detection_yunet/face_detection_yunet_2023mar.onnx")
MODEL_SHA256 = "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"
MODEL_PATH = Path.home() / ".cache/reflect/face_detection_yunet_2023mar.onnx"

_TRANSPOSE = {90: Image.Transpose.ROTATE_270, 180: Image.Transpose.ROTATE_180,
              270: Image.Transpose.ROTATE_90}
# EXIF orientation -> PIL transpose that makes the pixels upright
_EXIF = {2: Image.Transpose.FLIP_LEFT_RIGHT, 3: Image.Transpose.ROTATE_180,
         4: Image.Transpose.FLIP_TOP_BOTTOM, 5: Image.Transpose.TRANSPOSE,
         6: Image.Transpose.ROTATE_270, 7: Image.Transpose.TRANSVERSE,
         8: Image.Transpose.ROTATE_90}
_EXIF_DEGREES = {3: 180, 6: 90, 8: 270}


def rotate_cw(im, degrees):
    """Lossless clockwise rotation by a multiple of 90."""
    t = _TRANSPOSE.get(degrees % 360)
    return im.transpose(t) if t is not None else im


def exif_orientation(path):
    with Image.open(path) as im:
        return im.getexif().get(0x0112, 1) or 1


def _fit(im, long_side):
    s = long_side / max(im.size)
    if s >= 1:
        return im
    return im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))))


def run_osd(im):
    """(rotate_degrees, confidence), or None when OSD cannot tell."""
    fd, path = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    try:
        im.convert("L").save(path)
        r = subprocess.run(["tesseract", path, "-", "--psm", "0"],
                           capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return None
    finally:
        os.unlink(path)
    rot = re.search(r"Rotate:\s*(\d+)", r.stdout)
    conf = re.search(r"Orientation confidence:\s*([\d.]+)", r.stdout)
    if not rot or not conf:
        return None
    return int(rot.group(1)), float(conf.group(1))


def ocr_180(im, osd=run_osd):
    """(180, confidence) only when both scales say 180, else None."""
    def flip(result):
        return (result is not None and result[0] == 180
                and result[1] >= OSD_MIN_CONF)

    small = osd(_fit(im, OSD_LONG))
    if not flip(small):
        return None
    if max(im.size) > OSD_LONG:
        full = osd(im)
        if not flip(full):
            return None
        return 180, min(small[1], full[1])
    return 180, small[1]


def ensure_model(path=MODEL_PATH):
    """The YuNet model file, downloaded once and checked."""
    path = Path(path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(MODEL_URL, timeout=120) as r:
            data = r.read()
        if hashlib.sha256(data).hexdigest() != MODEL_SHA256:
            raise OSError("face model download does not match its checksum")
        path.write_bytes(data)
    elif hashlib.sha256(path.read_bytes()).hexdigest() != MODEL_SHA256:
        raise OSError(f"face model does not match its checksum: {path}")
    return path


@functools.lru_cache(maxsize=1)
def _detector():
    import cv2
    return cv2.FaceDetectorYN.create(str(ensure_model()), "", (320, 320),
                                     FACE_SEEN, 0.3, 100)


def detect_faces(im):
    """[(width, height, score)] of the faces YuNet finds in `im`."""
    bgr = np.ascontiguousarray(np.asarray(im.convert("RGB"))[:, :, ::-1])
    det = _detector()
    det.setInputSize(im.size)
    _, found = det.detect(bgr)
    return [] if found is None else [
        (float(f[2]), float(f[3]), float(f[-1])) for f in found]


def face_cue(im, detect=detect_faces):
    """(degrees, scores): each rotation scores its most certain face.
    degrees is None when no rotation clearly wins."""
    small = _fit(im.convert("RGB"), FACE_LONG)
    scores = {d: max((f[2] for f in detect(rotate_cw(small, d))), default=0.0)
              for d in (0, 90, 180, 270)}
    order = sorted(scores, key=lambda d: -scores[d])
    best, lead = scores[order[0]], scores[order[0]] - scores[order[1]]
    if ((best >= FACE_SURE and lead >= FACE_SURE_LEAD)
            or (best >= FACE_MIN_SCORE and lead >= FACE_LEAD)):
        return order[0], scores
    return None, scores


def decide(im, exif=1, osd=run_osd, detect=detect_faces):
    """Decide how to turn one crop, on the box.

    Returns {"degrees", "method", "confidence", "flag", "cues"}.
    method is exif | ocr180 | faces | None; flag is
    orientation_conflict, orientation_unknown or None. degrees is what
    to apply with apply(); 0 when nothing was decided.
    """
    out = {"degrees": 0, "method": None, "confidence": None,
           "flag": None, "cues": {}, "exif": exif}
    if exif in _EXIF:
        out.update(degrees=_EXIF_DEGREES.get(exif, 0), method="exif")
        return out
    ocr = ocr_180(im, osd)
    faces, scores = face_cue(im, detect)
    out["cues"] = {"ocr180": None if ocr is None else ocr[1],
                   "faces": faces,
                   "face_scores": {str(k): v for k, v in scores.items()}}
    if ocr is not None and faces is not None and faces != 180:
        out["flag"] = "orientation_conflict"
    elif ocr is not None:
        out.update(degrees=180, method="ocr180", confidence=ocr[1])
    elif faces is not None:
        out.update(degrees=faces, method="faces")
    else:
        out["flag"] = "orientation_unknown"
    return out


def apply(im, decision):
    """Turn a crop as decided (lossless)."""
    exif = decision.get("exif", 1)
    if decision.get("method") == "exif" and exif in _EXIF:
        return im.transpose(_EXIF[exif])
    return rotate_cw(im, decision.get("degrees", 0))
