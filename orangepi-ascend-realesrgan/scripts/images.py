"""Keep selected unmodified PNGs. Crop all columns at the same coordinates and scale."""
import argparse
import json
import os
from pathlib import Path
import shutil

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from plan import PADS
from fetch import ROOT,digest
from records import ASSETS,DATA,load,lines

INK="#102e3b"
GREEN="#006f68"
CORAL="#c04921"
GRAY="#526878"
PAPER="#f8faf8"
IMAGE_KEYS=[f"{b}_{p}_board.png" for b in ("npu","cpu") for p in ("full",*PADS)]+["npu_16_photo05.png"]


def fonts(bold=False):
    key="CJK_BOLD" if bold else "CJK_FONT"
    for name in (os.getenv(key), "C:/Windows/Fonts/msyh"+("bd" if bold else "")+".ttc",
                 "/usr/share/fonts/opentype/noto/NotoSansCJK-"+("Bold" if bold else "Regular")+".ttc"):
        if name and Path(name).is_file():
            return name
    raise RuntimeError("Set CJK_FONT and CJK_BOLD to the font file paths")


def label(draw,x,y,caption,size,fill=INK,bold=False,anchor="mm"):
    face=ImageFont.truetype(fonts(bold),size,layout_engine=ImageFont.Layout.BASIC)
    draw.text((x,y),caption,fill=fill,font=face,anchor=anchor)


def capture(folder):
    expected={}
    for file in sorted((DATA/"quality").glob("block*.json")):
        record=json.loads(file.read_text())
        for s in record["steps"]:
            if not s["warm"]:
                k="full" if s["whole"] else s["pad"]
                expected[f"{record['order']['backend']}_{k}_{s['name']}.png"]=s["sha256"]
    assert len(expected)==250
    src=DATA/"quality/images"
    hr=ROOT/"private/prepared/references/photo05.png"
    assert digest(hr)==load("prepared.json")["photo05"]["hr"]
    folder.mkdir(parents=True,exist_ok=True)
    for name in IMAGE_KEYS+["reference_photo05.png"]:
        if (folder/name).exists():
            raise FileExistsError(folder/name)
    for name in IMAGE_KEYS:
        assert digest(src/name)==expected[name]
        shutil.copyfile(src/name,folder/name)
    shutil.copyfile(hr,folder/"reference_photo05.png")


def open_rgb(path):
    with Image.open(path) as pic:
        assert pic.mode=="RGB"
        return pic.copy()


def resize(lr):
    return lr.resize((lr.width*4,lr.height*4),Image.Resampling.BICUBIC)


def overview(src,dest,photo=False):
    lr=ASSETS/("photos/photo05.png" if photo else "input.png")
    base=resize(open_rgb(lr))
    target=open_rgb(src/"reference_photo05.png" if photo else ASSETS/"reference.png")
    pred=open_rgb(src/("npu_16_photo05.png" if photo else "npu_16_board.png"))
    assert base.size==target.size==pred.size
    if not photo:
        base.save(dest/"bicubic.png")
    coords=[(206,268,448,300)] if photo else [(679,325,448,161),(413,371,448,196),(786,829,448,105)]
    gap,margin,header=16,20,78
    body=Image.new("RGB",(2*margin+3*448+2*gap,header+sum(c[3] for c in coords)+(len(coords)-1)*gap+margin),PAPER)
    draw=ImageDraw.Draw(body)
    for i,(im,title,color) in enumerate(zip([base,pred,target],["双三次插值","Real-ESRGAN · NPU","高清参考"],[GRAY,GREEN,INK])):
        x=margin+i*(448+gap)
        label(draw,x+224,33,title,27,color,True)
        draw.line((x,61,x+447,61),fill=color,width=3)
        y=header
        for left,top,w,h in coords:
            assert left+w<=im.width and top+h<=im.height
            body.paste(im.crop((left,top,left+w,top+h)),(x,y))
            y+=h+gap
    body.save(dest/("butterfly.png" if photo else "details.png"))


def seams(src,dest):
    # Enlarge two 128 x 112 output patches strictly by pixel repetition.
    w,h,gap=256,224,20
    paper=Image.new("RGB",(5*(w+gap)+gap,655),PAPER)
    draw=ImageDraw.Draw(paper)
    label(draw,20,32,"内部接缝局部",28,INK,True,"lm")
    label(draw,paper.width-20,33,"红刻度指向分块边界    /    各列均为原像素的 2 倍显示",20,GRAY,False,"rm")
    for i,k in enumerate([*PADS,"full"]):
        image=open_rgb(src/f"npu_{k}_board.png")
        x=gap+i*(w+gap)
        label(draw,x+w/2,87,"整图推理" if k=="full" else f"pad = {k}",23,GREEN if k==16 else INK,True)
        for j,cx in enumerate((512,1024)):
            y=126+j*(h+32)
            region=image.crop((cx-64,456,cx+64,568)).resize((w,h),Image.Resampling.NEAREST)
            paper.paste(region,(x,y))
            for a,b in ((y-9,y-3),(y+h+2,y+h+8)):
                draw.line((x+w//2,a,x+w//2,b),fill=CORAL,width=4)
            for a,b in ((x-7,x-3),(x+w+2,x+w+6)):
                draw.line((a,y+h//2,b,y+h//2),fill=CORAL,width=4)
    label(draw,paper.width//2,631,"上排中心 (512, 512)      ·      下排中心 (1024, 512)      ·      坐标以四倍输出左上角为原点",19,GRAY)
    paper.save(dest/"seams.png")


def heatmap(src,dest):
    from matplotlib import colormaps
    cmap=colormaps["magma"]
    w,h=640,480
    gap=24
    paper=Image.new("RGB",(w*2+gap*3,1216),PAPER)
    d=ImageDraw.Draw(paper)
    label(d,gap,32,"分块与整图的逐像素差异",29,INK,True,"lm")
    label(d,paper.width-gap,33,"NPU   /   各像素取 RGB 三通道绝对差的均值",20,GRAY,False,"rm")
    ref=np.asarray(open_rgb(src/"npu_full_board.png"),np.int16)
    for i,k in enumerate(PADS):
        block=np.asarray(open_rgb(src/f"npu_{k}_board.png"),np.int16)
        # Mean of 2x2 cells for display, then map using the same fixed scale for all panels.
        e=np.abs(ref-block).mean(axis=2).reshape(h,2,w,2).mean(axis=(1,3))
        rgb=cmap(np.clip(e/8,0,1),bytes=True)[:,:,:3]
        x=gap+(i%2)*(w+gap)
        y=111+(i//2)*537
        label(d,x,y-26,"pad = "+str(k),23,GREEN,True,"lm")
        label(d,x+w,y-26,f"{128+2*k} × {128+2*k} 输入块",19,GRAY,False,"rm")
        paper.paste(Image.fromarray(rgb),(x,y))
    n=504
    grad=cmap(np.tile(np.linspace(0,1,n),(16,1)),bytes=True)[:,:,:3]
    left=(paper.width-n)//2
    paper.paste(Image.fromarray(grad),(left,1152))
    for a in range(0,9,2):
        label(d,left+a*n/8,1188,str(a) if a!=8 else "≥8",18,INK)
    label(d,left-30,1160,"8 位通道差值",18,GRAY,False,"rm")
    paper.save(dest/"heatmap.png")


def draw_all(src,dest):
    dest.mkdir(exist_ok=True,parents=True)
    overview(src,dest)
    overview(src,dest,photo=True)
    seams(src,dest)
    heatmap(src,dest)


def check_pixels():
    from quality import read,compare,stitch,difference
    by_key={(s["name"],s["backend"],str(s["key"])):s for s in lines("quality.jsonl")}
    src=ASSETS
    hr=read(ASSETS/"reference.png")
    outputs={}
    for name in IMAGE_KEYS:
        backend,key,case=Path(name).stem.split("_")
        row=by_key[case,backend,key]
        target=hr if case=="board" else read(src/"reference_photo05.png")
        y=read(src/name)
        outputs[backend,key,case]=y
        result=compare(y,target)
        assert result["sse"]==row["sse"] and abs(result["ssim"]-row["ssim"])<1e-10
        if case=="board" and key!="full":
            assert row["zones"]==stitch(y,outputs[backend,"full",case])
    for key in ("full",*map(str,PADS)):
        assert difference(outputs["npu",key,"board"],outputs["cpu",key,"board"])==by_key["board","npu",key]["cross"]
    bic=np.asarray(resize(open_rgb(ASSETS/"input.png")))
    assert np.array_equal(bic,read(ASSETS/"bicubic.png"))
    assert compare(bic,hr)["sse"]==by_key["board","bicubic","full"]["sse"]
    print("PASS 10 board outputs, bicubic, 5 cross-backend comparisons and butterfly")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--capture",action="store_true")
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    if args.capture:
        capture(ASSETS)
    if args.out:
        draw_all(ASSETS,args.out)
    if args.check:
        check_pixels()
