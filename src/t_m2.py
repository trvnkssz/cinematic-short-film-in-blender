import sys
import shots,bpy,actor,util
S=shots.J_mirror(); S.update(3678); c=bpy.context.scene.camera; print(c.location, c.rotation_euler, c.data.dof.focus_distance); print(bpy.data.objects['mglassA'].matrix_world.translation, bpy.data.objects['pumpA'].location if 'pumpA' in bpy.data.objects else '')
dg=bpy.context.evaluated_depsgraph_get(); from mathutils import Vector
o=c.location.copy(); d=(bpy.data.objects['mglassA'].matrix_world.translation-o).normalized()
for i in range(4):
    r=bpy.context.scene.ray_cast(dg,o,d); print(r[4].name if r[4] else None, r[1], r[2]); 
    if not r[0]: break
    n=r[2]; d=(d-2*d.dot(n)*n).normalized(); o=r[1]+d*.002
c.data.dof.use_dof=False; util.setup(700,294,12,1.8); util.render(sys.argv[1])
