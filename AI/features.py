"""Fitur SVM: histogram warna HSV + tekstur GLCM. Diekstrak dari array uint8 hasil preprocessing yang sama dengan CNN."""
from __future__ import annotations

import cv2
import numpy as np
from skimage.feature import graycomatrix, graycoprops

HSV_BINS = (8, 4, 4)
GLCM_LEVELS = 32
GLCM_DISTANCES = [1, 3]
GLCM_ANGLES = [0, np.pi / 4, np.pi / 2, 3 * np.pi / 4]
GLCM_PROPS = ["contrast", "dissimilarity", "homogeneity", "energy", "correlation", "ASM"]
FEATURE_SPEC = {
    "color": f"histogram HSV {HSV_BINS} ternormalisasi (L1)",
    "texture": f"GLCM level={GLCM_LEVELS}, jarak={GLCM_DISTANCES}, sudut=4 arah; {GLCM_PROPS}; mean & std lintas sudut",
}


def color_hist(arr: np.ndarray) -> np.ndarray:
    hsv = cv2.cvtColor(arr, cv2.COLOR_RGB2HSV)
    h = cv2.calcHist([hsv], [0, 1, 2], None, list(HSV_BINS), [0, 180, 0, 256, 0, 256]).flatten()
    return (h / max(h.sum(), 1e-9)).astype(np.float32)


def glcm_features(arr: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
    gray = cv2.resize(gray, (128, 128), interpolation=cv2.INTER_AREA)
    q = (gray.astype(np.uint16) * GLCM_LEVELS // 256).astype(np.uint8)
    g = graycomatrix(q, distances=GLCM_DISTANCES, angles=GLCM_ANGLES, levels=GLCM_LEVELS, symmetric=True, normed=True)
    out = []
    for p in GLCM_PROPS:
        v = graycoprops(g, p)  # (n_dist, n_angle)
        out.extend(v.mean(axis=1))
        out.extend(v.std(axis=1))
    return np.asarray(out, dtype=np.float32)


def extract(arr: np.ndarray) -> np.ndarray:
    return np.concatenate([color_hist(arr), glcm_features(arr)])


N_FEATURES = int(np.prod(HSV_BINS)) + len(GLCM_PROPS) * len(GLCM_DISTANCES) * 2
