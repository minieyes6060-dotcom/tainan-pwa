#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_icons.py
------------
產生「府城饕客地圖」PWA 所需的各尺寸圖示 (icons/*.png)。

使用方式：
    pip install pillow
    python3 gen_icons.py

會在 ./icons 資料夾內產生：
    icon-72.png, icon-96.png, icon-128.png, icon-144.png,
    icon-152.png, icon-192.png, icon-384.png, icon-512.png,
    icon-maskable-192.png, icon-maskable-512.png,
    apple-touch-icon.png (180x180), favicon.png (32x32), favicon-16.png (16x16)
"""

import os
from PIL import Image, ImageDraw, ImageFont

# ---- 品牌色彩（與 index.html 的 tailwind.config 對應） ----
COLOR_RED = (158, 42, 43)      # tainan-red   #9E2A2B
COLOR_GOLD = (212, 175, 55)    # tainan-gold  #D4AF37
COLOR_DARK = (43, 30, 26)      # tainan-dark  #2B1E1A
COLOR_CREAM = (255, 249, 242)  # tainan-cream #FFF9F2

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons")

# 標準尺寸（manifest.json 使用）
STANDARD_SIZES = [72, 96, 128, 144, 152, 192, 384, 512]
# maskable 圖示（Android 自適應圖示，需保留安全邊界）
MASKABLE_SIZES = [192, 512]

FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
]


def load_font(size):
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            try:
                # .ttc 為字型集合檔，index 0 通常可用
                return ImageFont.truetype(path, size, index=0)
            except Exception:
                continue
    return ImageFont.load_default()


def draw_base_icon(size, padding_ratio=0.0):
    """畫出圓形紅底 + 金色外框 + 「府」字 的基礎圖示"""
    scale = 4  # 先以 4 倍解析度繪製再縮小，讓邊緣更平滑
    img_size = size * scale
    img = Image.new("RGBA", (img_size, img_size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    padding = int(img_size * padding_ratio)
    circle_box = [padding, padding, img_size - padding, img_size - padding]

    # 外圈金色描邊
    border_w = max(int(img_size * 0.02), scale)
    draw.ellipse(circle_box, fill=COLOR_RED, outline=COLOR_GOLD, width=border_w)

    # 內部細緻同心圓裝飾
    inner_pad = padding + int(img_size * 0.06)
    draw.ellipse(
        [inner_pad, inner_pad, img_size - inner_pad, img_size - inner_pad],
        outline=(*COLOR_GOLD, 140),
        width=max(int(img_size * 0.006), 1),
    )

    # 「府」字
    font_size = int((img_size - 2 * padding) * 0.52)
    font = load_font(font_size)
    text = "府"
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w, text_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    center_x, center_y = img_size / 2, img_size / 2
    draw.text(
        (center_x - text_w / 2 - bbox[0], center_y - text_h / 2 - bbox[1]),
        text,
        font=font,
        fill=COLOR_CREAM,
    )

    img = img.resize((size, size), Image.LANCZOS)
    return img


def draw_maskable_icon(size):
    """maskable 圖示：整張為安全底色，主圖形置於安全區(約中心80%)內"""
    scale = 4
    img_size = size * scale
    img = Image.new("RGBA", (img_size, img_size), (*COLOR_RED, 255))
    draw = ImageDraw.Draw(img)

    # 主題圓形置於安全區內（80% 直徑）
    safe_pad = int(img_size * 0.12)
    circle_box = [safe_pad, safe_pad, img_size - safe_pad, img_size - safe_pad]
    border_w = max(int(img_size * 0.015), scale)
    draw.ellipse(circle_box, fill=COLOR_RED, outline=COLOR_GOLD, width=border_w)

    font_size = int(img_size * 0.4)
    font = load_font(font_size)
    text = "府"
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w, text_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    center_x, center_y = img_size / 2, img_size / 2
    draw.text(
        (center_x - text_w / 2 - bbox[0], center_y - text_h / 2 - bbox[1]),
        text,
        font=font,
        fill=COLOR_CREAM,
    )

    img = img.resize((size, size), Image.LANCZOS)
    return img


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    for size in STANDARD_SIZES:
        icon = draw_base_icon(size)
        path = os.path.join(OUTPUT_DIR, f"icon-{size}.png")
        icon.save(path, "PNG")
        print(f"✓ 產生 {path}")

    for size in MASKABLE_SIZES:
        icon = draw_maskable_icon(size)
        path = os.path.join(OUTPUT_DIR, f"icon-maskable-{size}.png")
        icon.save(path, "PNG")
        print(f"✓ 產生 {path}")

    # Apple touch icon（建議不透明背景）
    apple_icon = draw_base_icon(180)
    bg = Image.new("RGBA", apple_icon.size, (*COLOR_CREAM, 255))
    bg.alpha_composite(apple_icon)
    bg.convert("RGB").save(os.path.join(OUTPUT_DIR, "apple-touch-icon.png"), "PNG")
    print("✓ 產生 apple-touch-icon.png")

    # Favicon
    for size, name in [(32, "favicon.png"), (16, "favicon-16.png")]:
        icon = draw_base_icon(size)
        icon.save(os.path.join(OUTPUT_DIR, name), "PNG")
        print(f"✓ 產生 {name}")

    print("\n全部圖示已產生完成！輸出資料夾：", OUTPUT_DIR)


if __name__ == "__main__":
    main()
