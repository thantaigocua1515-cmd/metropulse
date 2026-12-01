"""Render normalized Blender building collections to MetroPulse sprite cells.

Each source collection name is "<skin>/<building>/<level>". Its local floor
origin belongs at the collection instance offset, the entrance faces -Y, and
one Blender unit equals one full game lot. Do not include terrain tiles.
"""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import time

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


WIDTH, HEIGHT = 216, 390
ANCHOR = (108, 335)
PIXELS_PER_LOT = 192 / math.sqrt(2)
FACING = (math.pi/2, math.pi, -math.pi/2, 0)


def configure(scene, args):
    cam_data = bpy.data.cameras.new("Sprite projection")
    camera = bpy.data.objects.new("Sprite projection", cam_data)
    scene.collection.objects.link(camera)
    camera.location = (8, -8, 8 * math.sqrt(2 / 3))
    camera.rotation_euler = (-camera.location).to_track_quat("-Z", "Y").to_euler()
    cam_data.type = "ORTHO"
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.ortho_scale = WIDTH / PIXELS_PER_LOT
    scene.camera = camera
    scene.render.engine = args.engine
    scene.render.threads_mode = "FIXED"
    scene.render.threads = args.threads
    scene.render.film_transparent = True
    scene.render.resolution_x = WIDTH
    scene.render.resolution_y = HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 15
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 3
    scene.cycles.use_persistent_data = True
    bpy.context.view_layer.update()
    cam_data.shift_y = (ANCHOR[1] - HEIGHT / 2) / WIDTH
    bpy.context.view_layer.update()
    for point, expected in [
        ((0, 0, 0), ANCHOR),
        ((1, 0, 0), (ANCHOR[0]+96, ANCHOR[1]+48)),
        ((0, -1, 0), (ANCHOR[0]-96, ANCHOR[1]+48)),
    ]:
        p = world_to_camera_view(scene, camera, Vector(point))
        actual = (p.x*WIDTH, (1-p.y)*HEIGHT)
        if math.dist(actual, expected) > .005:
            raise RuntimeError(f"Invalid sprite projection: {point} maps to {actual}, expected {expected}")
    print(f"PROJECTION {WIDTH}x{HEIGHT} anchor {ANCHOR} lot 192x96 px", flush=True)


def sources(args):
    if args.sample:
        kinds = ("house_small", "office_tower", "waste_plant")
        for index, collection in enumerate(list(bpy.context.scene.collection.children)[:3]):
            for group in collection.children:
                for obj in group.objects:
                    if obj.name.startswith("Chamfered city tile"):
                        obj.hide_render = True
            yield "default", kinds[index], 1, collection, .91 / 7.5, Vector(((index-1)*9, 0, .02))
        return
    for collection in list(bpy.context.scene.collection.children):
        parts = collection.name.split("/")
        if len(parts) != 3:
            continue
        skin, family, level = parts
        yield skin, family, int(level), collection, 1.0, Vector((0,0,0))


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--out", required=True, type=Path)
    cli.add_argument("--engine", choices=("CYCLES", "BLENDER_EEVEE_NEXT"), default="CYCLES")
    cli.add_argument("--samples", type=int, default=8)
    cli.add_argument("--threads", type=int, default=2)
    cli.add_argument("--sample", action="store_true", help="Benchmark the approved three-building demo .blend")
    args = cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    args.out.mkdir(parents=True, exist_ok=True)
    projection = args.out / "projection.json"
    metrics = {"size": [WIDTH, HEIGHT], "anchor": list(ANCHOR), "tile": [192, 96]}
    working = projection.with_suffix(f".{os.getpid()}.json")
    working.write_text(json.dumps(metrics) + "\n")
    try:
        os.link(working, projection)
    except FileExistsError:
        if json.loads(projection.read_text()) != metrics:
            raise ValueError("Output directory contains sprites with a different projection")
    finally:
        working.unlink()
    scene = bpy.context.scene
    jobs = list(sources(args))
    if not jobs:
        raise ValueError("No sprite collections")
    for _, _, _, collection, _, _ in jobs:
        scene.collection.children.unlink(collection)
    configure(scene, args)
    instance = bpy.data.objects.new("Sprite collection instance", None)
    scene.collection.objects.link(instance)
    instance.instance_type = "COLLECTION"
    for skin, family, level, collection, scale, offset in jobs:
        directory = args.out / skin / family
        directory.mkdir(parents=True, exist_ok=True)
        instance.instance_collection = collection
        instance.scale = (scale,) * 3
        for rotation in range(4):
            frame = directory / f"{level:02d}_{rotation}.png"
            if frame.exists():
                continue
            instance.rotation_euler.z = FACING[rotation]
            instance.location = -(instance.rotation_euler.to_matrix() @ (offset*scale))
            working = frame.with_suffix(".render.png")
            scene.render.filepath = str(working)
            start = time.monotonic()
            bpy.ops.render.render(write_still=True)
            os.replace(working, frame)
            print(f"FRAME {skin}/{family}/{frame.name} {time.monotonic()-start:.3f}s", flush=True)


if __name__ == "__main__":
    main()
