import json
import os
import cv2
import matplotlib.pyplot as plt
import pandas as pd
from flood_pipeline import (
    DATASET_DIR,
    OUTPUT_DIR,
    TABLES_DIR,
    load_image_and_mask,
    preprocess_image,
    run_all_scenarios_on_image,
)
from generate_figures import make_contour_overlay

FIGURES_DIR = os.path.join(OUTPUT_DIR, "figures")


def save_single_panel(img_rgb, out_path, title=None, badge=None):
    fig, ax = plt.subplots(figsize=(3.4, 3.4), dpi=450)
    ax.imshow(img_rgb, interpolation="lanczos")
    if title:
        ax.set_title(title, fontsize=9.5, fontweight="bold", color="black", pad=6)
    if badge:
        ax.text(
            0.02,
            0.025,
            badge,
            transform=ax.transAxes,
            fontsize=7.8,
            color="white",
            fontweight="bold",
            bbox=dict(facecolor="black", alpha=0.72, pad=2.5, edgecolor="none"),
            verticalalignment="bottom",
        )
    ax.axis("off")
    plt.tight_layout(pad=0.15)
    plt.savefig(out_path, dpi=450, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("Saved:", out_path)


def main():
    meta = pd.read_csv(os.path.join(DATASET_DIR, "metadata.csv"))
    meta_map = dict(zip(meta["Image"], meta["Mask"]))
    df_p1 = pd.read_csv(os.path.join(TABLES_DIR, "test232_per_image_P1.csv")).set_index("Image")
    with open(os.path.join(TABLES_DIR, "calibration_profile.json"), "r", encoding="utf-8") as f:
        profile = json.load(f)

    cases = [
        ("pair1", "25.jpg", "Permukiman Tergenang Air Keruh"),
        ("pair2", "3006.jpg", "Alur Sungai Meluap di Lembah Vegetasi"),
        ("pair3", "3032.jpg", "Genangan Luas dengan Jembatan & Pohon"),
        ("pair4", "2033.jpg", "Kasus Tantangan Banjir Sempit (8,0%)"),
    ]

    for prefix, img_name, _desc in cases:
        rgb, gt = load_image_and_mask(DATASET_DIR, img_name, meta_map[img_name])
        preds = run_all_scenarios_on_image(rgb, profile)
        pred_p1 = preds["masks"]["P1_Proposed_CLAHE_Lab_K2"]
        overlay = make_contour_overlay(rgb, pred_p1, gt)

        row = df_p1.loc[img_name]
        f1 = row["f1"]
        iou = row["iou"]
        fcr_p = row["fcr_pred"]
        fcr_g = row["fcr_gt"]

        before_path = os.path.join(FIGURES_DIR, f"{prefix}_before_{img_name.replace('.jpg', '')}.png")
        after_path = os.path.join(FIGURES_DIR, f"{prefix}_after_{img_name.replace('.jpg', '')}.png")

        save_single_panel(
            rgb,
            before_path,
            badge=f"Input RGB 512x512 | {img_name}",
        )
        save_single_panel(
            overlay,
            after_path,
            badge=f"P1 Overlay (Kuning=Pred, Hijau=GT)\nF1={f1:.1f}% | IoU={iou:.1f}% | Luas={fcr_p:.1f}% (GT={fcr_g:.1f}%)",
        )

    # Print 10 representative rows for Lampiran B
    print("\n--- SAMPLE 10 TEST IMAGES FOR LAMPIRAN B ---")
    sample_names = [
        "3032.jpg",
        "25.jpg",
        "3006.jpg",
        "3.jpg",
        "2033.jpg",
        "2023.jpg",
    ]
    # Also pick 4 median / mid-range images deterministically
    df_sorted = df_p1.sort_values("f1", ascending=False).reset_index()
    extra_idx = [len(df_sorted) // 4, len(df_sorted) // 2, (3 * len(df_sorted)) // 4, len(df_sorted) - 20]
    for i in extra_idx:
        nm = df_sorted.loc[i, "Image"]
        if nm not in sample_names:
            sample_names.append(nm)
    sub = df_p1.loc[sample_names, ["fcr_gt", "fcr_pred", "accuracy", "precision", "recall", "f1", "iou"]]
    print(sub.to_string())


if __name__ == "__main__":
    main()
