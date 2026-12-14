import json
import os
import time
import cv2
import numpy as np
import pandas as pd
from skimage.feature import graycomatrix, graycoprops
from skimage.metrics import mean_squared_error, peak_signal_noise_ratio, structural_similarity
from sklearn.model_selection import train_test_split

DATASET_DIR = r"F:\Coolyeah\Semester 7\PCD\UTS\archive"
OUTPUT_DIR = r"F:\Coolyeah\Semester 7\PCD\UAS\results"
TABLES_DIR = os.path.join(OUTPUT_DIR, "tables")
IMG_SIZE = (512, 512)
RANDOM_STATE = 42


def load_image_and_mask(dataset_dir, img_name, mask_name):
    img_path = os.path.join(dataset_dir, "Image", img_name)
    mask_path = os.path.join(dataset_dir, "Mask", mask_name)

    bgr = cv2.imread(img_path)
    if bgr is None:
        raise FileNotFoundError(f"Failed to read image: {img_path}")
    rgb = cv2.cvtColor(cv2.resize(bgr, IMG_SIZE, interpolation=cv2.INTER_LINEAR), cv2.COLOR_BGR2RGB)

    raw_mask = cv2.imread(mask_path, cv2.IMREAD_GRAYSCALE)
    if raw_mask is None:
        raise FileNotFoundError(f"Failed to read mask: {mask_path}")
    resized_mask = cv2.resize(raw_mask, IMG_SIZE, interpolation=cv2.INTER_NEAREST)
    gt_bin = (resized_mask >= 128).astype(np.uint8)
    return rgb, gt_bin


def preprocess_image(rgb, clip_limit=2.0, tile_grid=(8, 8)):
    med = cv2.medianBlur(rgb, 5)
    lab = cv2.cvtColor(med, cv2.COLOR_RGB2LAB)
    clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_grid)
    lab_clahe = lab.copy()
    lab_clahe[:, :, 0] = clahe.apply(lab[:, :, 0])
    rgb_prep = cv2.cvtColor(lab_clahe, cv2.COLOR_LAB2RGB)
    return med, lab.astype(np.float32), lab_clahe.astype(np.float32), rgb_prep


def compute_gradient_mag(rgb_med):
    gray = cv2.cvtColor(rgb_med, cv2.COLOR_RGB2GRAY).astype(np.float32)
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    return cv2.magnitude(gx, gy)


def compute_fr_metrics(ref_rgb, proc_rgb):
    mse = float(mean_squared_error(ref_rgb, proc_rgb))
    psnr = float(peak_signal_noise_ratio(ref_rgb, proc_rgb, data_range=255)) if mse > 0 else float("inf")
    ssim = float(structural_similarity(ref_rgb, proc_rgb, channel_axis=2, data_range=255))
    return mse, psnr, ssim


def kmeans_segment(features_hwc, k, standardize=True, seed=RANDOM_STATE, attempts=10):
    """Fit k-means++ centroids on deterministic 4x strided grid (16,384 px) and assign all 262,144 pixels."""
    h, w, d = features_hwc.shape
    z_full = features_hwc.reshape(-1, d).astype(np.float32)
    if standardize:
        mu = z_full.mean(axis=0, keepdims=True)
        sd = z_full.std(axis=0, keepdims=True) + 1e-6
        z_full = (z_full - mu) / sd
    z_sample = z_full.reshape(h, w, d)[::4, ::4, :].reshape(-1, d).copy()
    cv2.setRNGSeed(seed)
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 300, 1e-3)
    _, _, centers = cv2.kmeans(z_sample, k, None, criteria, attempts, cv2.KMEANS_PP_CENTERS)
    dists = np.sum((z_full[:, None, :] - centers[None, :, :]) ** 2, axis=2)
    labels = np.argmin(dists, axis=1)
    return labels.reshape(h, w)


def select_flood_cluster(labels, feature_space, ref_w, ref_l, k, gmag=None, ref_wg=None, ref_lg=None, alpha=0.5):
    color_scale = float(np.linalg.norm(ref_l - ref_w)) + 1e-6
    scores = []
    for cid in range(k):
        mask_c = labels == cid
        if not np.any(mask_c):
            scores.append(-1e9)
            continue
        c_mean = feature_space[mask_c].mean(axis=0)
        color_score = (np.linalg.norm(c_mean - ref_l) - np.linalg.norm(c_mean - ref_w)) / color_scale
        if gmag is not None and ref_wg is not None and ref_lg is not None:
            g_mean = float(gmag[mask_c].mean())
            grad_scale = abs(ref_lg - ref_wg) + 1e-6
            grad_score = (abs(g_mean - ref_lg) - abs(g_mean - ref_wg)) / grad_scale
            scores.append(float(color_score + alpha * grad_score))
        else:
            scores.append(float(color_score))
    best_cluster = int(np.argmax(scores))
    return (labels == best_cluster).astype(np.uint8)


def apply_morphology(mask_bin):
    k_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    k_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    closed = cv2.morphologyEx(mask_bin, cv2.MORPH_CLOSE, k_close)
    opened = cv2.morphologyEx(closed, cv2.MORPH_OPEN, k_open)
    return opened


def compute_masked_glcm_features(gray_u8, mask_bin, levels=32):
    """Quantize flood pixels to 1..levels and reserve 0 for background, then drop row/col 0."""
    angles = [0.0, np.pi / 4.0, np.pi / 2.0, 3.0 * np.pi / 4.0]
    if mask_bin.sum() < 16:
        return {"contrast": np.nan, "correlation": np.nan, "energy": np.nan, "homogeneity": np.nan}

    quant = np.zeros_like(gray_u8, dtype=np.uint8)
    # Map [0, 255] -> [1, levels] exclusively inside predicted flood ROI
    roi_vals = np.floor(gray_u8[mask_bin == 1].astype(np.float32) * levels / 256.0).astype(np.uint8) + 1
    roi_vals = np.clip(roi_vals, 1, levels)
    quant[mask_bin == 1] = roi_vals

    glcm_full = graycomatrix(quant, distances=[1], angles=angles, levels=levels + 1, symmetric=True, normed=False)
    # Exclude background (level 0) pairs so land pixels do not inflate homogeneity/energy
    glcm_roi = glcm_full[1:, 1:, :, :].astype(np.float64)
    sums = glcm_roi.sum(axis=(0, 1), keepdims=True)
    if np.any(sums == 0):
        return {"contrast": np.nan, "correlation": np.nan, "energy": np.nan, "homogeneity": np.nan}
    glcm_norm = glcm_roi / sums

    return {
        "contrast": float(graycoprops(glcm_norm, "contrast").mean()),
        "correlation": float(graycoprops(glcm_norm, "correlation").mean()),
        "energy": float(graycoprops(glcm_norm, "energy").mean()),
        "homogeneity": float(graycoprops(glcm_norm, "homogeneity").mean()),
    }


def compute_unmasked_glcm_features(gray_u8, mask_bin, levels=32):
    """Naive Bitwise-AND GLCM retaining background 0s, computed strictly to quantify contamination bias."""
    angles = [0.0, np.pi / 4.0, np.pi / 2.0, 3.0 * np.pi / 4.0]
    roi = cv2.bitwise_and(gray_u8, gray_u8, mask=mask_bin)
    quant = np.floor(roi.astype(np.float32) * levels / 256.0).astype(np.uint8)
    quant = np.clip(quant, 0, levels - 1)
    glcm = graycomatrix(quant, distances=[1], angles=angles, levels=levels, symmetric=True, normed=True)
    return {
        "contrast": float(graycoprops(glcm, "contrast").mean()),
        "correlation": float(graycoprops(glcm, "correlation").mean()),
        "energy": float(graycoprops(glcm, "energy").mean()),
        "homogeneity": float(graycoprops(glcm, "homogeneity").mean()),
    }


def pixel_metrics(pred, gt):
    tp = int(((pred == 1) & (gt == 1)).sum())
    tn = int(((pred == 0) & (gt == 0)).sum())
    fp = int(((pred == 1) & (gt == 0)).sum())
    fn = int(((pred == 0) & (gt == 1)).sum())
    total = tp + tn + fp + fn
    acc = (tp + tn) / total
    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * tp) / (2 * tp + fp + fn) if (2 * tp + fp + fn) > 0 else 0.0
    iou = tp / (tp + fp + fn) if (tp + fp + fn) > 0 else 0.0
    fcr_pred = float(pred.mean() * 100.0)
    fcr_gt = float(gt.mean() * 100.0)
    return {
        "tp": tp, "tn": tn, "fp": fp, "fn": fn,
        "accuracy": acc * 100.0,
        "precision": prec * 100.0,
        "recall": rec * 100.0,
        "f1": f1 * 100.0,
        "iou": iou * 100.0,
        "fcr_pred": fcr_pred,
        "fcr_gt": fcr_gt,
        "fcr_abs_err": abs(fcr_pred - fcr_gt),
    }


def calibrate_profiles(cal_df, dataset_dir):
    w_rgb, l_rgb = [], []
    w_lab, l_lab = [], []
    w_labc, l_labc = [], []
    w_grad, l_grad = [], []

    for _, row in cal_df.iterrows():
        rgb, gt = load_image_and_mask(dataset_dir, row["Image"], row["Mask"])
        med, lab, lab_c, _ = preprocess_image(rgb)
        gmag = compute_gradient_mag(med)
        m = gt == 1
        w_rgb.append(rgb[m].mean(axis=0))
        l_rgb.append(rgb[~m].mean(axis=0))
        w_lab.append(lab[m].mean(axis=0))
        l_lab.append(lab[~m].mean(axis=0))
        w_labc.append(lab_c[m].mean(axis=0))
        l_labc.append(lab_c[~m].mean(axis=0))
        w_grad.append(gmag[m].mean())
        l_grad.append(gmag[~m].mean())

    return {
        "n_calibration": int(len(cal_df)),
        "ref_water_rgb": [round(float(x), 4) for x in np.mean(w_rgb, axis=0)],
        "ref_land_rgb": [round(float(x), 4) for x in np.mean(l_rgb, axis=0)],
        "ref_water_lab": [round(float(x), 4) for x in np.mean(w_lab, axis=0)],
        "ref_land_lab": [round(float(x), 4) for x in np.mean(l_lab, axis=0)],
        "ref_water_lab_clahe": [round(float(x), 4) for x in np.mean(w_labc, axis=0)],
        "ref_land_lab_clahe": [round(float(x), 4) for x in np.mean(l_labc, axis=0)],
        "ref_water_grad": round(float(np.mean(w_grad)), 4),
        "ref_land_grad": round(float(np.mean(l_grad)), 4),
        "alpha_grad": 0.5,
    }


def run_all_scenarios_on_image(rgb, profile):
    med, lab, lab_c, rgb_prep = preprocess_image(rgb)
    gmag = compute_gradient_mag(med)

    ref_w_rgb = np.array(profile["ref_water_rgb"], dtype=np.float32)
    ref_l_rgb = np.array(profile["ref_land_rgb"], dtype=np.float32)
    ref_w_lab = np.array(profile["ref_water_lab"], dtype=np.float32)
    ref_l_lab = np.array(profile["ref_land_lab"], dtype=np.float32)
    ref_w_labc = np.array(profile["ref_water_lab_clahe"], dtype=np.float32)
    ref_l_labc = np.array(profile["ref_land_lab_clahe"], dtype=np.float32)
    ref_wg = profile["ref_water_grad"]
    ref_lg = profile["ref_land_grad"]
    alpha = profile["alpha_grad"]

    gray_raw = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    _, otsu_bin = cv2.threshold(gray_raw, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    m_b1 = (otsu_bin > 0).astype(np.uint8)

    lbl_rgb = kmeans_segment(rgb.astype(np.float32), k=2)
    m_b2 = apply_morphology(select_flood_cluster(lbl_rgb, rgb.astype(np.float32), ref_w_rgb, ref_l_rgb, 2))

    lbl_ab = kmeans_segment(lab[:, :, 1:], k=2)
    m_a1 = apply_morphology(select_flood_cluster(lbl_ab, lab[:, :, 1:], ref_w_lab[1:], ref_l_lab[1:], 2))

    lbl_lab = kmeans_segment(lab, k=2)
    m_a2 = apply_morphology(select_flood_cluster(lbl_lab, lab, ref_w_lab, ref_l_lab, 2, gmag, ref_wg, ref_lg, alpha))

    lbl_p1 = kmeans_segment(lab_c, k=2)
    m_p1 = apply_morphology(select_flood_cluster(lbl_p1, lab_c, ref_w_labc, ref_l_labc, 2, gmag, ref_wg, ref_lg, alpha))

    lbl_p2 = kmeans_segment(lab_c, k=3)
    m_p2 = apply_morphology(select_flood_cluster(lbl_p2, lab_c, ref_w_labc, ref_l_labc, 3, gmag, ref_wg, ref_lg, alpha))

    return {
        "med": med,
        "lab": lab,
        "lab_c": lab_c,
        "rgb_prep": rgb_prep,
        "masks": {
            "B1_Otsu_Grayscale": m_b1,
            "B2_KMeans_RGB": m_b2,
            "A1_KMeans_ab": m_a1,
            "A2_KMeans_Lab_NoCLAHE": m_a2,
            "P1_Proposed_CLAHE_Lab_K2": m_p1,
            "P2_Proposed_CLAHE_Lab_K3": m_p2,
        },
    }


def summarize_scenario(records):
    df = pd.DataFrame(records)
    tp = int(df["tp"].sum())
    tn = int(df["tn"].sum())
    fp = int(df["fp"].sum())
    fn = int(df["fn"].sum())
    pooled_acc = (tp + tn) / (tp + tn + fp + fn) * 100.0
    pooled_prec = tp / (tp + fp) * 100.0 if (tp + fp) > 0 else 0.0
    pooled_rec = tp / (tp + fn) * 100.0 if (tp + fn) > 0 else 0.0
    pooled_f1 = 2 * tp / (2 * tp + fp + fn) * 100.0 if (2 * tp + fp + fn) > 0 else 0.0
    pooled_iou = tp / (tp + fp + fn) * 100.0 if (tp + fp + fn) > 0 else 0.0
    return {
        "Macro_Acc": df["accuracy"].mean(),
        "SD_Acc": df["accuracy"].std(),
        "Macro_Prec": df["precision"].mean(),
        "Macro_Rec": df["recall"].mean(),
        "Macro_F1": df["f1"].mean(),
        "SD_F1": df["f1"].std(),
        "Macro_IoU": df["iou"].mean(),
        "Pooled_Acc": pooled_acc,
        "Pooled_Prec": pooled_prec,
        "Pooled_Rec": pooled_rec,
        "Pooled_F1": pooled_f1,
        "Pooled_IoU": pooled_iou,
        "MAE_FCR_pp": df["fcr_abs_err"].mean(),
        "TP_total": tp,
        "TN_total": tn,
        "FP_total": fp,
        "FN_total": fn,
    }


def main():
    os.makedirs(TABLES_DIR, exist_ok=True)
    t_start = time.time()

    meta = pd.read_csv(os.path.join(DATASET_DIR, "metadata.csv"))
    covs = []
    for _, row in meta.iterrows():
        _, gt = load_image_and_mask(DATASET_DIR, row["Image"], row["Mask"])
        covs.append(float(gt.mean() * 100.0))
    meta["gt_fcr_pct"] = covs
    meta["fcr_quartile"] = pd.qcut(meta["gt_fcr_pct"], q=4, labels=False)

    cal_df, test_df = train_test_split(
        meta, test_size=0.8, random_state=RANDOM_STATE, stratify=meta["fcr_quartile"]
    )
    meta["subset"] = "test"
    meta.loc[cal_df.index, "subset"] = "calibration"
    meta.to_csv(os.path.join(TABLES_DIR, "split_info.csv"), index=False)

    print(f"Dataset split saved: {len(cal_df)} calibration, {len(test_df)} test.")

    # Step 1: Calibrate reference profiles on 58 calibration images only
    profile = calibrate_profiles(cal_df, DATASET_DIR)
    with open(os.path.join(TABLES_DIR, "calibration_profile.json"), "w", encoding="utf-8") as f:
        json.dump(profile, f, indent=2)
    print("Calibration profile saved:", profile)

    # Step 2: Evaluate all 6 scenarios + FR + Masked GLCM on 232 unseen test images
    scenario_names = [
        "B1_Otsu_Grayscale",
        "B2_KMeans_RGB",
        "A1_KMeans_ab",
        "A2_KMeans_Lab_NoCLAHE",
        "P1_Proposed_CLAHE_Lab_K2",
        "P2_Proposed_CLAHE_Lab_K3",
    ]
    scenario_records = {name: [] for name in scenario_names}
    fr_records = []
    p1_detail_records = []

    for idx, (_, row) in enumerate(test_df.iterrows(), start=1):
        img_name, mask_name = row["Image"], row["Mask"]
        rgb, gt = load_image_and_mask(DATASET_DIR, img_name, mask_name)
        out = run_all_scenarios_on_image(rgb, profile)

        # Full-Reference metrics: Median-only and Median+CLAHE vs resized original RGB
        mse_med, psnr_med, ssim_med = compute_fr_metrics(rgb, out["med"])
        mse_prep, psnr_prep, ssim_prep = compute_fr_metrics(rgb, out["rgb_prep"])
        fr_records.append({
            "Image": img_name,
            "MSE_Median": mse_med,
            "PSNR_Median": psnr_med,
            "SSIM_Median": ssim_med,
            "MSE_Median_CLAHE": mse_prep,
            "PSNR_Median_CLAHE": psnr_prep,
            "SSIM_Median_CLAHE": ssim_prep,
        })

        for name in scenario_names:
            m_res = pixel_metrics(out["masks"][name], gt)
            m_res["Image"] = img_name
            scenario_records[name].append(m_res)

        # GLCM on P1 predicted ROI (Masked vs Unmasked) + GT ROI (for water vs land comparison)
        gray_orig = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        m_p1 = out["masks"]["P1_Proposed_CLAHE_Lab_K2"]
        glcm_masked = compute_masked_glcm_features(gray_orig, m_p1, levels=32)
        glcm_unmasked = compute_unmasked_glcm_features(gray_orig, m_p1, levels=32)
        glcm_gt_water = compute_masked_glcm_features(gray_orig, gt, levels=32)
        glcm_gt_land = compute_masked_glcm_features(gray_orig, (1 - gt).astype(np.uint8), levels=32)

        p1_row = dict(scenario_records["P1_Proposed_CLAHE_Lab_K2"][-1])
        p1_row["PSNR_Median_CLAHE"] = psnr_prep
        p1_row["SSIM_Median_CLAHE"] = ssim_prep
        for k, v in glcm_masked.items():
            p1_row[f"GLCM_Masked_{k}"] = v
        for k, v in glcm_unmasked.items():
            p1_row[f"GLCM_Unmasked_{k}"] = v
        for k, v in glcm_gt_water.items():
            p1_row[f"GLCM_GTWater_{k}"] = v
        for k, v in glcm_gt_land.items():
            p1_row[f"GLCM_GTLand_{k}"] = v
        p1_detail_records.append(p1_row)

        if idx % 40 == 0 or idx == len(test_df):
            print(f"Processed {idx}/{len(test_df)} test images ({time.time() - t_start:.1f}s)")

    # Save FR tables
    df_fr = pd.DataFrame(fr_records)
    df_fr.to_csv(os.path.join(TABLES_DIR, "fr_per_image_test232.csv"), index=False)
    fr_summary = pd.DataFrame([
        {
            "Tahap": "Median Filter 5x5",
            "MSE_Mean": df_fr["MSE_Median"].mean(),
            "MSE_SD": df_fr["MSE_Median"].std(),
            "PSNR_Mean_dB": df_fr["PSNR_Median"].mean(),
            "PSNR_SD_dB": df_fr["PSNR_Median"].std(),
            "SSIM_Mean": df_fr["SSIM_Median"].mean(),
            "SSIM_SD": df_fr["SSIM_Median"].std(),
        },
        {
            "Tahap": "Median Filter 5x5 + CLAHE (L*)",
            "MSE_Mean": df_fr["MSE_Median_CLAHE"].mean(),
            "MSE_SD": df_fr["MSE_Median_CLAHE"].std(),
            "PSNR_Mean_dB": df_fr["PSNR_Median_CLAHE"].mean(),
            "PSNR_SD_dB": df_fr["PSNR_Median_CLAHE"].std(),
            "SSIM_Mean": df_fr["SSIM_Median_CLAHE"].mean(),
            "SSIM_SD": df_fr["SSIM_Median_CLAHE"].std(),
        },
    ])
    fr_summary.to_csv(os.path.join(TABLES_DIR, "fr_preprocessing_summary.csv"), index=False)

    # Save Ablation & Baseline summary table
    summary_rows = []
    for name in scenario_names:
        s = summarize_scenario(scenario_records[name])
        s["Scenario"] = name
        summary_rows.append(s)
    df_ablation = pd.DataFrame(summary_rows).set_index("Scenario")
    df_ablation.to_csv(os.path.join(TABLES_DIR, "ablation_summary_test232.csv"))

    # Save P1 detailed per-image results + GLCM summary
    df_p1 = pd.DataFrame(p1_detail_records)
    df_p1.to_csv(os.path.join(TABLES_DIR, "test232_per_image_P1.csv"), index=False)

    glcm_summary = pd.DataFrame([
        {
            "Mode": "Masked GLCM (ROI Prediksi P1)",
            "Contrast_Mean": df_p1["GLCM_Masked_contrast"].mean(),
            "Contrast_SD": df_p1["GLCM_Masked_contrast"].std(),
            "Correlation_Mean": df_p1["GLCM_Masked_correlation"].mean(),
            "Correlation_SD": df_p1["GLCM_Masked_correlation"].std(),
            "Energy_Mean": df_p1["GLCM_Masked_energy"].mean(),
            "Energy_SD": df_p1["GLCM_Masked_energy"].std(),
            "Homogeneity_Mean": df_p1["GLCM_Masked_homogeneity"].mean(),
            "Homogeneity_SD": df_p1["GLCM_Masked_homogeneity"].std(),
        },
        {
            "Mode": "Naive Bitwise-AND GLCM (Terkontaminasi 0)",
            "Contrast_Mean": df_p1["GLCM_Unmasked_contrast"].mean(),
            "Contrast_SD": df_p1["GLCM_Unmasked_contrast"].std(),
            "Correlation_Mean": df_p1["GLCM_Unmasked_correlation"].mean(),
            "Correlation_SD": df_p1["GLCM_Unmasked_correlation"].std(),
            "Energy_Mean": df_p1["GLCM_Unmasked_energy"].mean(),
            "Energy_SD": df_p1["GLCM_Unmasked_energy"].std(),
            "Homogeneity_Mean": df_p1["GLCM_Unmasked_homogeneity"].mean(),
            "Homogeneity_SD": df_p1["GLCM_Unmasked_homogeneity"].std(),
        },
        {
            "Mode": "Masked GLCM (Ground-Truth Air)",
            "Contrast_Mean": df_p1["GLCM_GTWater_contrast"].mean(),
            "Contrast_SD": df_p1["GLCM_GTWater_contrast"].std(),
            "Correlation_Mean": df_p1["GLCM_GTWater_correlation"].mean(),
            "Correlation_SD": df_p1["GLCM_GTWater_correlation"].std(),
            "Energy_Mean": df_p1["GLCM_GTWater_energy"].mean(),
            "Energy_SD": df_p1["GLCM_GTWater_energy"].std(),
            "Homogeneity_Mean": df_p1["GLCM_GTWater_homogeneity"].mean(),
            "Homogeneity_SD": df_p1["GLCM_GTWater_homogeneity"].std(),
        },
        {
            "Mode": "Masked GLCM (Ground-Truth Daratan)",
            "Contrast_Mean": df_p1["GLCM_GTLand_contrast"].mean(),
            "Contrast_SD": df_p1["GLCM_GTLand_contrast"].std(),
            "Correlation_Mean": df_p1["GLCM_GTLand_correlation"].mean(),
            "Correlation_SD": df_p1["GLCM_GTLand_correlation"].std(),
            "Energy_Mean": df_p1["GLCM_GTLand_energy"].mean(),
            "Energy_SD": df_p1["GLCM_GTLand_energy"].std(),
            "Homogeneity_Mean": df_p1["GLCM_GTLand_homogeneity"].mean(),
            "Homogeneity_SD": df_p1["GLCM_GTLand_homogeneity"].std(),
        },
    ])
    glcm_summary.to_csv(os.path.join(TABLES_DIR, "glcm_summary_test232.csv"), index=False)

    print("\n=== FULL-REFERENCE PREPROCESSING SUMMARY (232 TEST IMAGES) ===")
    print(fr_summary.round(4).to_string(index=False))
    print("\n=== SEGMENTATION ABLATION & BASELINE SUMMARY (232 TEST IMAGES) ===")
    cols = ["Macro_Acc", "Macro_Prec", "Macro_Rec", "Macro_F1", "Macro_IoU", "Pooled_Acc", "Pooled_F1", "Pooled_IoU", "MAE_FCR_pp"]
    print(df_ablation[cols].round(2).to_string())
    print("\n=== GLCM SUMMARY (232 TEST IMAGES) ===")
    print(glcm_summary.round(4).to_string(index=False))
    print(f"\nTotal runtime: {time.time() - t_start:.1f}s")


if __name__ == "__main__":
    main()
