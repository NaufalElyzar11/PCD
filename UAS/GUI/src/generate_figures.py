import json
import os
import cv2
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from flood_pipeline import (
    DATASET_DIR,
    OUTPUT_DIR,
    TABLES_DIR,
    load_image_and_mask,
    preprocess_image,
    run_all_scenarios_on_image,
)

FIGURES_DIR = os.path.join(OUTPUT_DIR, "figures")


def make_contour_overlay(rgb, pred_mask, gt_mask=None):
    vis = rgb.copy()
    # Semi-transparent cyan-blue fill for predicted flood area
    tint = vis.copy()
    tint[pred_mask == 1] = (30, 144, 255)
    vis = cv2.addWeighted(vis, 0.72, tint, 0.28, 0)
    contours, _ = cv2.findContours(pred_mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(vis, contours, -1, (255, 220, 0), 2)
    if gt_mask is not None:
        gt_cnt, _ = cv2.findContours(gt_mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(vis, gt_cnt, -1, (0, 230, 118), 1)
    return vis


def make_error_map(pred, gt):
    # TP: green, FP: red, FN: blue, TN: dark slate
    err = np.full((pred.shape[0], pred.shape[1], 3), (30, 41, 59), dtype=np.uint8)
    err[(pred == 1) & (gt == 1)] = (34, 197, 94)
    err[(pred == 1) & (gt == 0)] = (239, 68, 68)
    err[(pred == 0) & (gt == 1)] = (59, 130, 246)
    return err


def fig1_preprocessing(df_p1, df_fr, meta_map):
    # Pick 2 diverse test images with solid segmentation (medium & high flood coverage)
    good = df_p1[(df_p1["f1"] >= 82) & (df_p1["fcr_gt"].between(25, 65))].sort_values("f1", ascending=False)
    picks = good["Image"].iloc[[0, min(8, len(good) - 1)]].tolist()
    fr_idx = df_fr.set_index("Image")

    fig, axes = plt.subplots(2, 4, figsize=(12.2, 6.1), dpi=450)
    for row_i, img_name in enumerate(picks):
        rgb, _ = load_image_and_mask(DATASET_DIR, img_name, meta_map[img_name])
        med, lab, lab_c, rgb_prep = preprocess_image(rgb)
        fr_r = fr_idx.loc[img_name]

        axes[row_i, 0].imshow(rgb, interpolation="lanczos")
        axes[row_i, 0].set_title(f"Citra Asli ({img_name})", fontsize=10.5, fontweight="bold")
        axes[row_i, 0].axis("off")

        axes[row_i, 1].imshow(med, interpolation="lanczos")
        axes[row_i, 1].set_title(
            f"Median Filter 5x5\nPSNR={fr_r['PSNR_Median']:.2f} dB | SSIM={fr_r['SSIM_Median']:.3f}",
            fontsize=9.6,
        )
        axes[row_i, 1].axis("off")

        axes[row_i, 2].imshow(rgb_prep, interpolation="lanczos")
        axes[row_i, 2].set_title(
            f"Median + CLAHE (L*)\nPSNR={fr_r['PSNR_Median_CLAHE']:.2f} dB | SSIM={fr_r['SSIM_Median_CLAHE']:.3f}",
            fontsize=9.6,
        )
        axes[row_i, 2].axis("off")

        # Histogram of L* before vs after CLAHE
        l_before = lab[:, :, 0].ravel()
        l_after = lab_c[:, :, 0].ravel()
        axes[row_i, 3].hist(l_before, bins=48, range=(0, 255), alpha=0.55, color="#475569", label="L* Sebelum CLAHE")
        axes[row_i, 3].hist(l_after, bins=48, range=(0, 255), alpha=0.55, color="#0284C7", label="L* Sesudah CLAHE")
        axes[row_i, 3].set_title("Distribusi Kanal Luminansi L*", fontsize=9.8, fontweight="bold")
        axes[row_i, 3].set_xlabel("Intensitas L* (0-255)", fontsize=8.8)
        axes[row_i, 3].set_ylabel("Frekuensi Piksel", fontsize=8.8)
        axes[row_i, 3].tick_params(labelsize=8.0)
        axes[row_i, 3].legend(fontsize=7.8, frameon=True)
        axes[row_i, 3].grid(alpha=0.25, linestyle="--")

    plt.tight_layout(pad=0.9)
    out = os.path.join(FIGURES_DIR, "fig4_1_preprocessing_before_after.png")
    plt.savefig(out, dpi=450, bbox_inches="tight", facecolor="white")
    plt.close()
    print("Saved:", out)


def fig2_ablation_bar(df_ab):
    labels_map = {
        "B1_Otsu_Grayscale": "B1: Otsu\nGrayscale",
        "B2_KMeans_RGB": "B2: K-Means\nRGB (K=2)",
        "A1_KMeans_ab": "A1: K-Means\na*b* (K=2)",
        "A2_KMeans_Lab_NoCLAHE": "A2: K-Means\nL*a*b* (No CLAHE)",
        "P1_Proposed_CLAHE_Lab_K2": "P1: Usulan\nCLAHE+L*a*b* (K=2)",
        "P2_Proposed_CLAHE_Lab_K3": "P2: Usulan\nCLAHE+L*a*b* (K=3)",
    }
    order = list(labels_map.keys())
    sub = df_ab.loc[order]

    metrics = ["Macro_Acc", "Macro_Prec", "Macro_Rec", "Macro_F1", "Macro_IoU"]
    m_names = ["Accuracy", "Precision", "Recall", "F1-Score", "IoU"]
    colors = ["#1E3A5F", "#0284C7", "#0D9488", "#D97706", "#B91C1C"]

    x = np.arange(len(order))
    width = 0.155
    fig, ax = plt.subplots(figsize=(11.2, 5.1), dpi=450)
    for idx, (col, mname, clr) in enumerate(zip(metrics, m_names, colors)):
        offset = (idx - 2) * width
        vals = sub[col].values
        bars = ax.bar(x + offset, vals, width, label=mname, color=clr, edgecolor="white", linewidth=0.6)
        for b, v in zip(bars, vals):
            if col in ("Macro_F1", "Macro_IoU"):
                ax.text(b.get_x() + b.get_width() / 2, v + 1.0, f"{v:.1f}", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=clr)

    ax.axhline(80.9, color="#64748B", linestyle="--", linewidth=1.25, label="Acuan F1 Simantiris & Panagiotakis (2024): 80,9%")
    ax.set_xticks(x)
    ax.set_xticklabels([labels_map[k] for k in order], fontsize=9.2)
    ax.set_ylabel("Nilai Metrik (%)", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0, 108)
    ax.set_title("Perbandingan Kinerja Baseline, Ablation, dan Metode Usulan (232 Citra Uji, Macro-Average)", fontsize=11.5, fontweight="bold", pad=10)
    ax.grid(axis="y", alpha=0.28, linestyle="--")
    ax.legend(loc="upper left", ncol=3, fontsize=8.4, frameon=True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()
    out = os.path.join(FIGURES_DIR, "fig4_2_ablation_comparison_bar.png")
    plt.savefig(out, dpi=450, bbox_inches="tight", facecolor="white")
    plt.close()
    print("Saved:", out)


def fig3_good_cases(df_p1, profile, meta_map):
    # Pick 3 strong cases across different flood coverage tiers
    c1 = df_p1[(df_p1["fcr_gt"].between(18, 35)) & (df_p1["f1"] >= 80)].sort_values("f1", ascending=False)
    c2 = df_p1[(df_p1["fcr_gt"].between(36, 55)) & (df_p1["f1"] >= 85)].sort_values("f1", ascending=False)
    c3 = df_p1[(df_p1["fcr_gt"] >= 56) & (df_p1["f1"] >= 88)].sort_values("f1", ascending=False)
    picks = []
    for cand in (c1, c2, c3):
        if len(cand) > 0:
            picks.append(cand.iloc[0]["Image"])
    # Fallback if any bucket empty
    if len(picks) < 3:
        picks = df_p1.sort_values("f1", ascending=False)["Image"].head(3).tolist()

    p1_idx = df_p1.set_index("Image")
    fig, axes = plt.subplots(len(picks), 5, figsize=(13.0, 2.8 * len(picks)), dpi=450)
    col_titles = ["Citra Asli (RGB)", "Praproses (Median + CLAHE)", "Ground-Truth Mask", "Mask Prediksi (P1)", "Overlay Kontur (Kuning=Pred, Hijau=GT)"]

    for r_i, img_name in enumerate(picks):
        rgb, gt = load_image_and_mask(DATASET_DIR, img_name, meta_map[img_name])
        out = run_all_scenarios_on_image(rgb, profile)
        pred = out["masks"]["P1_Proposed_CLAHE_Lab_K2"]
        overlay = make_contour_overlay(rgb, pred, gt)
        row_m = p1_idx.loc[img_name]

        imgs = [rgb, out["rgb_prep"], gt * 255, pred * 255, overlay]
        cmaps = [None, None, "gray", "gray", None]
        interps = ["lanczos", "lanczos", "nearest", "nearest", "lanczos"]
        for c_i in range(5):
            axes[r_i, c_i].imshow(imgs[c_i], cmap=cmaps[c_i], interpolation=interps[c_i])
            axes[r_i, c_i].axis("off")
            if r_i == 0:
                axes[r_i, c_i].set_title(col_titles[c_i], fontsize=9.6, fontweight="bold")
        axes[r_i, 0].text(
            0.02, 0.04, f"{img_name}", transform=axes[r_i, 0].transAxes,
            color="white", fontsize=8.8, fontweight="bold",
            bbox=dict(facecolor="black", alpha=0.68, pad=2.5, edgecolor="none"),
        )
        axes[r_i, 4].text(
            0.02, 0.04,
            f"F1={row_m['f1']:.1f}% | IoU={row_m['iou']:.1f}%\nLuas Pred={row_m['fcr_pred']:.1f}% (GT={row_m['fcr_gt']:.1f}%)",
            transform=axes[r_i, 4].transAxes,
            color="white", fontsize=8.0, fontweight="bold",
            bbox=dict(facecolor="black", alpha=0.75, pad=3, edgecolor="none"),
        )

    plt.tight_layout(pad=0.55)
    out_p = os.path.join(FIGURES_DIR, "fig4_3_segmentation_good_cases.png")
    plt.savefig(out_p, dpi=450, bbox_inches="tight", facecolor="white")
    plt.close()
    print("Saved:", out_p, "| picks:", picks)
    return picks


def fig4_failure_cases(df_p1, profile, meta_map):
    # Pick 2 informative challenging cases: one high FP (small water area), one high FN (shadow/dark water)
    low_prec = df_p1[(df_p1["fcr_gt"] < 25) & (df_p1["precision"] < 40)].sort_values("f1", ascending=True)
    low_rec = df_p1[(df_p1["fcr_gt"] > 30) & (df_p1["recall"] < 75)].sort_values("recall", ascending=True)
    picks = []
    if len(low_prec) > 0:
        picks.append(low_prec.iloc[min(2, len(low_prec) - 1)]["Image"])
    if len(low_rec) > 0:
        picks.append(low_rec.iloc[min(1, len(low_rec) - 1)]["Image"])
    if len(picks) < 2:
        picks = df_p1.sort_values("f1", ascending=True)["Image"].head(2).tolist()

    p1_idx = df_p1.set_index("Image")
    fig, axes = plt.subplots(len(picks), 4, figsize=(11.8, 3.05 * len(picks)), dpi=450)
    col_titles = ["Citra Asli (RGB)", "Ground-Truth Mask", "Mask Prediksi (P1)", "Peta Galat (Hijau=TP, Merah=FP, Biru=FN)"]

    for r_i, img_name in enumerate(picks):
        rgb, gt = load_image_and_mask(DATASET_DIR, img_name, meta_map[img_name])
        out = run_all_scenarios_on_image(rgb, profile)
        pred = out["masks"]["P1_Proposed_CLAHE_Lab_K2"]
        emap = make_error_map(pred, gt)
        row_m = p1_idx.loc[img_name]

        imgs = [rgb, gt * 255, pred * 255, emap]
        cmaps = [None, "gray", "gray", None]
        interps = ["lanczos", "nearest", "nearest", "nearest"]
        for c_i in range(4):
            axes[r_i, c_i].imshow(imgs[c_i], cmap=cmaps[c_i], interpolation=interps[c_i])
            axes[r_i, c_i].axis("off")
            if r_i == 0:
                axes[r_i, c_i].set_title(col_titles[c_i], fontsize=9.8, fontweight="bold")
        axes[r_i, 0].text(
            0.02, 0.04, f"{img_name}", transform=axes[r_i, 0].transAxes,
            color="white", fontsize=8.8, fontweight="bold",
            bbox=dict(facecolor="black", alpha=0.68, pad=2.5, edgecolor="none"),
        )
        axes[r_i, 3].text(
            0.02, 0.04,
            f"F1={row_m['f1']:.1f}% | Prec={row_m['precision']:.1f}% | Rec={row_m['recall']:.1f}%\nLuas Pred={row_m['fcr_pred']:.1f}% vs GT={row_m['fcr_gt']:.1f}%",
            transform=axes[r_i, 3].transAxes,
            color="white", fontsize=8.2, fontweight="bold",
            bbox=dict(facecolor="black", alpha=0.78, pad=3, edgecolor="none"),
        )

    plt.tight_layout(pad=0.55)
    out_p = os.path.join(FIGURES_DIR, "fig4_4_segmentation_failure_cases.png")
    plt.savefig(out_p, dpi=450, bbox_inches="tight", facecolor="white")
    plt.close()
    print("Saved:", out_p, "| failure picks:", picks)
    return picks


def fig5_fcr_and_glcm(df_p1, df_glcm):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 4.7), dpi=450)

    # Panel A: Flood Coverage Ratio Scatter
    gt_fcr = df_p1["fcr_gt"].values
    pr_fcr = df_p1["fcr_pred"].values
    r_val = float(np.corrcoef(gt_fcr, pr_fcr)[0, 1])
    mae_val = float(df_p1["fcr_abs_err"].mean())

    ax1.scatter(gt_fcr, pr_fcr, alpha=0.62, s=28, color="#0284C7", edgecolors="#0F172A", linewidths=0.4, label="Citra Uji (n = 232)")
    ax1.plot([0, 100], [0, 100], color="#B91C1C", linestyle="--", linewidth=1.4, label="Garis Ideal (y = x)")
    ax1.set_xlim(0, 100)
    ax1.set_ylim(0, 100)
    ax1.set_xlabel("Flood Coverage Ratio Ground-Truth (%)", fontsize=10.0, fontweight="bold")
    ax1.set_ylabel("Flood Coverage Ratio Prediksi P1 (%)", fontsize=10.0, fontweight="bold")
    ax1.set_title(f"(a) Estimasi Luas Genangan (r = {r_val:.3f}, MAE = {mae_val:.2f}%)", fontsize=10.5, fontweight="bold")
    ax1.grid(alpha=0.25, linestyle="--")
    ax1.legend(loc="lower right", fontsize=8.5, frameon=True)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Panel B: Masked GLCM (Water Pred, Water GT, Land GT) vs Naive Bitwise-AND GLCM
    feats = ["Correlation_Mean", "Energy_Mean", "Homogeneity_Mean"]
    feat_labels = ["Correlation", "Energy", "Homogeneity"]
    modes = df_glcm["Mode"].tolist()
    short_modes = ["Masked GLCM\n(ROI Prediksi P1)", "Naive Bitwise-AND\n(Terkontaminasi 0)", "Masked GLCM\n(Air Ground-Truth)", "Masked GLCM\n(Daratan Ground-Truth)"]
    colors = ["#0284C7", "#DC2626", "#0D9488", "#64748B"]

    x = np.arange(len(feats))
    w = 0.19
    for i, (m_lbl, clr) in enumerate(zip(short_modes, colors)):
        vals = [float(df_glcm.loc[i, f]) for f in feats]
        offset = (i - 1.5) * w
        bars = ax2.bar(x + offset, vals, w, label=m_lbl, color=clr, edgecolor="white", linewidth=0.55)
        for b, v in zip(bars, vals):
            ax2.text(b.get_x() + b.get_width() / 2, v + 0.015, f"{v:.2f}", ha="center", va="bottom", fontsize=7.8, fontweight="bold", color=clr)

    ax2.set_xticks(x)
    ax2.set_xticklabels(feat_labels, fontsize=10.0, fontweight="bold")
    ax2.set_ylabel("Nilai Rata-rata Fitur (Rentang 0-1)", fontsize=10.0, fontweight="bold")
    ax2.set_ylim(0, 1.15)
    ax2.set_title("(b) Perbandingan Masked GLCM vs Naive Bitwise-AND GLCM", fontsize=10.5, fontweight="bold")
    ax2.grid(axis="y", alpha=0.25, linestyle="--")
    ax2.legend(loc="upper right", fontsize=8.0, frameon=True, ncol=2)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    plt.tight_layout(pad=1.0)
    out = os.path.join(FIGURES_DIR, "fig4_5_fcr_and_glcm.png")
    plt.savefig(out, dpi=450, bbox_inches="tight", facecolor="white")
    plt.close()
    print("Saved:", out)


def fig6_confusion_matrix(df_ab):
    row = df_ab.loc["P1_Proposed_CLAHE_Lab_K2"]
    cm = np.array([[row["TN_total"], row["FP_total"]], [row["FN_total"], row["TP_total"]]], dtype=np.float64)
    total = cm.sum()
    cm_pct = cm / total * 100.0

    fig, ax = plt.subplots(figsize=(6.2, 5.0), dpi=450)
    im = ax.imshow(cm_pct, cmap="Blues", vmin=0, vmax=60)
    cbar = plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label("Proporsi dari Total Piksel (%)", fontsize=9.2)

    labels_grid = [["TN", "FP"], ["FN", "TP"]]
    for i in range(2):
        for j in range(2):
            val_m = cm[i, j] / 1e6
            pct = cm_pct[i, j]
            txt_color = "white" if pct > 32 else "#0F172A"
            ax.text(
                j, i,
                f"{labels_grid[i][j]}\n{val_m:.2f} jt piksel\n({pct:.2f}%)",
                ha="center", va="center", fontsize=10.5, fontweight="bold", color=txt_color
            )

    ax.set_xticks([0, 1])
    ax.set_yticks([0, 1])
    ax.set_xticklabels(["Prediksi: Non-Banjir (0)", "Prediksi: Banjir (1)"], fontsize=9.6, fontweight="bold")
    ax.set_yticklabels(["Aktual: Non-Banjir (0)", "Aktual: Banjir (1)"], fontsize=9.6, fontweight="bold")
    ax.set_title(
        f"Pooled Confusion Matrix Metode Usulan P1\n(232 Citra Uji = {total / 1e6:.2f} Juta Piksel)",
        fontsize=10.8, fontweight="bold", pad=10
    )

    plt.tight_layout()
    out = os.path.join(FIGURES_DIR, "fig4_6_confusion_matrix_pooled.png")
    plt.savefig(out, dpi=450, bbox_inches="tight", facecolor="white")
    plt.close()
    print("Saved:", out)


def main():
    os.makedirs(FIGURES_DIR, exist_ok=True)
    plt.rcParams["font.family"] = "DejaVu Sans"

    df_split = pd.read_csv(os.path.join(TABLES_DIR, "split_info.csv"))
    meta_map = dict(zip(df_split["Image"], df_split["Mask"]))
    df_p1 = pd.read_csv(os.path.join(TABLES_DIR, "test232_per_image_P1.csv"))
    df_fr = pd.read_csv(os.path.join(TABLES_DIR, "fr_per_image_test232.csv"))
    df_ab = pd.read_csv(os.path.join(TABLES_DIR, "ablation_summary_test232.csv")).set_index("Scenario")
    df_glcm = pd.read_csv(os.path.join(TABLES_DIR, "glcm_summary_test232.csv"))
    with open(os.path.join(TABLES_DIR, "calibration_profile.json"), "r", encoding="utf-8") as f:
        profile = json.load(f)

    fig1_preprocessing(df_p1, df_fr, meta_map)
    fig2_ablation_bar(df_ab)
    good_picks = fig3_good_cases(df_p1, profile, meta_map)
    fail_picks = fig4_failure_cases(df_p1, profile, meta_map)
    fig5_fcr_and_glcm(df_p1, df_glcm)
    fig6_confusion_matrix(df_ab)

    # Save selected representative image records for BAB IV text accuracy
    selected = {"good_cases": good_picks, "failure_cases": fail_picks}
    with open(os.path.join(TABLES_DIR, "selected_visual_cases.json"), "w", encoding="utf-8") as f:
        json.dump(selected, f, indent=2)
    print("All 6 figures generated successfully.")


if __name__ == "__main__":
    main()
