"""Prints one JSON line with everything the acceptance list asks about."""
import bpy, json
s = bpy.context.scene; bpy.ops.file.make_paths_relative() if False else None
sh = sorted(s.timeline_markers, key=lambda m: m.frame)
print('JSON'+json.dumps(dict(blender=bpy.app.version_string, fps=s.render.fps, unit=[s.unit_settings.system, s.unit_settings.scale_length],
  res=[s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage], samples=s.cycles.samples, view=[s.view_settings.view_transform, s.view_settings.look],
  frames=[s.frame_start, s.frame_end], output=s.render.filepath,
  shots=[dict(name=m.name, start=m.frame, end=(sh[k+1].frame-1 if k+1 < len(sh) else s.frame_end), camera=m.camera.name, lens=m.camera.data.lens,
    camera_keys=sum(len(f.keyframe_points) for f in m.camera.animation_data.action.fcurves)) for k, m in enumerate(sh)],
  bones=len(bpy.data.armatures[0].bones), bone_fcurves=len(bpy.data.objects['RIG_PowerBank'].animation_data.action.fcurves),
  external_images=[i.filepath for i in bpy.data.images if i.source == 'FILE' and not i.packed_file], libraries=len(bpy.data.libraries), fonts=len(bpy.data.fonts),
  no_material=[o.name for o in bpy.data.objects if o.type == 'MESH' and not any(o.data.materials)],
  unbaked_sims=[o.name+':'+m.type for o in bpy.data.objects for m in o.modifiers if m.type in ('CLOTH','FLUID','SOFT_BODY','PARTICLE_SYSTEM','DYNAMIC_PAINT','NODES')]+[o.name+':RIGID_BODY' for o in bpy.data.objects if o.rigid_body],
  orphans=sum(1 for c in (bpy.data.meshes, bpy.data.materials, bpy.data.actions, bpy.data.cameras) for d in c if not d.users),
  tris=sum(len(p.vertices)-2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons), objects=len(bpy.data.objects))))
