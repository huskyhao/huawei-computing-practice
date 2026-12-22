"""Create reproducible, fictitious label and receipt crops. Run in a clean copy."""
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen
from PIL import Image, ImageDraw, ImageFont, ImageFilter, features, __version__

ROOT = Path(__file__).resolve().parents[1]
FONT = "NotoSansCJKsc-Regular.otf"
URL = ("https://raw.githubusercontent.com/notofonts/noto-cjk/Sans2.004/"
       "Sans/OTF/SimplifiedChinese/" + FONT)
SHA = "2c76254f6fc379fddfce0a7e84fb5385bb135d3e399294f6eeb6680d0365b74b"
# Same string in three conditions. No actual personal / transaction data.
TEXTS = [
    "已付款", "收银台", "取件码", "总金额", "待复核", "已入库",
    "易碎品", "订单号", "净含量", "共12件", "A303", "货架B7",
    "订单金额128.50元", "商品数量合计18件", "配件编号BX62048", "到货后请当面验收",
    "合计人民币壹佰元整", "仓库北区第六排货架", "批次号YH008625", "电子发票请妥善保管",
    "整箱数量24瓶装", "请核对商品名称及数量", "支付方式银行卡", "自助取件柜03号门"
]


def render(text, font, variant):
    bbox = font.getbbox(text)
    im = Image.new("RGB", (bbox[2]-bbox[0]+12, 48), (251, 250, 245))
    ImageDraw.Draw(im).text((6-bbox[0], (48-bbox[3]+bbox[1])//2-bbox[1]),
                            text, font=font, fill=(21, 29, 35))
    if variant == "slant":
        im = im.rotate(-2, resample=Image.Resampling.BICUBIC, fillcolor=(251, 250, 245))
        im = im.filter(ImageFilter.GaussianBlur(0.9))
    if variant == "small":
        im = im.resize((round(im.width/3), 16), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=42, subsampling=2)
        im = Image.open(io.BytesIO(buf.getvalue())).convert("RGB")
    return im


def main():
    folder = ROOT / "corpus"
    folder.mkdir(exist_ok=True)
    if (folder/"index.json").exists():
        raise FileExistsError("Use a new empty corpus folder")
    font_file = ROOT / "models" / FONT
    font_file.parent.mkdir(exist_ok=True)
    if not font_file.exists():
        with urlopen(URL, timeout=120) as r:
            font_file.write_bytes(r.read())
    assert hashlib.sha256(font_file.read_bytes()).hexdigest() == SHA
    font = ImageFont.truetype(str(font_file), 36, layout_engine=ImageFont.Layout.BASIC)
    rows = []
    for idx, text in enumerate(TEXTS):
        for variant in ("clean", "slant", "small"):
            im = render(text, font, variant)
            w = (48*im.width+im.height-1)//im.height
            sid = f"{idx:02}_{variant}"
            path = folder / (sid+".png")
            with path.open("xb") as f:
                im.save(f, format="PNG")
            rows.append(dict(id=sid, text=text, width=im.width, height=im.height,
                             natural=w, sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    record = dict(font=FONT, font_sha256=SHA, pillow=__version__, freetype=features.version("freetype2"),
                  jpeg=features.version("jpg"), rows=rows)
    (folder/"index.json").write_text(json.dumps(record, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    print(len(rows), "crops", sum(r["natural"] <= 160 for r in rows), "fit 160")
    print([(r["text"], r["natural"]) for r in rows[::3]])


if __name__ == "__main__":
    main()
