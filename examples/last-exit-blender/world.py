"""Everything that froze: snowfield, black ice, signs, fences, truck, poles, diner, city, fog, flakes."""
import numpy as np, bpy
from math import pi, sin, cos, radians
from lib import *

def basic(name, c, rough=.6, metal=0., snow=.6, c2=None, scale=3., bump=.3):
    """Weathered surface with rime: snow gathers on up-facing normals and in noise patches."""
    m, t = newmat(name); P = t.pos(); n = t.noise(P, scale, 5, .65); nf = t.noise(P, scale*9, 4, .6)
    b = t.col(t.mr(n, .4, .62), c, c2 or tuple(x*.55 for x in c)); nz = t.sep(t.n('ShaderNodeNewGeometry').outputs['Normal'])[2]
    a = t.m('ADD', nz, t.m('MULTIPLY', t.m('SUBTRACT', nf, .5), 1.5)); a = t.m('ADD', a, t.m('MULTIPLY', t.m('SUBTRACT', n, .5), 1.6))
    s = t.mr(a, 1.0-snow, 1.45-snow); b = t.col(s, b, (.70, .79, .9)); bp = t.n('ShaderNodeBump', Strength=bump, Distance=.02, Height=nf).outputs[0]
    p = t.n('ShaderNodeBsdfPrincipled', Base_Color=b, Roughness=rough, Metallic=metal if metal == 0 else t.m('MULTIPLY', t.m('SUBTRACT', 1., s), metal), Normal=bp); t.out(p.outputs[0]); return m
def emis(name, c, s): m, t = newmat(name); t.out(t.n('ShaderNodeEmission', Color=c, Strength=s).outputs[0]); return m

def materials():
    M = {}
    for nm, sc in (('snow', 1.), ('snowman', 6.)):
        m, t = newmat(nm); P = t.pos() if nm == 'snow' else t.n('ShaderNodeAttribute', {'attribute_name': 'rest'}).outputs['Vector']
        a = t.noise(P, 1.3*sc, 5, .6); g = t.noise(P, 34*sc**.5, 4, .7); w = t.noise(t.vm('MULTIPLY', P, (2.2, 9., 4.)), 2.*sc, 4, .6, .6)
        h = t.m('ADD', t.m('MULTIPLY', g, .35), t.m('MULTIPLY', w, .65)); b = t.n('ShaderNodeBump', Strength=.5, Distance=.018 if nm == 'snow' else .008, Height=h).outputs[0]
        c = t.col(t.mr(a, .35, .65), (.70, .79, .90), (.82, .87, .93)); p = t.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.55, Normal=b, Sheen_Weight=.25)
        p.inputs['Specular IOR Level'].default_value = .35; t.out(p.outputs[0]); M[nm] = m
    # black ice: near mirror, hairline fractures, wind-dragged snow dust
    m, t = newmat('ice'); P = t.pos(); warp = t.vm('ADD', P, t.vm('SCALE', t.n('ShaderNodeTexNoise', Vector=P, Scale=1.1, Detail=4.).outputs[1], scale=.9))
    def crack(sc, w): return t.m('SUBTRACT', 1., t.mr(t.n('ShaderNodeTexVoronoi', {'feature': 'DISTANCE_TO_EDGE'}, Vector=warp, Scale=sc).outputs['Distance'], 0., w))
    cr = t.m('MAXIMUM', t.m('MULTIPLY', crack(.38, .034), 1.), t.m('MULTIPLY', crack(1.3, .045), t.m('MULTIPLY', t.mr(t.noise(P, .6), .42, .6), .75)))
    stv = t.n('ShaderNodeMapping', Vector=P, Rotation=(0, 0, .45), Scale=(.35, 2.6, 1)).outputs[0]; dust = t.noise(stv, 1.5, 6, .68, .4)
    ds = t.m('MULTIPLY', t.mr(dust, .56, .64), .95); fine = t.noise(P, 60, 3); film = t.m('MULTIPLY', t.mr(t.m('ADD', dust, t.m('MULTIPLY', fine, .25)), .52, .8), .35)
    ds = t.m('MAXIMUM', ds, t.m('MULTIPLY', film, .6)); c = t.col(cr, (.004, .007, .011), (.42, .54, .66)); c = t.col(ds, c, (.72, .8, .9))
    r = t.m('ADD', .02, t.m('MULTIPLY', t.mr(t.noise(P, 2.3, 4), .4, .75), .10)); r = t.col(ds, r, .7)
    hb = t.m('ADD', t.m('MULTIPLY', t.noise(P, .5, 2), .5), t.m('MULTIPLY', ds, .25)); b = t.n('ShaderNodeBump', Strength=.022, Distance=.05, Height=hb).outputs[0]
    p = t.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=r, Normal=b, IOR=1.42); t.out(p.outputs[0]); M['ice'] = m
    M['wood'] = basic('wood', (.085, .06, .042), .85, snow=.52, c2=(.04, .03, .024), scale=5, bump=.8); M['metal'] = basic('metal', (.22, .23, .25), .38, .9, .45); M['brass'] = basic('brass', (.35, .22, .08), .35, .9, .1)
    M['lantern'] = basic('lanternM', (.10, .035, .022), .42, .75, .28, (.045, .03, .025), 20); M['dark'] = basic('dark', (.018, .02, .024), .5, 0, .45); M['rust'] = basic('rust', (.17, .06, .03), .75, .3, .55, (.07, .035, .025))
    M['truck'] = basic('truck', (.10, .17, .22), .4, .2, .50, (.12, .05, .035)); M['trailer'] = basic('trailer', (.30, .32, .34), .45, .5, .58, (.16, .13, .11), 1.6)
    M['steel'] = basic('steel', (.36, .39, .42), .3, .85, .5, scale=2); M['dred'] = basic('dred', (.24, .02, .018), .4, .1, .5); M['pole'] = basic('pole', (.055, .042, .034), .9, 0, .50, scale=4)
    M['green'] = basic('green', (.01, .13, .065), .45, 0, .42, scale=2.2); M['yellow'] = basic('yellow', (.50, .27, .015), .45, 0, .40, scale=3); M['stop'] = basic('stop', (.38, .015, .015), .45, 0, .42, scale=3); M['white'] = basic('white', (.62, .66, .68), .5, 0, .4)
    m, t = newmat('rime'); f = t.n('ShaderNodeFresnel', IOR=1.31).outputs[0]
    p = t.n('ShaderNodeBsdfPrincipled', Base_Color=(.62, .76, .9), Roughness=.18); tr = t.n('ShaderNodeBsdfTransparent', Color=(.75, .86, .95)).outputs[0]; t.out(t.mix(t.m('ADD', .5, f, clamp=True), tr, p.outputs[0])); M['rime'] = m
    m, t = newmat('winglass'); t.out(t.mix(t.n('ShaderNodeFresnel', IOR=1.45).outputs[0], t.n('ShaderNodeBsdfTransparent', Color=(.03, .035, .045)).outputs[0], t.n('ShaderNodeBsdfGlossy', Roughness=.08).outputs[0])); M['winglass'] = m
    return M

def spaced(a, b, dense, d0, gmax=1.055, lo=None, hi=None):
    c = list(np.arange(a, b, dense)); s = dense; x = c[-1]
    while x < hi: s *= gmax; x += s; c.append(x)
    s = dense; x = a; L = []
    while x > lo: s *= gmax; x -= s; L.append(x)
    return np.array(L[::-1]+c)
def tensor(xs, ys): X, Y = np.meshgrid(xs, ys, indexing='ij'); return X, Y
def quads(nx, ny): i = np.arange(nx*ny).reshape(nx, ny); return np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1)
def print_dz(X, Y, k):
    x0, y0 = foot_plant(k); a = (.10 if k % 2 else -.10); dx, dy = X-x0, Y-y0-.055; u, v = dx-a*dy, dy+a*dx
    n = noise3(X*14, Y*14, k*1.3); r = ((abs(u)/.078)**3+(abs(v)/.195)**3)**(1/3)+.10*n
    z = -.080*(1-ss(.78, 1.12, r))+.026*np.exp(-((r-1.32)/.2)**2)*(1+1.2*n); t = ss(.05, .16, -v-.16)*ss(.55, .20, -v-.10)
    return z-.030*t*np.exp(-(u/.055)**2)*(r > 1)
def ground(M, F):
    xs = spaced(-3.2, 5.2, .028, 0, 1.05, -190, 190); ys = spaced(-6.5, 15., .032, 0, 1.03, -14, 330); X, Y = tensor(xs, ys); Z = height(X, Y)
    a, b = np.searchsorted(xs, [MAN_X-.46, MAN_X+.46]); c, d = np.searchsorted(ys, [-6.2, 13.2])
    kmax = int((F+20)/STEPF)+1; pre = [k for k in range(-13, 0)]; q = quads(*X.shape); hole = np.ones(q.shape[:2], bool); hole[a+3:b-3, c+3:d-3] = False
    Xs, Ys = X[a:b+1, c:d+1], Y[a:b+1, c:d+1]; Zs = Z[a:b+1, c:d+1].copy()
    for k in pre: Zs += print_dz(Xs, Ys, k)
    V = np.stack([X, Y, Z], -1).reshape(-1, 3); mesh('Snowfield', V, q[hole], M['snow'])
    Vs = np.stack([Xs, Ys, Zs+.0004], -1).reshape(-1, 3); o = mesh('FootprintStrip', Vs, quads(*Xs.shape).reshape(-1, 4), M['snow']); o.shape_key_add(name='Basis')
    for k in range(0, kmax+1):                              # each boot print is pressed in on the frame the foot lands
        sk = o.shape_key_add(name=f'step{k:02d}'); W = Vs.copy(); W[:, 2] += print_dz(Xs, Ys, k).ravel(); sk.data.foreach_set('co', W.astype(np.float32).ravel()); sk.value = 0
        f = k*STEPF
        for fr, v in ((f-2, 0.), (f+1, 1.)): sk.value = v; sk.keyframe_insert('value', frame=fr)
    xi = np.linspace(-9, 16, 60); yi = np.linspace(-14, 62, 160); A, B = tensor(xi, yi); mesh('BlackIce', np.stack([A, B, 0*A], -1).reshape(-1, 3), quads(60, 160).reshape(-1, 4), M['ice'])

def place(o, loc, rz=0, rx=0, ry=0): o.location = loc; o.rotation_euler = (rx, ry, rz); return o
def group(objs, loc, rz=0, rx=0, ry=0):
    e = bpy.data.objects.new('grp', None); bpy.context.scene.collection.objects.link(e); place(e, loc, rz, rx, ry)
    for o in objs: o.parent = e
    return e
I3 = np.eye(3)
def text(s, size, loc, mat, rot=(pi/2, 0, 0)):
    cu = bpy.data.curves.new(s, 'FONT'); cu.body = s; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = .004; cu.materials.append(mat)
    fn = '/usr/share/fonts/truetype/freefont/FreeSansBold.ttf'
    try: cu.font = bpy.data.fonts.load(fn)
    except Exception: pass
    o = bpy.data.objects.new(s, cu); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; return o
def ngon(n, r, y, rot=0, th=.012):
    a = np.arange(n)*2*pi/n+rot; v = [(r*cos(q), y-th, r*sin(q)) for q in a]+[(r*cos(q), y+th, r*sin(q)) for q in a]
    return v, [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(i, i+n, (i+1) % n+n, (i+1) % n) for i in range(n)]
def signs(M):
    z = lambda x, y: float(height(x, y))
    # yellow diamond
    g = Geo(); v, f = ngon(4, .58, 0); g.add(np.array(v)+(0, 0, .72), f); a = g.obj('Diamond', M['yellow'], bevel=.006); b = Geo().tube([(0, .03, -1), (0, .03, 1.25)], .03, 6).obj('p', M['metal'])
    v, f = ngon(4, .50, -.014, 0, .001); tri = Geo().box((0, -.016, .80), (.035, .002, .17)).box((0, -.016, .52), (.035, .002, .035)).obj('bang', M['dark'])
    group([a, b, tri, snowcap('sc', (0, 0, 1.17), .12, .05, I3, M['snow'], .06, 3)], (6.4, 8.6, z(6.4, 8.6)+.02), .22, .05, -.24)
    # stop sign
    g = Geo(); v, f = ngon(8, .46, 0, pi/8); g.add(np.array(v)+(0, 0, .34), f); a = g.obj('Stop', M['stop'], bevel=.006); b = Geo().tube([(0, .03, -1), (0, .03, .85)], .03, 6).obj('p', M['metal'])
    group([a, b, text('STOP', .30, (0, -.02, .34), M['white']), snowcap('sc', (0, 0, .76), .19, .06, I3, M['snow'], .08, 5)], (-5.3, 8.2, z(-5.3, 8.2)), -.18, -.04, .16)
    # highway panel
    g = Geo().box((0, 0, 1.0), (1.9, .025, 1.0)); a = g.obj('Hwy', M['green'], bevel=.01); fr = Geo()
    for zz in (.06, 1.94): fr.box((0, -.03, zz), (1.84, .004, .022))
    for xx in (-1.82, 1.82): fr.box((xx, -.03, 1.0), (.022, .004, .92))
    b = Geo().box((-1.2, .1, .3), (.06, .06, 1.9)).box((1.2, .1, .3), (.06, .06, 1.9)).obj('p', M['metal'])
    group([a, b, fr.obj('fr', M['white']), text('EXIT 13', .62, (0, -.03, 1.42), M['white']), text('LAST SERVICES', .34, (0, -.03, .78), M['white']), snowcap('sc', (0, 0, 2.0), 1.9, .10, I3, M['snow'], .16, 7)], (-9.0, 21., z(-9., 21.)-.35), .16, .03, .07)
    # speed limit, almost swallowed
    a = Geo().box((0, 0, .3), (.33, .012, .42)).obj('Spd', M['white'], bevel=.01); group([a, text('SPEED', .15, (0, -.018, .58), M['dark']), text('LIMIT', .15, (0, -.018, .43), M['dark']), text('55', .34, (0, -.018, .16), M['dark']), snowcap('sc', (0, 0, .72), .33, .06, I3, M['snow'], .09, 8)], (4.9, 15.5, z(4.9, 15.5)+.1), .1, .1, .17)
    # fences
    rng = np.random.default_rng(5); posts = Geo(); wires = Geo(); k = 0
    for line in ([(3.75+.13*(i*2.1), 1.2+i*2.1) for i in range(9)], [(-4.1-.10*i, 2.+i*2.3) for i in range(12)]):
        tops = []
        for i, (x, y) in enumerate(line):
            x += rng.normal(0, .1); hh = rng.uniform(.38, .85); lx, ly = rng.normal(.05, .13), rng.normal(0, .09); z0 = z(x, y); R = rotm(ly, lx, rng.uniform(-.3, .3)); n = 7
            zz = np.linspace(-.6, hh, n); r = .058*(1+.1*rng.normal(size=n)); posts.tube(np.stack([0*zz, 0*zz, zz], -1)@R.T+(x, y, z0), r, 7); c = R@np.array([0, 0, hh]); tops.append(np.array((x, y, z0))+R@np.array([0, -.05, hh*.72]))
            snowcap(f'fc{k}', np.array((x, y, z0-.012))+c, .066, .066, R, M['snow'], .075, k, .016); k += 1
        for a, b in zip(tops[:-1], tops[1:]):
            t = np.linspace(0, 1, 14)[:, None]; sag = rng.uniform(.04, .28); p = a*(1-t)+b*t-np.array([0, 0, 1])*sag*4*t*(1-t); wires.tube(p, .008, 5, False)
            for q in np.linspace(.08, .92, 8): c = a*(1-q)+b*q-np.array([0, 0, sag*4*q*(1-q)]); wires.tube([c, c-(0, 0, rng.uniform(.02, .11))], [.009, .001], 4, False)
    posts.obj('FencePosts', M['pole'], True); wires.obj('FenceWire', M['rime'], True)

def truck(M):
    b = Geo(); c = Geo(); d = Geo(); w = Geo(); r = Geo(); lift = 1.45
    c.box((0, 9.4, -.45), (1.29, 6.1, 1.95)); 
    for y in np.arange(3.6, 15.4, .62): c.box((0, y, -.45), (1.315, .022, 1.93))
    for z in (1.46, -2.3): c.box((0, 9.4, z), (1.325, 6.13, .06))
    for x in (-.95, -.32, .32, .95): c.box((x, 3.28, -.3), (.03, .03, 1.6))
    c.box((.0, 3.02, .75), (.95, .22, .42)); 
    for z in np.linspace(.42, 1.08, 8): d.box((0, 2.79, z), (.86, .015, .02))
    b.box((0, 1.95, -.6), (1.20, 1.0, 1.65)).box((0, .55, -.55), (1.12, .55, 1.32)); b.box((0, -.95, -.95), (.80, 1.05, 1.05)); b.box((0, 1.65, 1.18), (.98, .62, .22), rotm(.30))
    b.box((0, -.02, .87), (1.16, .30, .035), rotm(-.12))
    Rw = rotm(-.42); w.box((-.53, -.02, .50), (.49, .012, .30), Rw).box((.53, -.02, .50), (.49, .012, .30), Rw)
    for s in (-1, 1):
        w.box((s*1.125, .52, .44), (.012, .36, .27)); w.box((s*1.205, 1.95, .55), (.01, .22, .17)); b.box((s*1.0, -.95, -1.15), (.26, .75, .55))
        r.tube([(s*1.18, 1.05, -1.2), (s*1.18, 1.05, 1.75), (s*1.18, 1.16, 2.02)], .072, 10); r.tube([(s*1.18, 1.05, -.2), (s*1.18, 1.05, .95)], .115, 10)
        r.tube([(s*1.15, .12, .75), (s*1.48, .02, .80), (s*1.48, .02, .10), (s*1.15, .12, .05)], .018, 6); d.box((s*1.48, -.01, .43), (.11, .05, .27))
    for x in np.linspace(-.85, .85, 5): d.box((x, -.20, .94), (.055, .06, .035))
    r.box((0, -2.02, -.9), (.62, .03, .85))
    ob = [b.obj('Cab', M['truck'], bevel=.05), c.obj('Trailer', M['trailer'], bevel=.012), d.obj('TrDark', M['dark'], bevel=.01), w.obj('TrGlass', M['winglass']), r.obj('Chrome', M['steel'], True)]
    ob += [snowcap('ts1', (0, 9.4, 1.5), 1.3, 6.1, I3, M['snow'], .34, 11, .09), snowcap('ts2', (0, 1.95, 1.05), 1.16, .95, I3, M['snow'], .22, 12, .05), snowcap('ts3', (0, .5, .77), 1.08, .52, I3, M['snow'], .16, 13, .05), snowcap('ts4', (0, -.95, .08), .84, 1.05, I3, M['snow'], .30, 14, .05), snowcap('ts5', (0, 1.62, 1.40), .95, .6, rotm(.30), M['snow'], .2, 15, .05)]
    for s in (-1, 1): ob.append(snowcap('tm', (s*1.48, -.01, .70), .11, .06, I3, M['snow'], .07, 16+s, .02))
    group(ob, (11.4, 25.5, lift), radians(-38), radians(-2.), radians(5))

POLES = [((-9.5, -3), 6.6, .05, .10), ((-7.9, 13.5), 5.9, .13, -.05), ((-5.6, 28), 5.6, -.16, .05), ((-3.4, 44), 6.2, .10, .04), ((.2, 62), 6.0, -.12, 0), ((5, 82), 6.4, .15, 0)]
def poles(M):
    rng = np.random.default_rng(9); P = Geo(); W = Geo(); ic = Geo(); att = []
    for i, ((x, y), h, ry, rx) in enumerate(POLES):
        z0 = float(height(x, y)); R = rotm(rx, ry, -.14); at = lambda p: np.array(p)@R.T+(x, y, z0)
        P.tube(at([(0, 0, -1), (0, 0, h*.5), (0, 0, h)]), [.16, .145, .12], 10); a = []
        for zc, L in ((h-.35, 1.25), (h-1.15, .95)):
            P.box(at((0, -.13, zc)), (L, .055, .065), R); P.tube(at([(-.62*L, -.13, zc), (0, -.13, zc-.55)]), .02, 5); P.tube(at([(.62*L, -.13, zc), (0, -.13, zc-.55)]), .02, 5)
            snowcap(f'pc{i}{zc:.1f}', at((0, -.13, zc+.06)), L, .06, R, M['snow'], .09, i, .035)
            for q in (-.9, -.45, .45, .9): ic.tube(at([(q*L, -.13, zc+.06), (q*L, -.13, zc+.20)]), [.035, .045], 7); a.append(at((q*L, -.13, zc+.20)))
            for q in np.linspace(-.97, .97, 26): ic.tube(at([(q*L, -.17, zc-.06), (q*L, -.17, zc-.06-rng.uniform(.04, .30))]), [.017, .001], 5, False)
        if i in (1, 3): P.tube(at([(.33, .02, h-2.3), (.33, .02, h-1.45)]), .20, 14)
        snowcap(f'pt{i}', at((0, 0, h-.01)), .12, .12, R, M['snow'], .14, i, .03); att.append(a)
    for i in range(len(att)-1):
        for j, (a, b) in enumerate(zip(att[i], att[i+1])):
            if (i, j) in ((1, 3), (2, 6), (0, 5)):      # snapped lines hanging off the arm
                t = np.linspace(0, 1, 12)[:, None]; e = a+(1.2*rng.normal(), 2.5, -a[2]+.3); W.tube(a*(1-t)+e*t-np.array([0, 0, .9])*4*t*(1-t)*.4, .02, 5, False); continue
            sag = rng.uniform(.7, 1.5); n = 40; t = np.linspace(0, 1, n)[:, None]; p = a*(1-t)+b*t-np.array([0, 0, sag])*4*t*(1-t); W.tube(p, .021*(1+.25*rng.random(n)), 6, False)
            m = int(np.linalg.norm(b-a)/.22) if i < 3 else 0
            for q in rng.uniform(.01, .99, m): c = a*(1-q)+b*q-np.array([0, 0, sag*4*q*(1-q)]); ic.tube([c, c-(0, 0, .03+.24*rng.random()**2.2)], [.017, .001], 4, False)
    P.obj('Poles', M['pole'], True); W.obj('IceWires', M['rime'], True); ic.obj('Icicles', M['rime'], True)

def arc(cx, cz, rx, rz, a, b, n=12): t = np.radians(np.linspace(a, b, n)); return [(cx+rx*cos(q), cz+rz*sin(q)) for q in t]
GL = {'L': [[(0, 1), (0, 0), (.58, 0)]], 'A': [[(0, 0), (.33, 1), (.66, 0)], [(.13, .34), (.53, .34)]], 'S': [arc(.31, .745, .29, .255, 25, 270)+arc(.31, .25, .31, .25, 90, -155)[1:]],
      'T': [[(0, 1), (.66, 1)], [(.33, 1), (.33, 0)]], 'E': [[(.56, 1), (0, 1), (0, 0), (.56, 0)], [(0, .51), (.47, .51)]], 'X': [[(0, 0), (.64, 1)], [(0, 1), (.64, 0)]], 'I': [[(.05, 0), (.05, 1)]]}
def diner(M, F):
    ob = []; body = Geo(); st = Geo(); red = Geo(); dk = Geo(); W, D = 6.6, 2.7
    prof = [(-D, -2.), (-D, 2.30), (-D*.93, 2.62), (-D*.72, 2.88), (-D*.35, 3.02), (D*.35, 3.02), (D*.72, 2.88), (D*.93, 2.62), (D, 2.30), (D, -2.)]; n = len(prof)
    v = [(-W, a, z) for a, z in prof]+[(W, a, z) for a, z in prof]; f = [(i, i+n, i+n+1, i+1) for i in range(1, n-1)]+[tuple(range(n))[::-1], tuple(range(n, 2*n))]; body.add(v, f)
    yF = -D; z0, z1 = .62, 1.86                                                    # window band
    body.box((0, yF+.05, (z1+2.32)/2), (W, .06, (2.32-z1)/2)); body.box((0, yF+.05, (z0-2)/2), (W, .06, (z0+2)/2)); xs = np.linspace(-W+.35, W-.35, 9)
    for x in xs: body.box((x, yF+.05, (z0+z1)/2), (.10, .07, (z1-z0)/2)); 
    for x in (-W+.13, W-.13): body.box((x, yF+.05, 1), (.14, .062, 1.4))
    for z in np.linspace(-.1, z0-.08, 6): st.box((0, yF-.03, z), (W+.02, .025, .035))
    for z in (z1+.07, 2.30): st.box((0, yF-.04, z), (W+.05, .05, .035))
    red.box((0, yF-.035, 2.10), (W+.01, .02, .125)); dk.box((0, yF-.30, z1+.42), (1.0, .34, .05)); dk.box((3.6, .4, 3.25), (.55, .5, .35)); dk.tube([(-4.7, .3, 2.7), (-4.7, .3, 4.0)], .16, 10); dk.tube([(-4.7, .3, 4.0), (-4.7, .3, 4.12)], [.24, .24], 10)
    # interior: warm back wall, counter, stools, pendants; one window dead
    m, t = newmat('interior'); P = t.n('ShaderNodeTexCoord').outputs['Object']; X, Y, Z = t.sep(P)[:]; n1 = t.noise(P, 1.1, 3)
    pd = t.m('PINGPONG', t.m('ADD', X, .8), .8); s = t.m('MULTIPLY', t.mr(pd, .75, 0, .35, 1.5), t.mr(Z, .4, 1.9, .45, 1.25)); s = t.m('MULTIPLY', s, t.mr(n1, .3, .7, .55, 1.2)); t.out(t.n('ShaderNodeEmission', Color=(1, .47, .15), Strength=t.m('MULTIPLY', s, 1.55)).outputs[0])
    it = Geo(); it.add([(-W+.1, yF+2.2, 0), (W-.1, yF+2.2, 0), (W-.1, yF+2.2, 2.3), (-W+.1, yF+2.2, 2.3)], [(0, 1, 2, 3)]); ob.append(it.obj('Interior', m)); pn = Geo(); fu = Geo()
    fu.box((0, yF+1.7, .45), (W-.6, .22, .50))
    for x in np.arange(-5.2, 5.4, .95): fu.tube([(x, yF+1.1, 0), (x, yF+1.1, .78)], .03, 6); fu.tube([(x, yF+1.1, .78), (x, yF+1.1, .88)], .16, 10)
    for x in (-3.4, 1.9, 4.3): fu.box((x, yF+1.85, 1.12), (.16, .14, .19))
    for x in np.arange(-5.6, 5.7, 1.6): pn.tube([(x, yF+.9, 1.62), (x, yF+.9, 1.70), (x, yF+.9, 1.78)], [.13, .11, .04], 10); fu.tube([(x, yF+.9, 1.76), (x, yF+.9, 2.3)], .012, 4)
    ob += [fu.obj('Fixtures', M['dark']), pn.obj('Pendants', emis('pend', (1, .55, .22), 9), True)]
    m, t = newmat('frostglass'); P = t.n('ShaderNodeTexCoord').outputs['Object']; Z = t.sep(P)[2]; n1 = t.noise(P, 2.6, 6, .7); fr = t.mr(t.m('ADD', t.m('MULTIPLY', t.m('SUBTRACT', 1.35, Z), .75), t.m('MULTIPLY', t.m('SUBTRACT', n1, .5), 1.8)), -.05, .75)
    fe = t.n('ShaderNodeEmission', Color=(1, .50, .20), Strength=.55).outputs[0]; di = t.n('ShaderNodeBsdfDiffuse', Color=(.65, .74, .85)).outputs[0]; ice = t.mix(.6, di, fe); t.out(t.mix(t.m('MULTIPLY', fr, .85), t.n('ShaderNodeBsdfTransparent', Color=(.95, .93, .9)).outputs[0], ice))
    gl = Geo(); 
    for a, b in list(zip(xs[:-1], xs[1:])):
        gl.add([(a, yF+.03, z0), (b, yF+.03, z0), (b, yF+.03, z1), (a, yF+.03, z1)], [(0, 1, 2, 3)])
    ob.append(gl.obj('FrostGlass', m)); bd = Geo()                               # boarded window
    for i, z in enumerate((.80, 1.12, 1.45, 1.74)): bd.box(((xs[6]+xs[7])/2, yF-.03, z), (.86, .02, .13), rotm(0, (-.05, .04, -.02, .07)[i], 0))
    ob += [bd.obj('Boards', M['wood']), body.obj('DinerBody', M['steel'], bevel=.02), st.obj('DinerTrim', M['metal'], bevel=.01), red.obj('DinerBand', M['dred']), dk.obj('DinerDark', M['dark'], bevel=.01)]
    ob += [snowcap('ds', (0, 0, 2.93), W+.05, D*.86, I3, M['snow'], .55, 21, .10), snowcap('ds2', (0, yF-.30, z1+.47), 1.0, .34, I3, M['snow'], .2, 22, .05), snowcap('ds3', (3.6, .4, 3.6), .55, .5, I3, M['snow'], .25, 23, .05)]
    # sign
    sc, gap, H, zs, ys = 1.62, .26, 1.62, 4.05, -1.1; word = 'LAST EXIT'; wd = lambda ch: max(p[0] for s in GL[ch] for p in s)*sc
    tot = sum(.62 if ch == ' ' else wd(ch)+gap+.10 for ch in word)-gap-.10; x = -tot/2; fr = Geo(); core = {}; back = Geo()
    fr.box((0, ys+.30, zs+H/2), (tot/2+.45, .05, H/2+.34)); 
    for q in np.linspace(-tot/2, tot/2, 6): fr.box((q, ys+.45, zs-.5), (.045, .045, 1.6)); fr.tube([(q, ys+.45, zs+.9), (q, ys+1.9, 3.0)], .03, 5)
    rim = Geo()
    for zz in (zs-.34, zs+H+.34): rim.box((0, ys+.26, zz), (tot/2+.47, .10, .035))
    for xx in (-1, 1): rim.box((xx*(tot/2+.46), ys+.26, zs+H/2), (.035, .10, H/2+.36))
    for i, ch in enumerate(word):
        if ch == ' ': x += .62; continue
        g = Geo(); bg = back
        for s in GL[ch]:
            p = np.array([(x+a*sc, ys, zs+b*H) for a, b in s]); q = [p[0]]
            for a, b in zip(p[:-1], p[1:]): k = max(2, int(np.linalg.norm(b-a)/.08)); q += [a+(b-a)*(j/k) for j in range(1, k+1)]
            g.tube(q, .052, 8); bg.tube(np.array(q)+(0, .16, 0), .105, 6)
        core[i] = g; x += wd(ch)+gap+.10
    ob += [fr.obj('SignFrame', M['dark']), rim.obj('SignRim', M['rust']), back.obj('SignChannel', M['dark'])]
    rng = np.random.default_rng(4)
    for i, g in core.items():
        m = emis(f'neon{i}', (1, .016, .012), 7.); e = m.node_tree.nodes['Emission'].inputs['Strength']; ob.append(g.obj(f'Neon{i}', m, True)); ob[-1].visible_diffuse = False
        dead = i == 6                                                             # the X stutters
        fr_ = 0
        while fr_ < F+2:
            v = 7*(1-.05*rng.random()); 
            if dead and rng.random() < .30: v = rng.choice([.8, 2., 5.])
            e.default_value = v; e.keyframe_insert('default_value', frame=fr_); fr_ += int(rng.integers(2, 5)) if dead else int(rng.integers(5, 14))
    ob.append(snowcap('ds4', (0, ys+.28, zs+H+.37), tot/2+.45, .14, I3, M['snow'], .20, 25, .05)); tr = Geo().tube([(-W, yF-.09, 2.42), (W, yF-.09, 2.42)], .022, 6); ob.append(tr.obj('NeonTrim', emis('trim', (1, .05, .03), 4.5), True)); ob[-1].visible_diffuse = False
    ic = Geo(); 
    for q in rng.uniform(-W, W, 150): ic.tube([(q, yF-.08, 2.30), (q, yF-.08, 2.27-.55*rng.random()**2.5)], [.028, .002], 5, False)
    ob.append(ic.obj('DinerIcicles', M['rime'], True)); L = []
    def area(nm, loc, sx, sy, c, p, rx): l = bpy.data.lights.new(nm, 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.color = c; l.energy = p; o = bpy.data.objects.new(nm, l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (rx, 0, 0); o.visible_glossy = False; o.visible_camera = False; L.append(o); return o
    area('NeonSpill', (0, ys-.25, zs+.7), tot, 1.4, (1, .05, .03), 1500, radians(62)); area('WindowSpill', (-.6, yF-.12, 1.25), 11, 1.1, (1, .50, .18), 420, radians(70))
    group(ob+L, (DINER[0], DINER[1], .02), radians(-7), 0, radians(-.8))

def city(M):
    rng = np.random.default_rng(21); m, t = newmat('city'); P = t.pos(); X, Y, Z = t.sep(P)[:]
    win = t.m('MULTIPLY', t.m('GREATER_THAN', t.m('FRACT', t.m('MULTIPLY', X, .42)), .45), t.m('GREATER_THAN', t.m('FRACT', t.m('MULTIPLY', Z, .30)), .5)); c = t.col(t.m('MULTIPLY', win, t.mr(t.noise(P, .12, 3), .4, .6)), (.030, .036, .046), (.008, .010, .014)); t.out(t.n('ShaderNodeBsdfDiffuse', Color=c).outputs[0])
    for li, (y0, dy, wmin, wmax, h0, h1, X0, step) in enumerate([(98, 9, 7, 13, 9, 23, 62, 11), (150, 14, 9, 17, 20, 42, 95, 14.5), (225, 20, 12, 24, 32, 72, 140, 19)]):
        g = Geo(); x = -X0
        while x < X0:
            w = rng.uniform(wmin, wmax)/2; y = y0+rng.uniform(-dy, dy); h = h0+(h1-h0)*rng.random()**1.7
            if rng.random() < .13: x += step*.8; continue
            tilt = rotm(0, rng.normal(0, .012) if rng.random() > .12 else rng.choice([-.10, .12]), rng.uniform(-.5, .5)); base = np.array([x, y, -3.])
            def bx(c, hh): g.box(base+tilt@np.array(c, float), hh, tilt)
            bx((0, 0, h/2), (w, w*.8, h/2)); kind = rng.integers(0, 5)
            if kind == 0:                                                       # stepped crown + mast
                bx((0, 0, h+h*.07), (w*.66, w*.55, h*.07)); bx((0, 0, h*1.18), (w*.36, w*.3, h*.05)); bx((0, 0, h*1.33), (.18+li*.12, .18, h*.13))
            elif kind == 1:                                                     # torn-open top: jagged slabs and rebar
                for q in np.linspace(-.9, .9, 8): hh = rng.random()**1.6*h*.17; bx((q*w, rng.uniform(-.4, .4)*w, h+hh/2), (w*.12, w*.25, hh/2+.1))
                for q in rng.uniform(-.9, .9, 7): bx((q*w, 0, h+h*.07), (.10+li*.06, .1, h*rng.uniform(.03, .13)))
            elif kind == 2:                                                     # roof tank and antennas
                bx((-w*.35, 0, h+1.4), (w*.22, w*.22, 1.5)); bx((w*.4, 0, h+2.6), (.13+li*.1, .13, 2.8)); bx((w*.55, 0, h+1.8), (.12+li*.1, .13, 2.))
            elif kind == 3: bx((w*.5, 0, h+h*.05), (w*.5, w*.75, h*.05)); bx((w*.8, 0, h*1.15), (.12+li*.1, .1, h*.07))
            else: 
                bx((0, 0, h+.5), (w*1.02, w*.8, .4))
            x += step*rng.uniform(.75, 1.35)
        if li == 1:                                                             # a dead tower crane
            for a, b in (((-17, 0, 24), (.55, .55, 26)), ((-7, 0, 48), (18, .45, .5)), ((-17, 0, 52), (.4, .4, 4.5)), ((-26.5, 0, 46.6), (1.8, 1., 1.6))): g.box(np.array(a)+(0, y0-14, 0), b)
        g.obj(f'City{li}', m)

# ---------- fog ----------
GLOWX = .055
SKY = [(0., (.335, .425, .535)), (.05, (.315, .405, .515)), (.12, (.250, .335, .450)), (.22, (.165, .235, .350)), (.36, (.090, .140, .240)), (.75, (.030, .055, .115))]
def sky_ramp(t, el):
    n = t.n('ShaderNodeValToRGB', Fac=el); r = n.color_ramp; r.elements[0].color = (*SKY[0][1], 1); r.elements[1].position, r.elements[1].color = SKY[-1][0], (*SKY[-1][1], 1)
    for p, c in SKY[1:-1]: e = r.elements.new(p); e.color = (*c, 1)
    return n.outputs[0]
def fog_groups():
    g = bpy.data.node_groups.new('FogColor', 'ShaderNodeTree'); g.interface.new_socket('Color', in_out='OUTPUT', socket_type='NodeSocketColor'); g.interface.new_socket('Distance', in_out='OUTPUT', socket_type='NodeSocketFloat'); t = T(g)
    d = t.n('ShaderNodeCameraData').outputs['View Distance']; geo = t.n('ShaderNodeNewGeometry'); P, I = geo.outputs['Position'], geo.outputs['Incoming']
    rp = t.n('ShaderNodeValToRGB', Fac=t.m('DIVIDE', d, 240.)); r = rp.color_ramp; r.elements[0].color = (.040, .066, .120, 1); r.elements[0].position = 0; r.elements[1].color = (.300, .400, .520, 1); r.elements[1].position = 1
    for p, c in ((.10, (.066, .105, .178)), (.20, (.110, .168, .262)), (.42, (.185, .266, .378)), (.68, (.250, .342, .460))): e = r.elements.new(p); e.color = (*c, 1)
    x, y, z = t.sep(I)[:]; ax = t.m('ADD', x, GLOWX); g1 = t.m('EXPONENT', t.m('MULTIPLY', -1., t.m('ADD', t.m('POWER', t.m('DIVIDE', t.m('ABSOLUTE', ax), .30), 2.), t.m('POWER', t.m('DIVIDE', t.m('ABSOLUTE', z), .15), 2.))))
    c = t.col(t.mr(d, 40, 210), rp.outputs[0], sky_ramp(t, t.m('ABSOLUTE', z))); c = t.col(t.m('MULTIPLY', g1, t.mr(d, 25, 200, .06, 1.)), c, (.62, .66, .66))
    def halo(c, ctr, rad, col, k):
        q = t.vm('LENGTH', t.vm('DIVIDE', t.vm('SUBTRACT', P, ctr), rad)); return t.col(t.m('MULTIPLY', t.m('EXPONENT', t.m('MULTIPLY', -1., t.m('POWER', q, 1.5))), k), c, col, 'ADD')
    c = halo(c, (DINER[0]+.1, DINER[1]-1.5, 4.8), (6.4, 9., 2.4), (1, .03, .022), .26); c = halo(c, (DINER[0]-.4, DINER[1]-3., 1.2), (6.5, 5., 1.3), (1, .45, .16), .24)
    o = g.nodes.new('NodeGroupOutput'); g.links.new(c, o.inputs[0]); g.links.new(d, o.inputs[1])
    h = bpy.data.node_groups.new('AerialFog', 'ShaderNodeTree'); h.interface.new_socket('Shader', in_out='INPUT', socket_type='NodeSocketShader'); h.interface.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader'); t = T(h)
    fc = h.nodes.new('ShaderNodeGroup'); fc.node_tree = g; z = t.sep(t.pos())[2]; dens = t.m('MULTIPLY', .0125, t.mr(z, 0, 14, 1.25, .85)); f = t.m('SUBTRACT', 1., t.m('EXPONENT', t.m('MULTIPLY', t.m('MULTIPLY', -1., t.m('MAXIMUM', t.m('SUBTRACT', fc.outputs[1], 5.), 0.)), dens)))
    i = h.nodes.new('NodeGroupInput'); o = h.nodes.new('NodeGroupOutput'); e = t.n('ShaderNodeEmission', Color=fc.outputs[0], Strength=1.); h.links.new(t.mix(f, i.outputs[0], e.outputs[0]), o.inputs[0]); return g, h
def fogify(h, skip=()):
    for m in bpy.data.materials:
        if not m.node_tree or m.name.split('.')[0] in skip or m.name.startswith('fog'): continue
        t = m.node_tree; o = next((n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if o and o.inputs[0].links: s = o.inputs[0].links[0].from_socket; g = t.nodes.new('ShaderNodeGroup'); g.node_tree = h; t.links.new(s, g.inputs[0]); t.links.new(g.outputs[0], o.inputs[0])
# name, y, height above ground, sim, metres per tile, opacity, drift m/s, bottom fade, veil, follow, phase
BANKS = [('fogA', 3.6, 1.1, 1, 7.0, .50, .55, .45, .0, True, .13), ('fogB', 15.5, 3.0, 2, 15., .75, .85, .7, .0, False, .55), ('fogC', 25.5, 5.2, 1, 23., .80, -.45, .9, .03, False, .31), ('fogD', 34.5, 2.6, 2, 17., .62, 1.05, .7, .0, False, .80),
         ('fogE', 50., 13., 1, 46., .84, .60, 1.6, .06, False, .66), ('fogF', 84., 20., 2, 74., .74, -.80, 2.5, .08, False, .20), ('fogG', 128., 33., 1, 118., .66, 1.4, 4., .10, False, .45), ('fogH', 190., 47., 2, 170., .60, -1.6, 6., .10, False, .05)]
def fog(cache, F, g, vmul=1.):
    imgs = {}
    for name, y0, H, sim, tile, op, spd, fade, veil, follow, ph in BANKS:
        for sub in range(2):                                                    # two sheets per bank -> parallax inside the bank
            ys = y0+sub*(.9 if follow else y0*.055+.6); hw = max(9, .75*(ys+7)); n = 160; nz = 26; top = H*(1.0 if sub == 0 else 1.25); xs = np.linspace(-hw, hw, n); u = np.linspace(0, 1, nz)
            z0 = height(xs, np.full(n, ys), False) if not follow else np.full(n, .06); X, U = np.meshgrid(xs, u, indexing='ij'); hh = np.asarray(z0)[:, None]; Z = hh-.05+U*(top*1.0); Yb = ys+.05*tile*np.sin(X/tile*5+sub*2)
            if follow: Yb = np.full_like(X, ys)
            nm = f'{name}{sub}'; m, t = newmat(nm); o = mesh(nm, np.stack([X, Yb, Z], -1).reshape(-1, 3), quads(n, nz).reshape(-1, 4), m); at = o.data.attributes.new('fuv', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', np.stack([X/tile, U, Z-hh], -1).astype(np.float32).ravel())
            uv = t.n('ShaderNodeAttribute', {'attribute_name': 'fuv'}).outputs['Vector']; a = t.sep(uv)
            def tex(sm, scx, scy, spd_, off, yoff, name):
                mp = t.n('ShaderNodeMapping', Vector=uv, Scale=(scx, scy, 0)); L = mp.inputs['Location']
                for fr in (0, F): L.default_value = (off-spd_/tile*scx*fr/24, yoff, 0); L.keyframe_insert('default_value', frame=fr)
                k = (sm, name)
                if k not in imgs: im = bpy.data.images.load(f'{cache}/fog{sm}/f0001.png', check_existing=False); im.source = 'SEQUENCE'; im.colorspace_settings.name = 'Non-Color'; imgs[k] = im
                nd = t.n('ShaderNodeTexImage', {'image': imgs[k], 'interpolation': 'Linear', 'extension': 'REPEAT'}, Vector=mp.outputs[0]); iu = nd.image_user; iu.frame_duration = 360; iu.frame_start = 1; iu.use_auto_refresh = True; iu.use_cyclic = True; c = t.n('ShaderNodeSeparateColor', Color=nd.outputs[0]).outputs; return c[0], c[1]
            hot = (2.9, 2.75, 2.5) if y0 < 40 else (1.75, 1.70, 1.62)      # near banks sit in dark air, so their crests need more lift
            f1, li = tex(sim, 1., .86, spd*(1+.35*sub), ph+.37*sub, .05, 'a'); f2, _ = tex(3-sim, -1.7, .55, spd*1.6, ph*2+.2, .25, 'a')
            den = t.m('MULTIPLY', t.mr(f1, .10, .50), t.mr(f2, .05, .70, .45, 1.)); lo = t.m('MULTIPLY', t.mr(a[2], 0., fade), t.mr(a[1], .80, 1., 1., 0.))
            pv = ss(-.45, .35, fbm(X/tile*2.3+ph*30+sub*7, U*.6, 2., 2)); ap = o.data.attributes.new('patch', 'FLOAT', 'POINT'); ap.data.foreach_set('value', (.38+.62*pv).astype(np.float32).ravel()); patch = t.n('ShaderNodeAttribute', {'attribute_name': 'patch'}).outputs['Fac']; al = t.m('MULTIPLY', t.m('MULTIPLY', den, lo), t.m('MULTIPLY', patch, op*vmul*(1 if sub == 0 else .75)))
            al = t.m('MAXIMUM', al, t.m('MULTIPLY', lo, veil)); fc = m.node_tree.nodes.new('ShaderNodeGroup'); fc.node_tree = g
            lit = t.col(1., fc.outputs[0], t.col(t.mr(li, .02, .85), (.70, .76, .86), hot), 'MULTIPLY'); t.out(t.mix(al, t.n('ShaderNodeBsdfTransparent').outputs[0], t.n('ShaderNodeEmission', Color=lit).outputs[0]))
            for at_ in ('visible_shadow', 'visible_diffuse'): setattr(o, at_, False)
            if follow:
                for fr in (0, F): o.location.y = FPS_V*fr; o.keyframe_insert('location', index=1, frame=fr)

def world():
    w = bpy.data.worlds.new('Dusk'); bpy.context.scene.world = w
    try: w.use_nodes = True
    except Exception: pass
    w.node_tree.nodes.clear(); t = T(w.node_tree); d = t.n('ShaderNodeTexCoord').outputs['Generated']; x, y, z = t.sep(d)[:]; el = t.m('ABSOLUTE', z)
    cl = t.noise(t.vm('MULTIPLY', d, (2.2, 2.2, 9.)), 1.6, 6, .6, .5); c = t.col(t.mr(cl, .38, .68, 0., .35), sky_ramp(t, el), (1.45, 1.38, 1.3), 'MULTIPLY')
    g = t.m('EXPONENT', t.m('MULTIPLY', -1., t.m('ADD', t.m('POWER', t.m('DIVIDE', t.m('ABSOLUTE', t.m('SUBTRACT', x, GLOWX)), .30), 2.), t.m('POWER', t.m('DIVIDE', el, .15), 2.)))); c = t.col(t.m('MULTIPLY', g, t.mr(y, 0, .3)), c, (.62, .66, .66))
    o = t.n('ShaderNodeOutputWorld'); w.node_tree.links.new(t.n('ShaderNodeBackground', Color=c, Strength=1.).outputs[0], o.inputs[0])

def flakes(F, cam):
    """Three sizes. Small: world space, deep. Medium: around the man. Large: 0.4-1.1 m off the lens, thrown out of focus by the real aperture."""
    rng = np.random.default_rng(8); T_ = F/24; ico = np.array([(0, 0, 1), (.9, 0, .1), (0, .9, 0), (-.9, 0, -.1), (0, -.9, .1), (0, 0, -.8)]); fc = np.array([(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)])
    spec = [('S', 12000, (.0065, .0125), (-30, 14), (-3, 30), (-1, 15), (1.15, -.15, -.62), 0, (.62, .73, .88), .9), ('M', 4200, (.0045, .0085), (-22, 4), (1.4, 6.5), (-1.2, 11), (1.05, 0, -.55), 1, (.62, .73, .88), .85), ('L', 2600, (.0035, .0070), (-15, 1.2), (.38, 1.15), (-.7, 9.), (.72, 0, -.42), 1, (.70, .80, .95), .60)]
    for nm, n, (r0, r1), xr, yr, zr, v, follow, col, al in spec:
        m, t = newmat('flake'+nm); t.out(t.mix(al, t.n('ShaderNodeBsdfTransparent').outputs[0], t.mix(.55, t.n('ShaderNodeBsdfDiffuse', Color=(.85, .9, .95)).outputs[0], t.n('ShaderNodeEmission', Color=col).outputs[0])))
        for g in range(4):
            k = n//4; c = np.stack([rng.uniform(*xr, k), rng.uniform(*yr, k), rng.uniform(*zr, k)], -1); r = rng.uniform(r0, r1, k)[:, None, None]*rng.uniform(.6, 1.2, (k, 1, 3))
            V = (c[:, None]+ico[None]*r).reshape(-1, 3); Fc = (fc[None]+np.arange(k)[:, None, None]*6).reshape(-1, 3); o = mesh(f'Flakes{nm}{g}', V, Fc, m); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
            s = 1+.35*(g-1.5)/1.5; vv = np.array(v)*(s, 1, .7+.2*g); ph = rng.uniform(0, 6)
            for f in range(0, F+7, 6):
                tm = f/24; p = vv*tm+np.array([.10*sin(tm*1.1+ph), .04*sin(tm*.8+ph), .07*sin(tm*1.5+ph*2)]); 
                if follow: p = p+(0, -5+FPS_V*f, 0)
                o.location = p; o.keyframe_insert('location', frame=f)
