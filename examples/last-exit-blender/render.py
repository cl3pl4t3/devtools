"""python render.py still <frame> <out.png> [pct] [samples]   |   python render.py seq <start> <end> [step]   (resumable)"""
import sys, os, time, bpy, addon_utils
H = os.path.dirname(os.path.abspath(__file__)); addon_utils.enable('cycles'); bpy.ops.wm.open_mainfile(filepath=f'{H}/{os.environ.get('BLEND', 'cache/last_exit.blend')}'); S = bpy.context.scene; a = sys.argv[1:]
def shot(f, p): S.frame_set(f); S.render.filepath = p; t = time.time(); bpy.ops.render.render(write_still=True); print(f'FRAME {f} {time.time()-t:.1f}s', flush=True)
if a[0] == 'still':
    if len(a) > 3: S.render.resolution_percentage = int(a[3])
    if len(a) > 4: S.cycles.samples = int(a[4])
    shot(int(a[1]), os.path.abspath(a[2]))
else:                                       # sequence: 1280x536, lean path settings (about 35 s a frame on 4 cores)
    c = S.cycles; S.render.resolution_x, S.render.resolution_y = 1280, 536; c.samples = 10; c.adaptive_min_samples = 4; c.max_bounces = 3; c.diffuse_bounces = c.glossy_bounces = 1; c.transmission_bounces = 0
    os.makedirs(f'{H}/frames', exist_ok=True)
    for f in range(int(a[1]), int(a[2])+1, int(a[3]) if len(a) > 3 else 1):
        p = f'{H}/frames/{f:04d}.png'
        if not os.path.exists(p): shot(f, p)
