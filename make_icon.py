#!/usr/bin/env python3
"""生成「抖音无水印」启动图标 v2.5：官方抖音 + 苹果样式。
- 黑底 + 白色音符 + 青/红错位影，苹果式 squircle（连续圆角的大圆角方块，
  不是普通小圆角）：用超椭圆画，边平、角顺滑，像 iOS 应用图标。
- 音符是自己画的八分音符（倾斜椭圆符头 + 粗直符干 + 渐细弯旗），
  不是抖音的官方素材。v2.4 的旗是三段贝塞尔拼的细尖钩、像问号；
  第一版 v2.5 的等粗圆弧旗又收得太圆、像字母 P。这一版旗改成
  渐细的弯钩：外缘从符干顶端向右上方张开、再向下收成尖，内缘回符干，
  像官方音符的旗；符头倾斜 -25°，符干加粗，音符整体放大、居中，
  四周留白均匀。青 #25F4EE / 红 #FE2C55 错位影只错开约 2px（192px 尺寸），
  只留干净的边缘光，不成重影。干净、极简、扁平，无任何多余装饰。
- 旧式图标：黑色 squircle 底 + 音符（各密度 PNG），另出圆形版作 roundIcon。
- 自适应图标前景：透明底、只有音符图形，图形落在中央安全区内；
  自适应图标底色见 src/res/values/colors.xml（#000000）。
全部先在 4 倍画布上画，再用 LANCZOS 缩小，保证边缘平滑、小尺寸清晰。
"""
from PIL import Image, ImageDraw
import math
import os

BLACK = (0, 0, 0, 255)          # 官方抖音图标底色
WHITE = (255, 255, 255, 255)
CYAN = (37, 244, 238, 255)     # #25F4EE
RED = (254, 44, 85, 255)       # #FE2C55
SS = 4                          # 超采样倍数


def _cubic(p0, p1, p2, p3, n=20):
    """三次贝塞尔采样点（不含终点，调用方自己补）。"""
    pts = []
    for i in range(n):
        t = i / n
        x = ((1 - t) ** 3 * p0[0] + 3 * (1 - t) ** 2 * t * p1[0]
             + 3 * (1 - t) * t ** 2 * p2[0] + t ** 3 * p3[0])
        y = ((1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * p1[1]
             + 3 * (1 - t) * t ** 2 * p2[1] + t ** 3 * p3[1])
        pts.append((x, y))
    return pts


def _squircle_points(box, n=5.0, steps=240):
    """超椭圆（苹果式连续圆角）采样点：n 越大角越方，n=5 接近 iOS 图标。"""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    a, b = (x1 - x0) / 2, (y1 - y0) / 2
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        c, s = math.cos(t), math.sin(t)
        x = cx + a * math.copysign(abs(c) ** (2 / n), c)
        y = cy + b * math.copysign(abs(s) ** (2 / n), s)
        pts.append((x, y))
    return pts


def _note_layer(s, scale=1.0, color=WHITE):
    """在透明 s×s 画布上画一个指定颜色的八分音符，返回图层。
    scale<1 时图形绕中心 (0.5, 0.48) 缩小——自适应前景用，保证落在安全区内。"""
    layer = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx, cy = 0.5 * s, 0.48 * s

    def P(fx, fy):
        return (cx + (fx * s - cx) * scale, cy + (fy * s - cy) * scale)

    def C(pts):
        return [P(x, y) for (x, y) in pts]

    # 旗形：渐细弯钩。外缘从符干顶端向右上方张开、向下收成尖；
    # 内缘从尖回符干右缘；旗顶略高于符干顶，像官方音符。
    flag = (
        C(_cubic((0.455, 0.205), (0.600, 0.150), (0.715, 0.265), (0.700, 0.380)))
        + C(_cubic((0.700, 0.380), (0.688, 0.448), (0.648, 0.488), (0.595, 0.505)))
        + C(_cubic((0.595, 0.505), (0.618, 0.440), (0.602, 0.375), (0.565, 0.335)))
        + C(_cubic((0.565, 0.335), (0.545, 0.310), (0.535, 0.280), (0.530, 0.235)))
        + [P(0.455, 0.205)]
    )
    d.polygon(flag, fill=color)
    # 符干：粗直竖条，盖住旗与符干的接缝
    stem_w = 0.078 * s * scale
    stem = [P(0.455, 0.205)[0], P(0.455, 0.205)[1], P(0.530, 0.700)[0], P(0.530, 0.700)[1]]
    d.rounded_rectangle(stem, radius=stem_w / 2, fill=color)
    # 符头：倾斜椭圆——在小图层上画正椭圆再旋转 -25°，绕其中心贴回
    head_box = [P(0.255, 0.635)[0], P(0.255, 0.635)[1], P(0.505, 0.790)[0], P(0.505, 0.790)[1]]
    hw = int(head_box[2] - head_box[0])
    hh = int(head_box[3] - head_box[1])
    head = Image.new("RGBA", (hw, hh), (0, 0, 0, 0))
    ImageDraw.Draw(head).ellipse([0, 0, hw - 1, hh - 1], fill=color)
    head = head.rotate(-25, resample=Image.BICUBIC, expand=False)
    layer.paste(head, (int(head_box[0]), int(head_box[1])), head)
    return layer


def draw_glyph(img, s, scale=1.0):
    """把音符画进 img：青层左错、红层右错、白层居中（错位影效果）。
    错开量约 2px（192px 尺寸时），只留边缘的青红边，不成重影。"""
    off = 0.010 * s
    cyan = _note_layer(s, scale, CYAN)
    red = _note_layer(s, scale, RED)
    white = _note_layer(s, scale, WHITE)
    img.paste(cyan, (int(-off), 0), cyan)
    img.paste(red, (int(off), 0), red)
    img.paste(white, (0, 0), white)


def master_legacy():
    s = 768 * SS
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # 苹果式 squircle：超椭圆，边平、角连续顺滑
    d.polygon(_squircle_points([0, 0, s - 1, s - 1]), fill=BLACK)
    draw_glyph(img, s)
    return img.resize((768, 768), Image.LANCZOS)


def master_round():
    s = 768 * SS
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([0, 0, s - 1, s - 1], fill=BLACK)
    draw_glyph(img, s)
    return img.resize((768, 768), Image.LANCZOS)


def master_foreground():
    s = 768 * SS
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    # 前景画布 108dp：图形缩到 0.94，保证落在中央 66dp 安全区内
    draw_glyph(img, s, scale=0.94)
    return img.resize((768, 768), Image.LANCZOS)


def main():
    root = os.path.expanduser("~/workspace/tools/douyin-apk/src/res")
    legacy = master_legacy()
    round_ = master_round()
    fg = master_foreground()
    densities = {  # 目录: (旧式图标边长, 自适应前景边长=108dp)
        "mipmap-mdpi": (48, 108),
        "mipmap-hdpi": (72, 162),
        "mipmap-xhdpi": (96, 216),
        "mipmap-xxhdpi": (144, 324),
        "mipmap-xxxhdpi": (192, 432),
    }
    for dirname, (icon_px, fg_px) in densities.items():
        dpath = os.path.join(root, dirname)
        os.makedirs(dpath, exist_ok=True)
        legacy.resize((icon_px, icon_px), Image.LANCZOS).save(
            os.path.join(dpath, "ic_launcher.png"))
        round_.resize((icon_px, icon_px), Image.LANCZOS).save(
            os.path.join(dpath, "ic_launcher_round.png"))
        fg.resize((fg_px, fg_px), Image.LANCZOS).save(
            os.path.join(dpath, "ic_launcher_foreground.png"))
        print(dirname, "ok")
    os.makedirs(os.path.join(root, "mipmap-anydpi-v26"), exist_ok=True)
    os.makedirs(os.path.join(root, "values"), exist_ok=True)
    print("done")


if __name__ == "__main__":
    main()
