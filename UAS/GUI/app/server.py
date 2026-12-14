import base64
import json
import os
import sys
import time
from typing import Optional

import cv2
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

APP_DIR = os.path.dirname(os.path.abspath(__file__))
UAS_DIR = os.path.dirname(APP_DIR)
SRC_DIR = os.path.join(UAS_DIR, "src")
STATIC_DIR = os.path.join(APP_DIR, "static")
ASSETS_DIR = os.path.join(UAS_DIR, "assets")
TABLES_DIR = os.path.join(UAS_DIR, "results", "tables")

if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

import flood_pipeline as fp  # noqa: E402

DATASET_DIR = fp.DATASET_DIR
CALIBRATION_PATH = os.path.join(TABLES_DIR, "calibration_profile.json")
SPLIT_PATH = os.path.join(TABLES_DIR, "split_info.csv")
P1_RESULTS_PATH = os.path.join(TABLES_DIR, "test232_per_image_P1.csv")

POSTER_PRESETS = [
    {
        "image": "25.jpg",
        "tag": "Berhasil",
        "category": "good",
        "label": "Permukiman tergenang",
        "note": "Air cokelat keruh terpisah rapi dari atap rumah dan pepohonan.",
    },
    {
        "image": "3006.jpg",
        "tag": "Berhasil",
        "category": "good",
        "label": "Aliran sungai meluap",
        "note": "Batas tepi sungai terjaga jelas setelah praproses CLAHE dan morfologi.",
    },
    {
        "image": "3032.jpg",
        "tag": "Berhasil",
        "category": "good",
        "label": "Genangan luas",
        "note": "Permukaan air luas tersegmentasi merata dengan sedikit lubang pantulan.",
    },
    {
        "image": "2033.jpg",
        "tag": "Kasus Gagal",
        "category": "failure",
        "label": "Banjir sempit (< 10%)",
        "note": "K-Means K=2 cenderung menarik tanah terang menjadi False Positive.",
    },
    {
        "image": "2023.jpg",
        "tag": "Kasus Gagal",
        "category": "failure",
        "label": "Air gelap di bawah bayangan",
        "note": "Air banjir sangat gelap memicu inversi klaster terhadap atap terang.",
    },
]

METHODS = [
    {"id": "P1_Proposed_CLAHE_Lab_K2", "short": "Usulan K=2", "name": "CLAHE + CIE L*a*b* (K=2) [Usulan]"},
    {"id": "P2_Proposed_CLAHE_Lab_K3", "short": "Usulan K=3", "name": "CLAHE + CIE L*a*b* (K=3) [Usulan]"},
    {"id": "A2_KMeans_Lab_NoCLAHE", "short": "L*a*b* Tanpa CLAHE", "name": "K-Means CIE L*a*b* Tanpa CLAHE"},
    {"id": "A1_KMeans_ab", "short": "a*b* Saja", "name": "K-Means Kanal a*b* Saja"},
    {"id": "B2_KMeans_RGB", "short": "K-Means RGB", "name": "K-Means Ruang Warna RGB"},
    {"id": "B1_Otsu_Grayscale", "short": "Otsu Grayscale", "name": "Thresholding Otsu Grayscale"},
]


def load_calibration_profile():
    if not os.path.isfile(CALIBRATION_PATH):
        raise RuntimeError(f"Calibration profile not found: {CALIBRATION_PATH}")
    with open(CALIBRATION_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def load_test_catalog():
    if not os.path.isfile(SPLIT_PATH):
        return []
    df_split = pd.read_csv(SPLIT_PATH)
    df_test = df_split[df_split["subset"] == "test"].copy()
    p1_lookup = {}
    if os.path.isfile(P1_RESULTS_PATH):
        df_p1 = pd.read_csv(P1_RESULTS_PATH)
        for _, row in df_p1.iterrows():
            p1_lookup[str(row["Image"])] = {
                "f1": round(float(row["f1"]), 2),
                "iou": round(float(row["iou"]), 2),
                "fcr_pred": round(float(row["fcr_pred"]), 2),
            }

    def sort_key(name):
        stem = os.path.splitext(name)[0]
        return (0, int(stem)) if stem.isdigit() else (1, name)

    items = []
    for _, row in df_test.iterrows():
        img_name = str(row["Image"])
        mask_name = str(row["Mask"])
        extra = p1_lookup.get(img_name, {})
        items.append({
            "image": img_name,
            "mask": mask_name,
            "gt_fcr_pct": round(float(row["gt_fcr_pct"]), 2),
            "p1_f1": extra.get("f1"),
            "p1_iou": extra.get("iou"),
        })
    items.sort(key=lambda x: sort_key(x["image"]))
    return items


PROFILE = load_calibration_profile()
TEST_CATALOG = load_test_catalog()
TEST_MAP = {item["image"]: item for item in TEST_CATALOG}


def encode_thumb_jpg_data_uri(img_name, size=(96, 96)):
    img_path = os.path.join(DATASET_DIR, "Image", img_name)
    bgr = cv2.imread(img_path)
    if bgr is None:
        return None
    thumb = cv2.resize(bgr, size, interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", thumb, [int(cv2.IMWRITE_JPEG_QUALITY), 82])
    if not ok:
        return None
    b64 = base64.b64encode(buf.tobytes()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


PRESET_THUMBS = {p["image"]: encode_thumb_jpg_data_uri(p["image"]) for p in POSTER_PRESETS}


def encode_rgb_png_data_uri(rgb_img):
    bgr = cv2.cvtColor(rgb_img, cv2.COLOR_RGB2BGR)
    ok, buf = cv2.imencode(".png", bgr)
    if not ok:
        raise RuntimeError("Failed to encode PNG image.")
    b64 = base64.b64encode(buf.tobytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def decode_b64_image(data_uri_or_b64, grayscale=False):
    raw_str = data_uri_or_b64.strip()
    if "," in raw_str and raw_str.startswith("data:"):
        raw_str = raw_str.split(",", 1)[1]
    try:
        raw_bytes = base64.b64decode(raw_str, validate=False)
    except Exception as exc:
        raise ValueError("Data berkas tidak valid (gagal decode base64).") from exc
    if len(raw_bytes) > 18 * 1024 * 1024:
        raise ValueError("Ukuran berkas melebihi batas 18 MB.")
    arr = np.frombuffer(raw_bytes, dtype=np.uint8)
    flag = cv2.IMREAD_GRAYSCALE if grayscale else cv2.IMREAD_COLOR
    img = cv2.imdecode(arr, flag)
    if img is None:
        raise ValueError("Berkas tidak dapat dibaca sebagai citra JPG, PNG, atau BMP.")
    return img


def make_cluster_visual(labels, flood_mask_raw, k):
    # Distinct cartographic palette: flood cluster in hydrology blue, other clusters in warm stone/olive.
    vis = np.zeros((labels.shape[0], labels.shape[1], 3), dtype=np.uint8)
    flood_color = np.array([2, 94, 141], dtype=np.uint8)
    non_flood_palette = [
        np.array([218, 214, 206], dtype=np.uint8),
        np.array([107, 134, 96], dtype=np.uint8),
        np.array([154, 123, 86], dtype=np.uint8),
    ]
    if labels is None:
        vis[flood_mask_raw == 1] = flood_color
        vis[flood_mask_raw == 0] = non_flood_palette[0]
        return vis

    # Determine which cluster ID corresponds to flood_mask_raw
    flood_cids = set()
    for cid in range(k):
        c_mask = labels == cid
        if np.any(c_mask) and (flood_mask_raw[c_mask].mean() > 0.5):
            flood_cids.add(cid)

    other_idx = 0
    for cid in range(k):
        if cid in flood_cids:
            vis[labels == cid] = flood_color
        else:
            vis[labels == cid] = non_flood_palette[other_idx % len(non_flood_palette)]
            other_idx += 1
    return vis


def make_overlay_contour(rgb, mask_bin):
    out = rgb.copy().astype(np.float32)
    water_fill = np.array([14, 132, 196], dtype=np.float32)
    m = mask_bin == 1
    out[m] = out[m] * 0.62 + water_fill * 0.38
    out_u8 = np.clip(out, 0, 255).astype(np.uint8)
    contours, _ = cv2.findContours(mask_bin, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(out_u8, contours, -1, (224, 247, 255), 2)
    return out_u8


def make_binary_visual(mask_bin):
    gray = (mask_bin * 255).astype(np.uint8)
    return cv2.cvtColor(gray, cv2.COLOR_GRAY2RGB)


def make_error_map(rgb, pred, gt):
    # Dimmed grayscale backdrop keeps TP/FP/FN error regions legible on classroom projectors.
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    base = np.stack([gray, gray, gray], axis=2).astype(np.float32) * 0.52
    tp = (pred == 1) & (gt == 1)
    fp_mask = (pred == 1) & (gt == 0)
    fn = (pred == 0) & (gt == 1)

    base[tp] = base[tp] * 0.30 + np.array([15, 118, 110], dtype=np.float32) * 0.70
    base[fp_mask] = base[fp_mask] * 0.25 + np.array([234, 88, 12], dtype=np.float32) * 0.75
    base[fn] = base[fn] * 0.25 + np.array([220, 38, 38], dtype=np.float32) * 0.75
    return np.clip(base, 0, 255).astype(np.uint8)


def apply_custom_morphology(mask_bin, close_k, open_k):
    out = mask_bin.copy()
    if close_k >= 3:
        k_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close_k, close_k))
        out = cv2.morphologyEx(out, cv2.MORPH_CLOSE, k_close)
    if open_k >= 3:
        k_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (open_k, open_k))
        out = cv2.morphologyEx(out, cv2.MORPH_OPEN, k_open)
    return out


def run_single_method(rgb, method, clip_limit, tile_grid, median_k, close_k, open_k, alpha_grad):
    med = cv2.medianBlur(rgb, median_k) if median_k >= 3 else rgb.copy()
    lab = cv2.cvtColor(med, cv2.COLOR_RGB2LAB)
    clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(tile_grid, tile_grid))
    lab_clahe = lab.copy()
    lab_clahe[:, :, 0] = clahe.apply(lab[:, :, 0])
    rgb_prep = cv2.cvtColor(lab_clahe, cv2.COLOR_LAB2RGB)
    lab_f = lab.astype(np.float32)
    lab_c_f = lab_clahe.astype(np.float32)
    gmag = fp.compute_gradient_mag(med)

    ref_w_rgb = np.array(PROFILE["ref_water_rgb"], dtype=np.float32)
    ref_l_rgb = np.array(PROFILE["ref_land_rgb"], dtype=np.float32)
    ref_w_lab = np.array(PROFILE["ref_water_lab"], dtype=np.float32)
    ref_l_lab = np.array(PROFILE["ref_land_lab"], dtype=np.float32)
    ref_w_labc = np.array(PROFILE["ref_water_lab_clahe"], dtype=np.float32)
    ref_l_labc = np.array(PROFILE["ref_land_lab_clahe"], dtype=np.float32)
    ref_wg = PROFILE["ref_water_grad"]
    ref_lg = PROFILE["ref_land_grad"]

    labels = None
    k_used = 2
    if method == "B1_Otsu_Grayscale":
        gray_raw = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        _, otsu_bin = cv2.threshold(gray_raw, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        mask_raw = (otsu_bin > 0).astype(np.uint8)
        mask_final = mask_raw
    elif method == "B2_KMeans_RGB":
        labels = fp.kmeans_segment(rgb.astype(np.float32), k=2)
        mask_raw = fp.select_flood_cluster(labels, rgb.astype(np.float32), ref_w_rgb, ref_l_rgb, 2)
        mask_final = apply_custom_morphology(mask_raw, close_k, open_k)
    elif method == "A1_KMeans_ab":
        labels = fp.kmeans_segment(lab_f[:, :, 1:], k=2)
        mask_raw = fp.select_flood_cluster(labels, lab_f[:, :, 1:], ref_w_lab[1:], ref_l_lab[1:], 2)
        mask_final = apply_custom_morphology(mask_raw, close_k, open_k)
    elif method == "A2_KMeans_Lab_NoCLAHE":
        labels = fp.kmeans_segment(lab_f, k=2)
        mask_raw = fp.select_flood_cluster(labels, lab_f, ref_w_lab, ref_l_lab, 2, gmag, ref_wg, ref_lg, alpha_grad)
        mask_final = apply_custom_morphology(mask_raw, close_k, open_k)
    elif method == "P2_Proposed_CLAHE_Lab_K3":
        k_used = 3
        labels = fp.kmeans_segment(lab_c_f, k=3)
        mask_raw = fp.select_flood_cluster(labels, lab_c_f, ref_w_labc, ref_l_labc, 3, gmag, ref_wg, ref_lg, alpha_grad)
        mask_final = apply_custom_morphology(mask_raw, close_k, open_k)
    else:
        labels = fp.kmeans_segment(lab_c_f, k=2)
        mask_raw = fp.select_flood_cluster(labels, lab_c_f, ref_w_labc, ref_l_labc, 2, gmag, ref_wg, ref_lg, alpha_grad)
        mask_final = apply_custom_morphology(mask_raw, close_k, open_k)

    return {
        "med": med,
        "rgb_prep": rgb_prep,
        "labels": labels,
        "k_used": k_used,
        "mask_raw": mask_raw,
        "mask_final": mask_final,
    }


def sanitize_glcm(glcm_dict):
    clean = {}
    for k, v in glcm_dict.items():
        if v is None or (isinstance(v, float) and np.isnan(v)):
            clean[k] = None
        else:
            clean[k] = round(float(v), 4)
    return clean


def build_process_response(rgb, gt, source_label, params):
    t0 = time.perf_counter()
    res = run_single_method(
        rgb,
        params.method,
        params.clip_limit,
        params.tile_grid,
        params.median_k,
        params.close_k,
        params.open_k,
        params.alpha_grad,
    )
    med = res["med"]
    rgb_prep = res["rgb_prep"]
    mask_final = res["mask_final"]

    mse_med, psnr_med, ssim_med = fp.compute_fr_metrics(rgb, med)
    mse_prep, psnr_prep, ssim_prep = fp.compute_fr_metrics(rgb, rgb_prep)

    gray_orig = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    glcm_masked = sanitize_glcm(fp.compute_masked_glcm_features(gray_orig, mask_final, levels=32))
    glcm_unmasked = sanitize_glcm(fp.compute_unmasked_glcm_features(gray_orig, mask_final, levels=32))

    fcr_pred = round(float(mask_final.mean() * 100.0), 2)
    cluster_vis = make_cluster_visual(res["labels"], res["mask_raw"], res["k_used"])
    mask_vis = make_binary_visual(mask_final)
    overlay_vis = make_overlay_contour(rgb, mask_final)

    stages = {
        "orig": encode_rgb_png_data_uri(rgb),
        "median": encode_rgb_png_data_uri(med),
        "clahe": encode_rgb_png_data_uri(rgb_prep),
        "kmeans": encode_rgb_png_data_uri(cluster_vis),
        "morph": encode_rgb_png_data_uri(mask_vis),
        "overlay": encode_rgb_png_data_uri(overlay_vis),
    }

    gt_metrics = None
    if gt is not None:
        pm = fp.pixel_metrics(mask_final, gt)
        gt_metrics = {
            "accuracy": round(pm["accuracy"], 2),
            "precision": round(pm["precision"], 2),
            "recall": round(pm["recall"], 2),
            "f1": round(pm["f1"], 2),
            "iou": round(pm["iou"], 2),
            "fcr_gt": round(pm["fcr_gt"], 2),
            "fcr_abs_err": round(pm["fcr_abs_err"], 2),
            "tp": pm["tp"],
            "tn": pm["tn"],
            "fp": pm["fp"],
            "fn": pm["fn"],
        }
        stages["gt_mask"] = encode_rgb_png_data_uri(make_binary_visual(gt))
        stages["error_map"] = encode_rgb_png_data_uri(make_error_map(rgb, mask_final, gt))

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    return {
        "source": source_label,
        "method": params.method,
        "elapsed_ms": elapsed_ms,
        "fcr_pred": fcr_pred,
        "has_gt": gt is not None,
        "gt_metrics": gt_metrics,
        "preprocessing_fr": {
            "median_psnr": None if not np.isfinite(psnr_med) else round(psnr_med, 2),
            "median_ssim": round(ssim_med, 4),
            "clahe_psnr": None if not np.isfinite(psnr_prep) else round(psnr_prep, 2),
            "clahe_ssim": round(ssim_prep, 4),
        },
        "glcm": {
            "masked": glcm_masked,
            "unmasked": glcm_unmasked,
        },
        "stages": stages,
    }


def build_compare_response(rgb, gt, source_label, params):
    t0 = time.perf_counter()
    results = []
    for m_info in METHODS:
        mid = m_info["id"]
        res = run_single_method(
            rgb,
            mid,
            params.clip_limit,
            params.tile_grid,
            params.median_k,
            params.close_k,
            params.open_k,
            params.alpha_grad,
        )
        mask_final = res["mask_final"]
        item = {
            "id": mid,
            "short": m_info["short"],
            "name": m_info["name"],
            "fcr_pred": round(float(mask_final.mean() * 100.0), 2),
            "overlay": encode_rgb_png_data_uri(make_overlay_contour(rgb, mask_final)),
            "mask": encode_rgb_png_data_uri(make_binary_visual(mask_final)),
            "gt_metrics": None,
        }
        if gt is not None:
            pm = fp.pixel_metrics(mask_final, gt)
            item["gt_metrics"] = {
                "f1": round(pm["f1"], 2),
                "iou": round(pm["iou"], 2),
                "recall": round(pm["recall"], 2),
                "precision": round(pm["precision"], 2),
                "fcr_gt": round(pm["fcr_gt"], 2),
                "fcr_abs_err": round(pm["fcr_abs_err"], 2),
            }
            item["error_map"] = encode_rgb_png_data_uri(make_error_map(rgb, mask_final, gt))
        results.append(item)

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    return {
        "source": source_label,
        "has_gt": gt is not None,
        "fcr_gt": round(float(gt.mean() * 100.0), 2) if gt is not None else None,
        "orig": encode_rgb_png_data_uri(rgb),
        "gt_mask": encode_rgb_png_data_uri(make_binary_visual(gt)) if gt is not None else None,
        "elapsed_ms": elapsed_ms,
        "methods": results,
    }


class ProcessParams(BaseModel):
    method: str = "P1_Proposed_CLAHE_Lab_K2"
    clip_limit: float = Field(default=2.0, ge=0.5, le=6.0)
    tile_grid: int = Field(default=8, ge=4, le=16)
    median_k: int = Field(default=5, ge=0, le=9)
    close_k: int = Field(default=7, ge=0, le=15)
    open_k: int = Field(default=5, ge=0, le=15)
    alpha_grad: float = Field(default=0.5, ge=0.0, le=1.0)


class DatasetRequest(ProcessParams):
    image_name: str


class UploadRequest(ProcessParams):
    filename: str = "citra_unggah.png"
    image_b64: str
    mask_b64: Optional[str] = None


def normalize_odd_kernel(val):
    if val <= 1:
        return 0
    return val if val % 2 == 1 else val + 1


def sanitize_params(req: ProcessParams):
    req.median_k = normalize_odd_kernel(req.median_k)
    req.close_k = normalize_odd_kernel(req.close_k)
    req.open_k = normalize_odd_kernel(req.open_k)
    return req


app = FastAPI(title="FloodLab PCD UAS GUI", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def serve_index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/assets/logo_ulm.png")
def serve_logo():
    logo_path = os.path.join(ASSETS_DIR, "logo_ulm.png")
    if not os.path.isfile(logo_path):
        raise HTTPException(status_code=404, detail="Logo ULM tidak ditemukan.")
    return FileResponse(logo_path)


@app.get("/api/catalog")
def get_catalog():
    presets_enriched = []
    for p in POSTER_PRESETS:
        meta = TEST_MAP.get(p["image"], {})
        presets_enriched.append({
            **p,
            "thumb": PRESET_THUMBS.get(p["image"]),
            "gt_fcr_pct": meta.get("gt_fcr_pct"),
            "p1_f1": meta.get("p1_f1"),
            "p1_iou": meta.get("p1_iou"),
        })
    return {
        "presets": presets_enriched,
        "test_images": TEST_CATALOG,
        "methods": METHODS,
        "calibration_n": PROFILE.get("n_calibration", 58),
    }


@app.post("/api/process/dataset")
def process_dataset_image(req: DatasetRequest):
    if req.image_name not in TEST_MAP:
        raise HTTPException(status_code=404, detail=f"Citra uji '{req.image_name}' tidak ditemukan di katalog.")
    meta = TEST_MAP[req.image_name]
    try:
        rgb, gt = fp.load_image_and_mask(DATASET_DIR, meta["image"], meta["mask"])
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    sanitize_params(req)
    return build_process_response(rgb, gt, meta["image"], req)


@app.post("/api/process/upload")
def process_uploaded_image(req: UploadRequest):
    try:
        bgr = decode_b64_image(req.image_b64, grayscale=False)
        rgb = cv2.cvtColor(cv2.resize(bgr, fp.IMG_SIZE, interpolation=cv2.INTER_LINEAR), cv2.COLOR_BGR2RGB)
        gt = None
        if req.mask_b64:
            raw_mask = decode_b64_image(req.mask_b64, grayscale=True)
            resized_mask = cv2.resize(raw_mask, fp.IMG_SIZE, interpolation=cv2.INTER_NEAREST)
            gt = (resized_mask >= 128).astype(np.uint8)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    sanitize_params(req)
    return build_process_response(rgb, gt, req.filename, req)


@app.post("/api/compare/dataset")
def compare_dataset_image(req: DatasetRequest):
    if req.image_name not in TEST_MAP:
        raise HTTPException(status_code=404, detail=f"Citra uji '{req.image_name}' tidak ditemukan di katalog.")
    meta = TEST_MAP[req.image_name]
    try:
        rgb, gt = fp.load_image_and_mask(DATASET_DIR, meta["image"], meta["mask"])
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    sanitize_params(req)
    return build_compare_response(rgb, gt, meta["image"], req)


@app.post("/api/compare/upload")
def compare_uploaded_image(req: UploadRequest):
    try:
        bgr = decode_b64_image(req.image_b64, grayscale=False)
        rgb = cv2.cvtColor(cv2.resize(bgr, fp.IMG_SIZE, interpolation=cv2.INTER_LINEAR), cv2.COLOR_BGR2RGB)
        gt = None
        if req.mask_b64:
            raw_mask = decode_b64_image(req.mask_b64, grayscale=True)
            resized_mask = cv2.resize(raw_mask, fp.IMG_SIZE, interpolation=cv2.INTER_NEAREST)
            gt = (resized_mask >= 128).astype(np.uint8)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    sanitize_params(req)
    return build_compare_response(rgb, gt, req.filename, req)
