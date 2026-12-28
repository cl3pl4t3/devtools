"""python build.py -> cache/last_exit.blend   (needs cache/fog1, cache/fog2 from sim_fog.py)"""
import sys, os, time, bpy, addon_utils, numpy as np
from math import sin, cos, pi, radians, atan
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, man, world as W
from lib import *
t0 = time.time(); log = lambda *a: print(f'[{time.time()-t0:6.1f}s]', *a, flush=True)
C = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cache'); F = 360
bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable('cycles'); S = bpy.context.scene
S.render.engine = 'CYCLES'; S.frame_start, S.frame_end, S.render.fps = 1, F, 24
M = W.materials(); W.ground(M, F); log('ground'); W.signs(M); W.truck(M); W.poles(M); W.diner(M, F); W.city(M); log('props')
rig = man.build_arm(F); man.build_meshes(M, rig); log('man')
red = man.cloth_mat('scarf', (.85, .026, .018), (.62, .016, .012), 420, snow=.05, bump=.5)
nt = red.node_tree; t = T(nt); p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); o = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); t.set(o, 0, t.mix(.45, p.outputs[0], t.n('ShaderNodeBsdfTranslucent', Color=(1., .04, .025)).outputs[0]))
A = [(64, 15, (.150, -.150, 1.600), (1, .10, .10), 2), (42, 12, (.130, -.165, 1.560), (1, -.12, -.16), 5)]
import subprocess; ps = [subprocess.Popen([sys.executable, '-c', f'import sys; sys.path.insert(0, {os.path.dirname(C)!r}); import man; man.scarf_get({F}, *{a!r})']) for a in A]; [q.wait() for q in ps]   # both sims in parallel
for n_, a in zip(('ScarfLong', 'ScarfShort'), A): man.scarf(F, C, n_, red, *a); log('scarf')
W.world(); fc, af = W.fog_groups(); W.fogify(af, ('flakeL', 'flakeM', 'lglass', 'flame')); W.fog(C, F, fc); log('fog')
# camera: one take, low, 32 mm, slow follow with a little operator weight in it
cd = bpy.data.cameras.new('Cam'); cam = bpy.data.objects.new('Cam', cd); S.collection.objects.link(cam); S.camera = cam; cd.lens = 32; cd.sensor_width = 36; cd.clip_start = .05; cd.clip_end = 900
cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.2; cd.dof.aperture_blades = 7
for f in range(0, F+2):
    u = f/F; e = u*u*(3-2*u); ph = 2*pi*f/36; y = FPS_V*f-5.0+.28*e+.03*sin(f*.023)
    cam.location = (.0+.10*e+.018*sin(f*.043)+.006*sin(ph), y, .60+.05*e+.010*sin(f*.061+1)+.005*sin(2*ph))
    cam.rotation_euler = (radians(90+4.5-.35*e+.10*sin(f*.051)), radians(.16*sin(f*.037)), radians(-.9*e+.14*sin(f*.029+2)))
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f); cd.dof.focus_distance = FPS_V*f-y+.0; cd.dof.keyframe_insert('focus_distance', frame=f)
W.flakes(F, cam)
# light: a broad, sourceless back-glow through the fog, plus the lantern
l = bpy.data.lights.new('Afterglow', 'SUN'); l.energy = 1.45; l.angle = radians(5); l.color = (.70, .84, 1.); o = bpy.data.objects.new('Afterglow', l); S.collection.objects.link(o); o.rotation_euler = (radians(-(90-14)), 0, radians(48)); o.visible_glossy = False
l = bpy.data.lights.new('SkyFill', 'SUN'); l.energy = .16; l.angle = radians(100); l.color = (.58, .76, 1.); o = bpy.data.objects.new('SkyFill', l); S.collection.objects.link(o); o.rotation_euler = (radians(48), 0, radians(35)); o.visible_glossy = False
l = bpy.data.lights.new('LanternLight', 'POINT'); l.energy = 20; l.color = (1, .47, .16); l.shadow_soft_size = .03; o = bpy.data.objects.new('LanternLight', l); S.collection.objects.link(o); o.visible_camera = False
hm, t = newmat('foghalo'); ob = t.n('ShaderNodeTexCoord').outputs['Object']; r = t.vm('LENGTH', ob); a = t.m('MULTIPLY', t.m('EXPONENT', t.m('MULTIPLY', r, -7.)), t.mr(r, .55, .95, 1., 0.))
ad = t.n('ShaderNodeAddShader'); nt = hm.node_tree; nt.links.new(t.n('ShaderNodeBsdfTransparent').outputs[0], ad.inputs[0]); nt.links.new(t.n('ShaderNodeEmission', Color=(1, .42, .13), Strength=t.m('MULTIPLY', a, .55)).outputs[0], ad.inputs[1]); t.out(ad.outputs[0])
halo = mesh('LanternHalo', [(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], [(0, 1, 2, 3)], hm); halo.visible_shadow = halo.visible_diffuse = halo.visible_glossy = False
rng = np.random.default_rng(1)
from mathutils import Vector
for f in range(0, F+2):
    c = man.pose(f)['lantern']@Vector(np.array(man.HAND)+(0, 0, -.20)); o.location = c; halo.location = c+Vector((0, -.09, 0)); fl = 1+.10*sin(f*.9)*sin(f*.37+1)+.07*rng.normal(); l.energy = 20*fl
    o.keyframe_insert('location', frame=f); halo.keyframe_insert('location', frame=f); l.keyframe_insert('energy', frame=f)
# render
R = S.render; R.resolution_x, R.resolution_y = 1920, 804; R.use_motion_blur = True; R.motion_blur_shutter = .45; R.use_persistent_data = True
c = S.cycles; c.samples = 48; c.use_adaptive_sampling = True; c.adaptive_threshold = .05; c.adaptive_min_samples = 6; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transmission_bounces = 2; c.transparent_max_bounces = 40; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4; c.use_light_tree = False
V = S.view_settings; V.view_transform = 'AgX'; V.look = 'AgX - High Contrast'; V.exposure = .25
g = bpy.data.node_groups.new('Comp', 'CompositorNodeTree'); S.compositing_node_group = g; g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
rl = g.nodes.new('CompositorNodeRLayers'); out = g.nodes.new('NodeGroupOutput'); prev = rl.outputs['Image']
for ty, th, st, sz in (('Bloom', 1.1, .35, .55), ('Fog Glow', 1.6, .22, .8)):
    n = g.nodes.new('CompositorNodeGlare'); n.inputs['Type'].default_value = ty; n.inputs['Quality'].default_value = 'High'; n.inputs['Threshold'].default_value = th; n.inputs['Strength'].default_value = st; n.inputs['Size'].default_value = sz; g.links.new(prev, n.inputs['Image']); prev = n.outputs['Image']
g.links.new(prev, out.inputs[0]); R.use_compositing = True
R.image_settings.file_format = 'PNG'; R.image_settings.color_depth = '8'
bpy.ops.wm.save_as_mainfile(filepath=f'{C}/last_exit.blend', compress=False); log('saved')
