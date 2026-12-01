"""Build six-level Blender sprite review sheets, with legacy comparison rows."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


LEVELS = (1, 5, 10, 15, 20, 25)
SCALE = .71
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def metadata(public, skin):
    filename = "sprites.js" if skin == "default" else "skin-sprites.js"
    source = (public/"js"/filename).read_text()
    data = json.loads(source.split(" = ",1)[1].strip().removesuffix(";"))
    return {gid:m for gid,m in (data if skin=="default" else data[skin]).items() if gid!="road"}


def pack_dir(public, skin):
    return public / "img" / ("bld" if skin=="default" else f"skins/{skin}")


def art(root, family, level, meta, raw):
    with Image.open(root/family/f"{level:02d}_0.{('png' if raw else 'webp')}") as image:
        if raw:
            return image.copy(), (108,335)
        m=meta if level<=10 else meta["late"]
        return image.copy(), tuple(round(m[key]*3) for key in ("ax","ay"))


def place(sheet, im, anchor, center):
    bounds=im.getchannel("A").getbbox()
    if not bounds:
        raise ValueError("Blank sprite")
    left,top,right,bottom=bounds
    x,y=center
    cropped=im.crop(bounds)
    cropped=cropped.resize(tuple(round(v*SCALE) for v in cropped.size),Image.Resampling.LANCZOS)
    sheet.alpha_composite(cropped,(round(x+(left-anchor[0])*SCALE),round(y+(top-anchor[1])*SCALE)))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--old",type=Path,required=True)
    parser.add_argument("--new",type=Path,required=True)
    parser.add_argument("--skin",default="default")
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--raw",action="store_true")
    args=parser.parse_args()
    old_meta=metadata(args.old,args.skin)
    new_meta=old_meta if args.raw else metadata(args.new,args.skin)
    old=pack_dir(args.old,args.skin)
    new=args.new/args.skin if args.raw else pack_dir(args.new,args.skin)
    args.out.mkdir(parents=True,exist_ok=True)
    families=list(old_meta)
    for index in range(0,len(families),6):
        gids=families[index:index+6]
        tiers=((new,new_meta,args.raw),(old,old_meta,False))
        rows=[[[art(directory,gid,level,meta[gid],raw) for level in LEVELS]
               for directory,meta,raw in tiers] for gid in gids]
        baselines=[[
            max(34,max(round((anchor[1]-img.getchannel("A").getbbox()[1])*SCALE)
                       for img,anchor in line))+7 for line in row] for row in rows]
        heights=[sum(offsets)+88 for offsets in baselines]
        im=Image.new("RGBA",(1170,132+sum(heights)),"#f1f0e9")
        d=ImageDraw.Draw(im)
        d.text((27,20),f"MetroPulse  /  {args.skin.upper()}  /  {index//6+1}",fill="#143b46",font=ImageFont.truetype(BOLD,34))
        d.text((27,74),"Trên: Blender  ·  Dưới: 4.8.4  ·  Cùng tỉ lệ và điểm neo",fill="#4b6971",font=ImageFont.truetype(FONT,19))
        for i,level in enumerate(LEVELS):
            d.text((228+i*155,110),f"L{level:02d}",fill="#1c5760",font=ImageFont.truetype(BOLD,17),anchor="mt")
        y=132
        for j,(gid,row,offsets,height) in enumerate(zip(gids,rows,baselines,heights)):
            d.rectangle((22,y+1,1147,y+height-2),fill="#e9efec" if j%2==0 else "#f7f7f0")
            d.text((35,y+height//2),gid.replace("_"," "),fill="#153844",font=ImageFont.truetype(BOLD,14))
            yy=y
            for line,offset in zip(row,offsets):
                yy+=offset
                for i,(sprite,anchor) in enumerate(line):
                    x=228+i*155
                    d.polygon([(x-68,yy),(x,yy-34),(x+68,yy),(x,yy+34)],fill="#b6c9a7",outline="#839d7c")
                    place(im,sprite,anchor,(x,yy))
                yy+=44
            y+=height
        path=args.out/f"{args.skin}-{index//6+1}.jpg"
        im.convert("RGB").save(path,quality=94,subsampling=0)
        print(path)


if __name__=="__main__":
    main()
