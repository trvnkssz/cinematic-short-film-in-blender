import sys
import shots,bpy,actor
S=shots.world('dark',shots.LAN_B,'JM')
for k,C in (('A',S.J),('B',S.M)):
    o=bpy.data.objects['mglass'+k]; print(k,'loc',o.matrix_world.translation, 'dims',o.dimensions); 
    p=o.data.polygons[0]; print(' n',[tuple(round(x,2) for x in (o.matrix_world.to_3x3()@q.normal)) for q in o.data.polygons][:6]); print(' head',actor.headpos(C))
print('chair',bpy.data.objects['chair'].location, 'table',[ (o.name,tuple(round(x,2) for x in o.matrix_world.translation),tuple(round(x,2) for x in o.dimensions)) for o in bpy.data.objects if 'tab' in o.name.lower()][:4])
