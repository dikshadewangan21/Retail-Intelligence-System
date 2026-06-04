import os
import cv2
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

# ─────────────────────────────────────────────────────────────
#  vision/heatmap_generator.py  (High-Contrast Retail Tuning)
# ─────────────────────────────────────────────────────────────

# ─────────────────────────────────────────────────────────────
#  CONFIG (UPDATED FOR PERFECT CONTRAST & GRADIENT)
# ─────────────────────────────────────────────────────────────

LAYOUT_PATH     = "data/layouts/Store 1-layout.png"
OUTPUT_PATH     = "data/layouts/heatmap_output.png"

BLUR_KERNEL     = 25
# Reduced from 35. Tighter spread prevents distinct aisles from bleeding 
# into one huge yellow cluster. Must be odd.

BILATERAL_D     = 15
# Smooths noise while keeping zone edges crisp. Unchanged.

HEAT_RADIUS     = 12
# Reduced from 16. Smaller per-point footprint means sparse background noise 
# doesn't trigger fake hotspots. Requires actual accumulation for red/yellow zones.

GAMMA           = 1.4
# Increased from 1.0. Compresses mid-range densities. This shifts low-traffic 
# areas to cold blues/yellows, leaving only the peak traffic (Billing) as deep red.

ALPHA_MAX       = 0.85
# High vividness for true peaks.

ALPHA_FLOOR     = 0.0
# Zero-traffic or noise-clipped pixels remain 100% transparent so the layout is clean.

DENSITY_CUTOFF  = 0.08
# Increased from 0.04. Aggressively zeroes out the low-level noise floor 
# (scattered random foot traffic), completely removing the "orange wash".

# ── Billing zone boost ────────────────────────────────────────
BILLING_ZONE    = (980, 540, 1220, 660)
BILLING_BOOST   = 2.0
# Increased from 1.6 to ensure Billing stands out sharply as the ultimate Red hotspot.


# ─────────────────────────────────────────────────────────────
#  CUSTOM COLORMAP  —  Blue → Yellow → Red
# ─────────────────────────────────────────────────────────────

def _build_colormap_lut() -> np.ndarray:
    """
    Returns a (256, 3) uint8 BGR array for NumPy fancy-indexing.
    Colour stops:
       0.00 → deep blue  (#1a1aff)
       0.50 → yellow     (#ffee00)
       1.00 → deep red   (#cc0000)
    """
    cmap    = LinearSegmentedColormap.from_list(
        "retail_heat",
        [(0.00, "#1a1aff"), (0.50, "#ffee00"), (1.00, "#cc0000")],
        N=256,
    )
    indices = np.linspace(0, 1, 256)
    rgba    = cmap(indices)                        # (256, 4)
    rgb_u8  = (rgba[:, :3] * 255).astype(np.uint8)
    bgr_lut = rgb_u8[:, ::-1]                      # RGB → BGR
    return bgr_lut                                 # (256, 3)


COLORMAP_LUT = _build_colormap_lut()


# ─────────────────────────────────────────────────────────────
#  HeatmapGenerator CLASS
# ─────────────────────────────────────────────────────────────

class HeatmapGenerator:

    def __init__(
        self,
        layout_path    : str   = LAYOUT_PATH,
        output_path    : str   = OUTPUT_PATH,
        blur_kernel    : int   = BLUR_KERNEL,
        heat_radius    : int   = HEAT_RADIUS,
        gamma          : float = GAMMA,
        alpha_max      : float = ALPHA_MAX,
        alpha_floor    : float = ALPHA_FLOOR,
        density_cutoff : float = DENSITY_CUTOFF,
        billing_zone   : tuple = BILLING_ZONE,
        billing_boost  : float = BILLING_BOOST,
    ):
        self.layout_path    = layout_path
        self.output_path    = output_path
        self.blur_kernel    = blur_kernel | 1        # force odd
        self.heat_radius    = heat_radius
        self.gamma          = gamma
        self.alpha_max      = alpha_max
        self.alpha_floor    = alpha_floor
        self.density_cutoff = density_cutoff
        self.billing_zone   = billing_zone
        self.billing_boost  = billing_boost

        self._layout = cv2.imread(layout_path)
        if self._layout is None:
            raise FileNotFoundError(
                f"[HeatmapGenerator] Cannot load layout: {layout_path}"
            )
        self._H, self._W = self._layout.shape[:2]

        # Pre-allocated position buffer (doubles when full)
        self._capacity = 4096
        self._buf      = np.empty((self._capacity, 2), dtype=np.int32)
        self._count    = 0

        print(f"[HeatmapGenerator] Ready — {self._W}×{self._H} — {layout_path}")

    def add_visitor_point(self, x: int, y: int):
        """Add a single tracked visitor position (pixel coords)."""
        if not (0 <= x < self._W and 0 <= y < self._H):
            return
        if self._count >= self._capacity:
            self._capacity *= 2
            new = np.empty((self._capacity, 2), dtype=np.int32)
            new[:self._count] = self._buf[:self._count]
            self._buf = new
        self._buf[self._count] = [x, y]
        self._count += 1

    def generate_heatmap(self) -> np.ndarray:
        print(f"[HeatmapGenerator] Generating from {self._count:,} points …")

        # ── Step 1: accumulate raw density ───────────────────
        heat = np.zeros((self._H, self._W), dtype=np.float32)
        if self._count > 0:
            for x, y in self._buf[:self._count]:
                cv2.circle(heat, (int(x), int(y)), self.heat_radius, 1.0, -1)

        # ── Step 2: billing zone boost ────────────────────────
        x1, y1, x2, y2 = self.billing_zone
        x1 = max(0, x1); y1 = max(0, y1)
        x2 = min(self._W, x2); y2 = min(self._H, y2)
        heat[y1:y2, x1:x2] *= self.billing_boost

        # ── Step 3: Gaussian blur (primary smoothing) ─────────
        blurred = cv2.GaussianBlur(
            heat,
            (self.blur_kernel, self.blur_kernel),
            0,
        )

        # ── Step 4: bilateral filter (edge-preserving) ────────
        max_val = blurred.max()
        if max_val > 0:
            norm01 = (blurred / max_val).astype(np.float32)
            smooth = cv2.bilateralFilter(norm01, BILATERAL_D, 0.15, 15)
        else:
            smooth = blurred.copy()

        # ── Step 5: density cutoff + gamma correction ─────────
        max_s = smooth.max()
        if max_s > 0:
            norm = smooth / max_s

            # Apply hard cutoff — zero out low-level noise floor completely
            above = norm >= self.density_cutoff
            norm_cut = np.where(
                above,
                (norm - self.density_cutoff) / (1.0 - self.density_cutoff),
                0.0,
            ).astype(np.float32)

            # Gamma correction (> 1.0 compresses mid tones, pushes peaks to red)
            gamma_corrected = np.power(
                np.clip(norm_cut, 0.0, 1.0),
                self.gamma,
            )
        else:
            gamma_corrected = np.zeros_like(smooth)

        # ── Step 6: map to 0–255 uint8 ───────────────────────
        heat_u8 = (gamma_corrected * 255).astype(np.uint8)

        # ── Step 7: apply custom Blue→Yellow→Red colormap ────
        colored = COLORMAP_LUT[heat_u8]

        # ── Step 8: density-driven alpha mask ────────────────
        alpha_map = (
            gamma_corrected * (self.alpha_max - self.alpha_floor)
            + np.where(gamma_corrected > 0, self.alpha_floor, 0.0)
        ).astype(np.float32)

        alpha_3ch = np.stack([alpha_map] * 3, axis=-1)
        layout_f  = self._layout.astype(np.float32)
        colored_f = colored.astype(np.float32)

        # Per-pixel blend
        blended_f = layout_f * (1.0 - alpha_3ch) + colored_f * alpha_3ch
        blended   = np.clip(blended_f, 0, 255).astype(np.uint8)

        # ── Step 9: overlays (labels, legend, counter) ───────
        blended = self._draw_overlays(blended)

        return blended

    def _draw_overlays(self, img: np.ndarray) -> np.ndarray:
        H, W = img.shape[:2]

        # ── Billing zone border ───────────────────────────────
        x1, y1, x2, y2 = self.billing_zone
        cv2.rectangle(img, (x1, y1), (x2, y2), (255, 255, 255), 1)
        cv2.putText(img, "BILLING", (x1 + 4, y1 - 6),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)

        # ── Colour legend strip (bottom-right) ───────────────
        bar_w, bar_h = 180, 14
        bar_x = W - bar_w - 16
        bar_y = H - 38

        gradient = np.tile(np.arange(256, dtype=np.uint8), (bar_h, 1))
        bar_img  = COLORMAP_LUT[gradient]
        bar_img  = cv2.resize(bar_img.astype(np.uint8), (bar_w, bar_h))

        cv2.rectangle(img,
                      (bar_x - 6, bar_y - 18),
                      (bar_x + bar_w + 6, bar_y + bar_h + 16),
                      (20, 20, 20), -1)
        img[bar_y:bar_y + bar_h, bar_x:bar_x + bar_w] = bar_img
        cv2.rectangle(img, (bar_x, bar_y),
                      (bar_x + bar_w, bar_y + bar_h), (80, 80, 80), 1)

        for text, x_off in [("Low", 0), ("Medium", bar_w // 2 - 22), ("High", bar_w - 26)]:
            cv2.putText(img, text, (bar_x + x_off, bar_y + bar_h + 13),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.38, (200, 200, 200), 1)

        cv2.putText(img, "Visitor Density", (bar_x, bar_y - 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)

        # ── Point count (bottom-left) ─────────────────────────
        label = f"Tracked points: {self._count:,}"
        cv2.rectangle(img, (8, H - 30), (220, H - 8), (20, 20, 20), -1)
        cv2.putText(img, label, (12, H - 13),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.42, (180, 180, 180), 1)

        return img

    def save_heatmap(self, blended: np.ndarray) -> str:
        os.makedirs(os.path.dirname(self.output_path), exist_ok=True)
        cv2.imwrite(self.output_path, blended)
        print(f"[HeatmapGenerator] Saved → {self.output_path}")
        return self.output_path

    @property
    def point_count(self) -> int:
        return self._count

    def reset(self):
        self._count = 0
        print("[HeatmapGenerator] Buffer cleared.")


# ─────────────────────────────────────────────────────────────
#  FUNCTIONAL API (Drop-in compatibility)
# ─────────────────────────────────────────────────────────────

def add_visitor_point(generator: HeatmapGenerator, x: int, y: int):
    generator.add_visitor_point(x, y)

def generate_heatmap(generator: HeatmapGenerator) -> np.ndarray:
    return generator.generate_heatmap()

def save_heatmap(generator: HeatmapGenerator, blended: np.ndarray) -> str:
    return generator.save_heatmap(blended)


# ─────────────────────────────────────────────────────────────
#  STANDALONE DEMO RUNNER
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":

    os.makedirs("data/layouts", exist_ok=True)

    # ── Build demo floor-plan canvas ──────────────────────────
    if not os.path.exists(LAYOUT_PATH):
        canvas = np.ones((720, 1280, 3), dtype=np.uint8) * 240
        cv2.rectangle(canvas, (30, 30), (1250, 690), (90, 90, 90), 3)
        for x in [320, 640, 960]:
            cv2.rectangle(canvas, (x, 80), (x + 55, 630), (200, 200, 200), -1)
        cv2.rectangle(canvas, (980, 540), (1220, 660), (180, 215, 180), -1)
        cv2.putText(canvas, "BILLING", (1010, 610),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.65, (50, 90, 50), 2)
        cv2.rectangle(canvas, (565, 638), (715, 693), (240, 240, 240), -1)
        cv2.putText(canvas, "ENTRANCE", (568, 684),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (90, 90, 170), 1)
        for lbl, pos in [("AISLE 1", (330, 68)), ("AISLE 2", (650, 68)), ("AISLE 3", (970, 68))]:
            cv2.putText(canvas, lbl, pos,
                        cv2.FONT_HERSHEY_SIMPLEX, 0.48, (120, 120, 120), 1)
        cv2.imwrite(LAYOUT_PATH, canvas)
        print(f"[Demo] Floor-plan saved → {LAYOUT_PATH}")

    # ── Simulate realistic visitor clusters ───────────────────
    rng = np.random.default_rng(seed=42)

    def cluster(cx, cy, sx, sy, n):
        return rng.normal(loc=[cx, cy], scale=[sx, sy], size=(n, 2)).astype(int).tolist()

    positions = (
        cluster(640, 662,  55,  16, 900)  +   # Entrance — heavy (Orange/Yellow hotspot)
        cluster(1100, 595, 50,  30, 750)  +   # Billing  — heavy (Deep Red hotspot)
        cluster(350,  360, 38, 110, 520)  +   # Aisle 1  — moderate traffic
        cluster(668,  355, 38, 110, 470)  +   # Aisle 2  — moderate traffic
        cluster(988,  355, 38, 110, 420)  +   # Aisle 3  — moderate traffic
        cluster(640,  190, 190, 55, 280)  +   # Back-wall browsing
        cluster(180,  360, 60, 150, 200)  +   # Left perimeter
        [(int(rng.integers(80, 1200)), int(rng.integers(80, 640)))
         for _ in range(350)]                  # Background noise (will be clipped)
    )

    hm = HeatmapGenerator()
    for x, y in positions:
        hm.add_visitor_point(x, y)

    print(f"[Demo] {hm.point_count:,} points loaded.")
    blended = hm.generate_heatmap()
    hm.save_heatmap(blended)

    # Show with Matplotlib (Render with proper RGB alignment)
    rgb = cv2.cvtColor(blended, cv2.COLOR_BGR2RGB)
    plt.figure(figsize=(14, 8))
    plt.imshow(rgb)
    plt.axis("off")
    plt.title("Retail Visitor Density Heatmap (High Contrast Balanced)", fontsize=14, pad=10)
    plt.tight_layout()
    plt.savefig("data/layouts/heatmap_preview.png", dpi=120, bbox_inches="tight")
    plt.show()
    print("[Demo] Preview shown and saved → data/layouts/heatmap_preview.png")