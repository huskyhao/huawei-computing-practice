"""Draw only from checked measurements and actual crops. Requires Pillow."""
import os
from PIL import Image, ImageDraw, ImageFont

from analyze import load, summarize
from fetch import ROOT
from plan import STAGES

INK, SUB, RULE = "#132F46", "#476175", "#D8E2E8"
TEAL, RUST = "#006F66", "#AE471B"
PALETTE = ["#3B9388", "#D99138", "#26577F", "#B96B8B", "#8175BC"]
FONT = os.environ.get("CJK_FONT", str(ROOT/"models/NotoSansCJKsc-Regular.otf"))
ASSETS = ROOT/"assets"


class Figure:
    def __init__(self, size, title, subtitle):
        self.im = Image.new("RGB", size, "white")
        self.draw = ImageDraw.Draw(self.im)
        self.fonts = {}
        self.draw.rectangle((56, 48, 65, 99), fill=TEAL)
        self.text(90, 72, title, 43, bold=True)
        self.text(57, 144, subtitle, 27, SUB)

    def text(self, x, y, value, size, color=INK, anchor="lm", bold=False):
        if size not in self.fonts:
            self.fonts[size] = ImageFont.truetype(FONT, size, layout_engine=ImageFont.Layout.BASIC)
        self.draw.text((x,y), str(value), fill=color, font=self.fonts[size],
                       anchor=anchor, stroke_width=int(bold), stroke_fill=color)

    def line(self, y):
        self.draw.line((58, y, self.im.width-58, y), fill=RULE, width=2)

    def save(self, filename):
        self.im.save(ASSETS/filename)


def performance(s):
    m = s["measurements"]
    fig = Figure((1600, 1010), "一行文字的时间花在哪里", "每条路径按请求取算术平均值，条末为总耗时。两幅图采用独立横轴，单位均为毫秒。")
    for j, title in enumerate(("图像预处理", "写入", "模型执行", "读回", "CTC 解码")):
        x = [60,370,600,895,1125][j]
        fig.draw.rectangle((x,204,x+30,234), fill=PALETTE[j])
        fig.text(x+48,219,title,27)
    for keys, top in ((["cpu1_160","cpu3_160","cpu1_320","cpu3_320"],310),(["npu_160","npu_320"],735)):
        high = max(m[k]["avg"] for k in keys)
        tick = next(f*10**p for p in range(-4,4) for f in (1,1.25,1.5,2,2.5,3,4,5,6,8) if f*10**p*5 >= high)
        bottom = top+len(keys)*76
        for n in range(6):
            x = 350 + n*205
            fig.draw.line((x,top-10,x,bottom),fill=RULE,width=2)
            fig.text(x,bottom+27,f"{n*tick:g}",25,SUB,"mm")
        fig.text(1515,bottom+27,"ms",24,SUB,"rm")
        for j,key in enumerate(keys):
            b, w = key.split("_")
            method = "NPU" if b=="npu" else f"CPU {b[-1]} 线程"
            y = top+33+j*76
            fig.text(57,y,method,27)
            fig.text(312,y,f"宽 {w}",25,SUB,"rm")
            start = 350
            for n,stage in enumerate(STAGES):
                end = start + m[key]["stages"][stage]*205/tick
                if end > start:
                    fig.draw.rectangle((round(start),y-19,round(end),y+19), fill=PALETTE[n])
                start = end
            fig.text(round(start)+18,y,f'{m[key]["avg"]:.3f}',26,INK,bold=True)
    fig.line(684)
    fig.text(57,959,"CPU 的返回张量已包含在运行时调用中。NPU 的写入和读回另计，模型已常驻。",25,SUB)
    fig.save("latency.png")


def examples():
    checks = load(ROOT/"measurements/formal/validation.json")["checks"]
    pred = {(t["id"],t["width"]): t["text"] for t in checks if t["backend"] == "npu"}
    index = load(ROOT/"corpus/index.json")["rows"]
    truth = {t["id"]:t["text"] for t in index}
    chosen = ["00_clean","11_small","12_slant","21_clean"]
    fig = Figure((1650, 810), "标签与票据字段的实际输出", "左列为等比预览。两列识别结果来自板端 OM，完整数据按全部 72 张图片统计。")
    cols = (58, 531, 900, 1268)
    for x,title in zip(cols,("输入图","标注文本","宽 160","宽 320")):
        fig.text(x,238,title,30,SUB,bold=True)
    for n,i in enumerate(chosen):
        y = 336 + n*118
        fig.line(y-59)
        pic = Image.open(ROOT/"corpus"/(i+".png")).convert("RGB")
        scale = min(424/pic.width,72/pic.height)
        img = pic.resize((round(pic.width*scale),round(pic.height*scale)),Image.Resampling.BILINEAR)
        fig.im.paste(img,(cols[0],y-img.height//2))
        for x,t in zip(cols[1:],(truth[i],pred[i,160],pred[i,320])):
            fig.text(x,y,t or "（空）",min(32,330//max(1,len(t))),RUST if t!=truth[i] else INK)
    fig.line(750)
    fig.save("examples.png")


def fields():
    from limits import check
    source = ROOT/"measurements/fields.json"
    check(source)
    data = load(source)["checks"]
    pred = {(r["id"], r["width"]): r for r in data if r["backend"]=="npu"}
    fig = Figure((1800, 1072), "同一张单号图，两个输入宽度", "左侧为等比缩放的原始行图，右侧为实际 NPU 解码。橙色表示与标注不一致。")
    for x,label in ((56,"输入图与最低步数"), (685,"宽 160  ·  20 步"), (1248,"宽 320  ·  40 步")):
        fig.text(x,231,label,33,SUB,bold=True)
    for j,key in enumerate(("f12_0","f16_4","f20_6","f24_6")):
        y=365+j*171
        fig.line(y-84)
        item=pred[key,160]
        with Image.open(ROOT/"fields"/(key+".png")) as pic:
            fig.im.paste(pic, (58,y-46))
        fig.text(58,y+37,f'{len(item["label"])} 个字符，至少需要 {item["steps"]} 步',25,SUB)
        for x,w in ((685,160),(1248,320)):
            row=pred[key,w]
            fig.text(x,y-19,row["text"] or "（空）",32,RUST if row["errors"] else TEAL)
            fig.text(x,y+37,"逐字正确" if not row["errors"] else f'编辑距离 {row["errors"]}',25,SUB)
    fig.line(967)
    fig.text(58,1016,"最低步数等于字符数加上相邻重复字符对数。即使步数足够，图像被压得太窄也可能漏读。",27,SUB)
    fig.save("fields.png")


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    performance(summarize("formal"))
    examples()
    fields()
