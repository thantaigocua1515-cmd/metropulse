"""Validate a complete Blender pack and write WebP assets into a staging tree."""
import argparse
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path

from PIL import Image


spec = spec_from_file_location("metro_sprite_contract", Path(__file__).with_name("build-sprites.py"))
pipeline = module_from_spec(spec)
spec.loader.exec_module(pipeline)
PADDING = 2
LEVELS = 25


def metadata(path, name):
    source = path.read_text()
    header, raw = source.split(f"const {name} = ", 1)
    return header, json.loads(raw.strip().removesuffix(";"))


def box(path, metrics):
    with Image.open(path) as im:
        if im.mode != "RGBA" or list(im.size) != metrics["size"]:
            raise ValueError(f"{path}: incompatible sprite cell")
        bounds = im.getchannel("A").getbbox()
        if not bounds or min(bounds[:2]) <= 0 or bounds[2] >= im.width or bounds[3] >= im.height:
            raise ValueError(f"{path}: alpha is empty or touches a cell edge")
        x, y = metrics["anchor"]
        w, h = metrics["tile"]
        if bounds[0] < x-w/2 or bounds[2] > x+w/2 or bounds[1] >= y or bounds[3] > y+h/2+3:
            raise ValueError(f"{path}: sprite exceeds the single-lot pixel envelope")
        return bounds


def dimensions(meta):
    return tuple(round(meta[key]*pipeline.RESOLUTION) for key in ("w", "h"))


def stage(source, out, repo, skins):
    public = repo / "public"
    if out.resolve().is_relative_to(public):
        raise ValueError("Stage outside public/; inspect a complete pack before installing")
    metrics = json.loads((source/"projection.json").read_text())
    if metrics != {"size":[216,390],"anchor":[108,335],"tile":[192,96]}:
        raise ValueError("Unexpected sprite projection")
    frames = [(level, rot, f"{level:02d}_{rot}") for level in range(1, LEVELS+1) for rot in range(4)]
    boxes = {skin: {gid: [box(source/skin/gid/(name+".png"), metrics) for _, _, name in frames]
                    for gid in pipeline.IDS} for skin in skins}
    if "default" in skins:
        write_packs(source,out,public,metrics,frames,boxes,["default"],"sprites.js","SPRITES")
    themed = [skin for skin in skins if skin != "default"]
    if themed:
        write_packs(source,out,public,metrics,frames,boxes,themed,"skin-sprites.js","SKIN_SPRITES")


def write_packs(source,out,public,metrics,frames,boxes,skins,js_name,js_var):
    header, all_meta = metadata(public/"js"/js_name, js_var)
    (out/"js").mkdir(parents=True, exist_ok=True)
    for skin in skins:
        pack = all_meta if skin == "default" else all_meta[skin]
        write_pack(source,out,public,skin,metrics,frames,boxes[skin],pack)
    (out/"js"/js_name).write_text(
        header + f"const {js_var} = " + json.dumps(all_meta, separators=(",", ":")) + ";\n",
        encoding="utf-8")


def write_pack(source,out,public,skin,metrics,frames,boxes,pack):
    ax, ay = metrics["anchor"]
    for gid in pipeline.IDS:
        meta = pack[gid]
        original = public/"img"/("bld" if skin == "default" else f"skins/{skin}")/gid
        target = out/original.relative_to(public)
        target.mkdir(parents=True, exist_ok=True)
        scale = 1.
        for (level, _, name), (left, top, right, bottom) in zip(frames, boxes[gid]):
            group = meta if level <= pipeline.LEVELS else meta["late"]
            w,h = dimensions(group)
            with Image.open(original/(name+".webp")) as old:
                if old.size != (w,h):
                    raise ValueError(f"{gid}/{name}: metadata dimensions do not match legacy image")
            tx,ty = (group[k]*pipeline.RESOLUTION for k in ("ax", "ay"))
            for span, limit in zip((ax-left, ay-top, right-ax, bottom-ay), (tx,ty,w-tx,h-ty)):
                if span > 0:
                    scale = min(scale, (limit-PADDING)/span)
        if scale <= 0:
            raise ValueError(f"{gid}: no positive scale fits the original canvas")
        for level, rot, name in frames:
            group = meta if level <= pipeline.LEVELS else meta["late"]
            tx,ty = (group[k]*pipeline.RESOLUTION for k in ("ax", "ay"))
            with Image.open(source/skin/gid/(name+".png")) as im:
                sprite = im.transform(dimensions(group), Image.Transform.AFFINE,
                                      (1/scale, 0, ax-tx/scale, 0, 1/scale, ay-ty/scale),
                                      Image.Resampling.BICUBIC)
            bounds = sprite.getchannel("A").getbbox()
            if not bounds or min(bounds[:2]) <= 0 or bounds[2] == sprite.width or bounds[3] == sprite.height:
                raise ValueError(f"{gid}/{name}: transformed sprite is empty or clipped")
            meta["tops"][level-1][rot] = max(1, round((ty-bounds[1])/pipeline.RESOLUTION))
            sprite.save(target/(name+".webp"), quality=84, method=4)
            if (level, rot) == (1,0):
                pipeline.thumbnail(sprite).save(target/"thumb.webp", quality=86, method=4)
        print(f"{skin}/{gid}: {len(frames)} frames, common fit scale {scale:.3f}")
    print(f"{skin}: {len(boxes)*len(frames)} sprites + {len(boxes)} thumbnails; staged at {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--skin", nargs="+", choices=("default", *pipeline.SKINS), required=True)
    args = parser.parse_args()
    stage(args.source, args.out, Path(__file__).resolve().parents[1], args.skin)
