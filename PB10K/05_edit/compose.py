"""Convert scene-linear EXR frames to display PNG with the project's own view transform, then encode.
blender -b 01_project/PB10K.blend -P 05_edit/compose.py -- <04_render> <tmp_png_dir>"""
import bpy, sys, os, glob
src, dst = sys.argv[sys.argv.index('--')+1:][:2]; os.makedirs(dst, exist_ok=True); s = bpy.context.scene
i = s.render.image_settings; i.file_format = 'PNG'; i.color_depth = '8'; i.color_mode = 'RGB'
for p in sorted(glob.glob(os.path.join(src, '*', '*.exr'))):
    im = bpy.data.images.load(p); im.save_render(os.path.join(dst, os.path.basename(p)[:-4]+'.png'), scene=s); bpy.data.images.remove(im)
print('COMPOSED', len(os.listdir(dst)))
