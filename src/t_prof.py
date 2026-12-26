import sys,time
import shots,util,bpy
n,f,mode=sys.argv[1],int(sys.argv[2]),sys.argv[3]
S=shots.SH[n](); util.setup(832,348,8,S.exp,noise=.08); s=bpy.context.scene; s.render.threads_mode='FIXED'; s.render.threads=1; c=s.cycles
if mode=='spp1': c.samples=1
if mode=='nodn': c.use_denoising=False
if mode=='sub1':
    for o in bpy.data.objects:
        for m in o.modifiers:
            if m.type=='SUBSURF': m.render_levels=1
for g in (f,f+3): t=time.time(); S.update(g); t1=time.time(); util.render(f'prof_{mode}.png'); print('PROF',n,mode,round(t1-t,1),round(time.time()-t1,1),flush=True)
