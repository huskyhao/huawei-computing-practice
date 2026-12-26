"""Generate the original resolution chart. No board layout or pin assignment is implied."""
import argparse
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BG = "#f1f4ef"
INK = "#132e3c"
TEAL = "#066b67"
LIGHT = "#d6f5df"
COPPER = "#f2b863"
DARK = "#0b2734"
MINT = "#74e1be"
ORANGE = "#d95924"


def generate(folder):
    folder.mkdir(parents=True, exist_ok=True)
    scale = 3
    art = Image.new("RGB", (1280*scale, 960*scale), BG)
    d = ImageDraw.Draw(art)
    fonts = {key:os.getenv(key, "C:/Windows/Fonts/" + name) for key, name in
             [("CJK_FONT","msyh.ttc"), ("CJK_BOLD","msyhbd.ttc"), ("MONO","consolab.ttf")]}
    def box(x1,y1,x2,y2,fill,outline=None,r=0,w=1):
        d.rounded_rectangle(tuple(int(x*scale) for x in (x1,y1,x2,y2)),radius=int(r*scale),
                            fill=fill,outline=outline,width=int(w*scale))
    def circle(x,y,r,fill,stroke=None,w=1):
        d.ellipse(tuple(int(t*scale) for t in (x-r,y-r,x+r,y+r)),fill=fill,outline=stroke,width=int(w*scale))
    def line(points,c,w=2):
        d.line([(int(x*scale),int(y*scale)) for x,y in points],fill=c,width=int(w*scale),joint="curve")
    def label(x,y,s,size,c=INK,f="CJK_BOLD",a="lm"):
        # Avoid a different text layout when optional libraqm is available.
        face = ImageFont.truetype(fonts[f],int(scale*size),layout_engine=ImageFont.Layout.BASIC)
        d.text((int(x*scale),int(y*scale)),s,font=face,fill=c,anchor=a)
    def mono(x,y,s,size,c=INK,a="lm"):
        label(x,y,s,size,c,"MONO",a)
    for x in range(48,1240,32):
        for y in range(168,811,32):
            circle(x,y,1.15,"#bdcdc4")
    box(52,53,65,106,ORANGE,r=3)
    label(86,77,"开发板接口示意",48)
    mono(1225,62,"BOARD   /   X4",26,TEAL,"rm")
    label(1225,99,"图像放大测试图",21,INK,"CJK_FONT","rm")
    line([(52,137),(1228,137)],"#94aba5",2)
    # Solder mask, inner keyline, four through holes
    box(214,211,1071,753,"#cbd7cf",r=44)
    box(209,200,1066,742,TEAL,INK,44,4)
    box(221,212,1054,730,None,"#82b8a3",35,2)
    for x in (259,1016):
        for y in (250,692):
            circle(x,y,23,INK,MINT,2)
            circle(x,y,16,COPPER)
            circle(x,y,10,BG,INK,2)
    # Traces cross x=512, x=1024 and y=512 in high-resolution coordinates.
    for i in range(9):
        y=439+i*14
        line([(340,y),(387+i*4,y),(445+i*4,y-58),(655,y-58)],"#40a18e",2 if i%3 else 3)
        circle(379+i*4,y,3,MINT)
        line([(704,430+i*12),(780+i*4,430+i*12),(850+i*4,360+i*12),(1005,360+i*12)],"#56ae97",2)
        line([(516+i*19,531),(516+i*19,608-i*3),(462+i*19,662-i*3),(462+i*19,699)],"#55af98",2)
    for j in range(3):
        line([(740+j*11,307),(740+j*11,353),(778+j*11,391),(778+j*11,582),(840+j*11,644),(958,644+j*7)],"#9ed4ad",2)
    for i in range(40):
        x=362+i*14
        box(x,244,x+9,292,COPPER,r=2)
    box(343,235,938,286,INK,None,8)
    for i in range(20):
        for j in range(2):
            x=372+i*28
            y=249+j*23
            box(x-7,y-7,x+7,y+7,"#293c40","#668581",2)
            box(x-4,y-4,x+4,y+4,COPPER,r=1)
    mono(347,309,"J1  /  EXPANSION",17,LIGHT)
    mono(934,309,"01   02   03   04",16,LIGHT,"rm")
    # Repeated SMD packages
    for x0,y0,n in [(372,349,6),(780,598,7),(390,620,4)]:
        for i in range(n):
            x=x0+21*i
            box(x,y0,x+12,y0+28,"#bad3ce",r=2)
            box(x,y0+5,x+12,y0+23,INK)
    for j in range(14):
        for x in (497,740):
            box(x,377+j*14,x+27,384+j*14,COPPER,r=1)
        for y in (340,565):
            box(537+j*14,y,544+j*14,y+23,COPPER,r=1)
    box(513,350,752,579,DARK,"#07202b",14,3)
    box(529,366,736,563,"#213e49","#689199",10,2)
    circle(549,386,6,MINT)
    mono(632,447,"X4",80,"#f7f4dc","mm")
    mono(632,509,"IMAGE   CORE",25,MINT,"mm")
    mono(632,539,"A7   B8   3C   D6",14,"#f7f4dc","mm")
    # A USB-C-like oval with a thin central tongue
    box(191,328,331,436,"#b7c7c6",INK,12,3)
    box(178,336,248,428,"#e4eee8",INK,16,3)
    box(191,346,235,418,INK,None,17)
    box(209,355,217,409,COPPER,r=4)
    for y in (344,403):
        box(269,y,306,y+15,"#718c8b",INK,3,1)
    mono(274,456,"J2",17,LIGHT)
    box(195,513,348,635,"#d9e8e5",INK,9,3)
    box(176,519,238,629,"#91aaa8",INK,5,3)
    box(186,531,225,617,INK,r=4)
    box(193,539,203,609,"#edc282",r=2)
    for y in range(544,610,11):
        line([(203,y),(212,y)],COPPER,3)
    for x in (265,305):
        for y in (531,596):
            box(x,y,x+19,y+19,"#79999c",INK,3)
    mono(273,653,"J3",17,LIGHT)
    for j in range(2):
        y=338+j*146
        box(905,y,1086,y+129,"#d9e8e5",INK,7,3)
        box(1012,y-5,1097,y+135,"#a6bfbd",INK,6,3)
        box(1023,y+7,1086,y+123,INK,None,4)
        box(1034,y+15,1053,y+115,"#43abd3",r=2)
        for k in range(8):
            box(1047,y+19+12*k,1066,y+24+12*k,COPPER,r=1)
        for y2 in (y+21,y+82):
            box(932,y2,971,y2+26,"#96afae",INK,4,2)
        box(865,y+54,894,y+74,TEAL,r=2)
        mono(890,y+64,"J"+str(4+j),15,LIGHT,"rm")
    for i, c in enumerate([MINT, "#fde06f","#fa8d55"]):
        x=704+i*55
        box(x,662,x+32,680,INK,r=3)
        box(x+6,663,x+26,679,c,r=2)
        mono(x+16,701,"L"+str(i+1),15,LIGHT,"mm")
    mono(363,699,"PWR   5V",21,LIGHT)
    def note(x,y,head,detail,end,align):
        a=align+"m"
        label(x,y,head,24,INK,"CJK_BOLD",a)
        mono(x,y+32,detail,16,TEAL,a)
        line([(x,y+54),end],ORANGE,2)
        circle(*end,5,ORANGE)
    note(53,301,"供电","TYPE-C",(187,355),"l")
    note(53,494,"显示","VIDEO",(187,548),"l")
    note(1226,329,"数据 A","USB 01",(1087,383),"r")
    note(1226,476,"数据 B","USB 02",(1087,530),"r")
    label(637,169,"扩展接口",23,INK,"CJK_BOLD","mm")
    line([(637,186),(637,241)],ORANGE,2)
    circle(637,241,5,ORANGE)
    line([(788,667),(799,678),(799,724),(834,746),(834,762)],ORANGE,2)
    circle(788,667,5,ORANGE)
    label(834,784,"状态指示灯",23,INK,"CJK_BOLD","mm")
    # Fine-line resolution and text chart
    line([(52,819),(1228,819)],"#94aba5",2)
    mono(53,863,"Aa  0123",36)
    mono(273,865,"R8  B6  J3",24,TEAL)
    mono(471,865,"S5  G6  0O  1I",16)
    for i,w in enumerate((1,2,3,4)):
        for j in range(10):
            x=789+i*110+j*9
            line([(x,882),(x+19,847)],INK,w)
    label(53,915,"仅作图像演示，不代表实际接口或引脚定义",19,TEAL,"CJK_FONT")
    for i in range(4):
        mono(838+110*i,914,f"{i+1} px",17,TEAL,"mm")
    hr = art.resize((1280,960),Image.Resampling.LANCZOS)
    hr.save(folder / "reference.png")
    hr.resize((320,240),Image.Resampling.BICUBIC).save(folder / "input.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    generate(parser.parse_args().output)
