"""The last man: SDF-sculpted parka, pack, boots, settled snow; IK walk; simulated scarf; lantern."""
import numpy as np, bpy, os, struct
from math import sin, cos, pi
from mathutils import Matrix, Vector, Quaternion
from scipy.ndimage import map_coordinates, gaussian_filter
from scipy.spatial import cKDTree
from lib import *

# expensive steps (sculpt, cloth sim) are memoised in cache/memo, keyed on the source that feeds them
import hashlib, pickle, inspect
def memo(key, fn):
    h = hashlib.md5(key.encode()).hexdigest()[:16]; d = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cache', 'memo'); os.makedirs(d, exist_ok=True); p = f'{d}/{h}.pkl'
    if os.path.exists(p): return pickle.load(open(p, 'rb'))
    r = fn(); pickle.dump(r, open(p, 'wb')); return r
_SRC = open(os.path.abspath(__file__)).read(); SCULPT = _SRC[_SRC.index('SH = {'):_SRC.index('BONES = [')]; WALK = _SRC[_SRC.index('# ---------- walk'):_SRC.index('def build_arm')]

# rest-pose joints (man's left = -x, faces +y)
SH = {-1: (-.235, 0, 1.445), 1: (.235, 0, 1.445)}
EL = {-1: (-.375, -.03, 1.17), 1: (.335, -.06, 1.16)}
WR = {-1: (-.435, .10, .945), 1: (.355, .05, .925)}
HIP, KNEE, ANK = .90, .50, .12
LX = .115
def ridge(n, p=2.): return np.clip(1-abs(n)*1.9, 0, 1)**p

def d_torso(P):
    x, y, z = P; zk = [.60, .72, .90, 1.08, 1.28, 1.42, 1.52, 1.60, 1.70]
    rx = np.interp(z, zk, [.345, .335, .315, .285, .305, .285, .20, .135, .10]); ry = np.interp(z, zk, [.27, .26, .235, .205, .215, .20, .165, .13, .1])
    cy = np.interp(z, zk, [0, 0, 0, 0, .01, .01, .01, .02, .02])
    d = (np.sqrt((x/rx)**2+((y-cy)/ry)**2)-1)*np.minimum(rx, ry)
    return np.maximum(d, z-1.68)
def d_arm(P, s):
    a = capsule(P, SH[s], EL[s], .108, .092); b = capsule(P, EL[s], WR[s], .090, .078); return smin(a, b, .05)
def d_hood(P):
    d = ellipsoid(P, (0, .015, 1.715), (.158, .185, .19)); return smin(d, ellipsoid(P, (0, -.07, 1.60), (.15, .13, .10)), .07)
def d_parka(P):
    x, y, z = P
    d = smin(d_torso(P), capsule(P, (-.21, 0, 1.45), (.21, 0, 1.45), .115), .08)
    arms = np.minimum(d_arm(P, -1), d_arm(P, 1)); d = smin(d, arms, .045); d = smin(d, d_hood(P), .035)
    # folds: tight compression rolls on the sleeves, long drags on the body, cinched waist
    wx, wy, wz = [.5*noise3(x*4+q, y*4, z*4+q) for q in (0, 9, 17)]
    am = ss(.03, -.03, arms)
    f1 = ridge(noise3(x*3.2+wx, y*3.2+wy, z*13+2.2*x+wz*2), 2.4); f2 = ridge(noise3(x*9+wx*1.5, y*7+wy, z*3.2+wz), 2.4)
    f3 = ridge(noise3(x*6+5+z*5, y*6, z*9-x*4+wz), 2)
    elb = np.exp(-((z-1.16)/.10)**2)
    d = d-am*(.017*f1*(.6+elb)+.006*f3)-(1-am)*(.017*f2*ss(1.25, .8, z)+.010*f3)
    d = d+.012*np.exp(-((z-1.075)/.013)**2)*(1-am)-.006*np.exp(-((z-1.045)/.02)**2)*(1-am)
    d = d+.005*np.exp(-(x/.006)**2)*(z > 1.62)                                            # hood seam
    hem = .705+.012*np.sin(7*np.arctan2(y, x)+1)+.02*noise3(x*5, y*5, 3.)
    d = np.maximum(d, hem-z); d = np.maximum(d, -np.maximum(d_torso(P)+.028, z-.86))      # hollow skirt
    for s in (-1, 1):                                                                    # sleeve ends
        w, e = np.array(WR[s]), np.array(EL[s]); n = (w-e)/np.linalg.norm(w-e); t = sum((P[i]-w[i])*n[i] for i in range(3))
        near = capsule(P, e, w+n*.12, .13) < 0; d = np.where(near, np.maximum(d, t-.015), d)
    return d
PC = (0, -.335, 1.200)
def d_pack0(P):
    x, y, z = P; q = 1+.10*np.cos((z-1.2)*5)
    d = rbox((x/q, y, z), PC, (.205, .115, .285), .075)-.012*np.cos(x*7.5)*(y < -.33)
    d = smin(d, rbox(P, (0, -.462, 1.10), (.135, .045, .115), .035), .014)
    for s in (-1, 1): d = smin(d, rbox(P, (s*.232, -.33, 1.08), (.045, .075, .12), .035), .012)
    d = d-.012*ridge(noise3(x*5+z*3, y*5, z*8+x*2), 2)-.006*noise3(x*11, y*11, z*11)-.010*ridge(noise3(x*10, y*8, z*3+4), 3)*ss(1.2, 1.0, z)
    return d
def d_pack(P):
    d = d_pack0(P); x, y, z = P; edge = 1.335+.02*np.cos(x*9)+.012*noise3(x*9, y*4, 1.)
    flap = np.maximum(d-.017, edge-z); flap = np.maximum(flap, -.44-y-9*(z < 0))
    for zz in (1.215, .985): d = d+.004*np.exp(-((z-zz)/.004)**2)
    return smin(d, flap, .006)
def d_straps(P):
    d = d_pack(P); x, y, z = P
    a = np.maximum(d-.0095, abs(abs(x)-.092)-.0155); a = np.maximum(a, y+.36)
    p = np.maximum(d_parka(P)-.014, abs(abs(x)-.165)-.028); p = np.maximum(p, 1.12-z); p = np.maximum(p, .06-y-.22)
    r = np.maximum(d_roll(P)-.009, abs(abs(x)-.15)-.016)
    return np.minimum(np.minimum(a, p), r)
def d_roll(P):
    x, y, z = P; r = np.sqrt((y+.335)**2+(z-.875)**2)
    d = np.maximum(r-.082-.006*noise3(x*9, y*12, z*12), abs(x)-.30); th = np.arctan2(z-.875, y+.335)
    d = d+.007*(np.cos((r/.018-th/(2*pi))*2*pi) > .55)*(abs(x) > .288); return d+.008*np.exp(-((abs(x)-.15)/.03)**2)
def d_leg(P, s):
    x, y, z = P; d = smin(capsule(P, (s*.105, 0, HIP), (s*LX, .0, KNEE), .115, .098), capsule(P, (s*LX, 0, KNEE), (s*LX, 0, .16), .096, .086), .05)
    return d-.013*ridge(noise3(x*4+s, y*4, z*12+3*x), 2.2)-.009*ridge(noise3(x*7, y*7+s, z*5), 2)
def d_boot(P, s):
    d = capsule(P, (s*LX, -.01, .10), (s*LX, -.015, .33), .078, .092); x, y, z = P
    d = smin(d, rbox(P, (s*LX, .065, .055), (.058, .165, .055), .045), .04)
    for q in (.17, .22, .27): d = d+.004*np.exp(-((z-q)/.007)**2)
    d = smin(d, capsule(P, (s*LX, -.015, .335), (s*LX, -.015, .35), .101), .01)
    return np.minimum(d, rbox(P, (s*LX, .06, .012), (.066, .178, .016), .01))
def d_mitt(P, s):
    w, e = np.array(WR[s]), np.array(EL[s]); n = (w-e)/np.linalg.norm(w-e); c = w+n*.065
    d = smin(ellipsoid(P, c, (.045, .058, .068)), capsule(P, w-n*.03, w+n*.02, .052, .048), .03)
    return smin(d, capsule(P, c+(0, .03, .03), c+(-s*.02, .06, -.02), .02), .02)
def d_wrap(P):
    x, y, z = P; th = np.arctan2(y-.0, x); rr = np.sqrt((x/1.12)**2+(y/1.02)**2); d = 9
    for i, (z0, r0, a) in enumerate([(1.555, .185, .056), (1.625, .172, .052), (1.590, .206, .046)]):
        zc = z0+.018*np.sin(th+i*2.1)+.02*np.sin(th-1.2); rt = np.sqrt((rr-r0)**2+((z-zc)*.95)**2)
        d = smin(d, rt-a-.008*ridge(noise3(th*2+i*5, rr*22, z*16+th*1.5), 1.5), .008)
    return smin(d, ellipsoid(P, (.115, -.155, 1.56), (.055, .045, .05)), .015)

BONES = ['hips', 'hem', 'chest', 'head', 'armU-1', 'armL-1', 'armU1', 'armL1', 'leg-1', 'shin-1', 'foot-1', 'leg1', 'shin1', 'foot1', 'lantern']
def w_body(V):
    P = V.T; z = P[2]; W = {}
    head = ss(1.60, 1.68, z); hem = ss(1.0, .72, z); hips = ss(1.22, .98, z)*(1-hem); W['head'] = head; W['hem'] = hem; W['hips'] = hips; W['chest'] = np.clip(1-head-hem-hips, 0, 1)
    dt = np.minimum(d_torso(P), d_hood(P))
    for s in (-1, 1):
        a = ss(-.045, .055, dt-d_arm(P, s))*(P[0]*s > .05)*ss(1.56, 1.46, z); e, w, h = map(np.array, (EL[s], WR[s], SH[s]))
        n = (w-h)/np.linalg.norm(w-h); t = (V-e)@n; lo = ss(-.07, .07, t)
        for k in ('head', 'hem', 'hips', 'chest'): W[k] = W[k]*(1-a)
        W[f'armU{s}'] = a*(1-lo); W[f'armL{s}'] = a*lo
    return W
def rigid(b): return lambda V: {b: np.ones(len(V))}
def w_leg(s):
    def f(V): z = V[:, 2]; k = ss(KNEE+.09, KNEE-.09, z); return {f'leg{s}': 1-k, f'shin{s}': k}
    return f
def w_boot(s):
    def f(V): k = ss(.20, .10, V[:, 2]); return {f'shin{s}': 1-k, f'foot{s}': k}
    return f

def cloth_mat(name, c1, c2, weave=900., rough=.9, snow=.6, sheen=.3, bump=.25, wear=.5):
    m, t = newmat(name); tc = t.n('ShaderNodeTexCoord').outputs['Generated']; g = t.n('ShaderNodeNewGeometry')
    ob = t.n('ShaderNodeAttribute', {'attribute_name': 'rest'}).outputs['Vector']
    n1 = t.noise(ob, 7, 5, .6); n2 = t.noise(ob, 60, 4, .65); f = t.noise(ob, weave*.35, 2)
    c = t.col(t.mr(n1, .35, .7), c1, c2); c = t.col(t.m('MULTIPLY', t.mr(n2, .52, .72), wear), c, tuple(min(1, x*2.1+.03) for x in c1))
    pt = t.mr(g.outputs['Pointiness'], .47, .56); c = t.col(pt, t.col(1., c, (.45, .45, .5), 'MULTIPLY'), c)
    nz = t.sep(t.n('ShaderNodeNewGeometry').outputs['Normal'])[2]
    amt = t.m('ADD', nz, t.m('MULTIPLY', t.m('SUBTRACT', n2, .5), 1.7)); amt = t.m('ADD', amt, t.m('MULTIPLY', t.m('SUBTRACT', n1, .5), .9))
    sn = t.m('MULTIPLY', t.mr(amt, .85-snow*.8, 1.50-snow*.8), .9); fr = t.m('MULTIPLY', t.mr(f, .5, .75), .16*snow); sn = t.m('MAXIMUM', sn, fr)
    c = t.col(sn, c, (.74, .81, .9)); h = t.m('ADD', t.m('MULTIPLY', f, .35), t.m('MULTIPLY', n2, .9))
    b = t.n('ShaderNodeBump', Strength=bump, Distance=.006, Height=h).outputs[0]
    p = t.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=rough, Normal=b, Sheen_Weight=sheen, Sheen_Roughness=.4); t.out(p.outputs[0]); return m

def build_meshes(M, arm):
    objs = {}
    def part(name, fn, lo, hi, s, mat, wf):
        v, f = memo(SCULPT+name+repr((lo, hi, s)), lambda: surf(fn(grid(lo, hi, s)), lo, s)); f = np.array(f); o = mesh(name, v, f, mat); at = o.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', v.astype(np.float32).ravel())
        bind(o, wf(v)); objs[name] = (v, wf(v))
    def bind(o, W):
        T_ = sum(W.values())+1e-9
        for b, w in W.items():
            w = w/T_; q = np.round(w*50)/50; g = o.vertex_groups.new(name=b)
            for u in np.unique(q):
                if u > 0: g.add(np.nonzero(q == u)[0].tolist(), float(u), 'REPLACE')
        m = o.modifiers.new('arm', 'ARMATURE'); m.object = arm; m.use_deform_preserve_volume = True; o.parent = arm
    parka = cloth_mat('parka', (.105, .118, .085), (.165, .160, .110), snow=.72, bump=.45)
    canvas = cloth_mat('canvas', (.30, .215, .115), (.17, .125, .075), 700, snow=.66, bump=.6, wear=.8)
    leather = cloth_mat('leather', (.040, .022, .013), (.022, .014, .010), 300, .55, .35, 0); wool = cloth_mat('wool', (.17, .19, .23), (.11, .125, .16), 500, snow=.6)
    trous = cloth_mat('trousers', (.055, .062, .078), (.085, .090, .100), snow=.45); boot = cloth_mat('boot', (.028, .019, .014), (.015, .012, .010), 200, .5, .55, 0)
    red = cloth_mat('scarfwrap', (.78, .022, .016), (.55, .014, .012), 420, snow=.42, bump=.9)
    lo, hi, s = (-.62, -.42, .60), (.60, .40, 2.02), .0068
    part('Parka', d_parka, lo, hi, s, parka, w_body)
    L2, H2 = (-.34, -.56, .74), (.34, -.12, 1.62)
    part('Pack', d_pack, L2, H2, .0052, canvas, rigid('chest')); part('Bedroll', d_roll, L2, H2, .0055, wool, rigid('chest'))
    part('Straps', d_straps, (-.34, -.58, .74), (.34, .25, 1.70), .0052, leather, rigid('chest'))
    part('ScarfWrap', d_wrap, (-.30, -.30, 1.44), (.30, .30, 1.72), .005, red, rigid('chest'))
    for sd in (-1, 1):
        part(f'Leg{sd}', lambda P: d_leg(P, sd), (sd*LX-.17, -.17, .12), (sd*LX+.17, .17, 1.05), .007, trous, w_leg(sd))
        part(f'Boot{sd}', lambda P: d_boot(P, sd), (sd*LX-.13, -.16, -.01), (sd*LX+.13, .27, .48), .0055, boot, w_boot(sd))
        w = np.array(WR[sd]); part(f'Mitt{sd}', lambda P: d_mitt(P, sd), tuple(w-.16), tuple(w+.16), .005, leather, rigid(f'armL{sd}'))
    # settled snow = the figure itself lifted by h(x,y): only up-facing ledges, shoulders and folds emerge
    lo, hi, s = (-.62, -.60, .72), (.60, .40, 2.06), .0075
    def settle():
        P = grid(lo, hi, s)
        d = np.minimum(np.minimum(d_parka(P), d_pack(P)), np.minimum(d_roll(P), d_wrap(P)+.012)); x, y, z = P
        patch = fbm(x[..., 0]*6, y[..., 0]*6, 2., 3); fine = fbm(x[..., 0]*28, y[..., 0]*28, 5., 2)
        X_, Y_ = x[..., 0], y[..., 0]; cap = .020*np.exp(-((X_/.15)**2+((Y_-.02)/.17)**2)**2)+.014*np.exp(-((abs(X_)-.24)/.09)**4-(Y_/.12)**4)+.012*np.exp(-(X_/.2)**6-((Y_+.33)/.1)**4)   # hood, shoulders, pack lid load up
        h = np.clip(.020-.014*ss(.29, .36, abs(X_))+cap+.020*patch+.006*fine, 0, .055)
        I = np.indices(d.shape).astype(np.float32); I[2] -= (h/s)[..., None]
        ds = map_coordinates(d, I, order=1, mode='nearest'); ds = gaussian_filter(ds, 1.1)+.0115
        return surf(ds, lo, s)
    v, f = memo(SCULPT+inspect.getsource(build_meshes).split('def settle')[1][:900], settle); f = np.array(f); o = mesh('BodySnow', v, f, M['snowman']); W = {}
    at = o.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', v.astype(np.float32).ravel())
    src = [objs[k] for k in ('Parka', 'Pack', 'Bedroll', 'ScarfWrap')]; allv = np.concatenate([a for a, _ in src]); idx = cKDTree(allv).query(v)[1]
    for b in BONES: 
        a = np.concatenate([w.get(b, np.zeros(len(q))) for q, w in src])
        if a.any(): W[b] = a[idx]
    bind(o, W)
    # fur ruff: thousands of slivers, catches the backlight around the hood
    rng = np.random.default_rng(3); n = 9000; th = rng.uniform(0, 2*pi, n); r = rng.normal(1, .06, n)
    c = np.stack([.150*np.cos(th)*r, .115+rng.normal(0, .016, n), 1.715+.185*np.sin(th)*r], -1)
    d0 = np.stack([np.cos(th), rng.normal(-.15, .5, n), np.sin(th)], -1)+rng.normal(0, .38, (n, 3)); d0 /= np.linalg.norm(d0, axis=1)[:, None]
    L = rng.uniform(.025, .065, n)[:, None]; sd = np.cross(d0, rng.normal(size=(n, 3))); sd /= np.linalg.norm(sd, axis=1)[:, None]; bend = np.array([.4, 0, -.25])*L*.5
    V = np.stack([c-sd*.0011, c+sd*.0011, c+d0*L*.55+sd*.0008+bend*.3, c+d0*L*.55-sd*.0008+bend*.3, c+d0*L+bend], 1).reshape(-1, 3); b = np.arange(n)[:, None]*5
    F = [tuple(q) for q in (b+[0, 1, 2, 3]).tolist()]+[tuple(q) for q in (b+[3, 2, 4]).tolist()]
    m, t = newmat('fur'); p = t.n('ShaderNodeBsdfDiffuse', Color=(.30, .25, .20)); q = t.n('ShaderNodeBsdfTranslucent', Color=(.45, .40, .36)); t.out(t.mix(.5, p.outputs[0], q.outputs[0]))
    bind(mesh('FurRuff', V, F, m), {'head': np.ones(len(V))})
    # ice axe on the pack, brass buckles
    ax = Geo().tube([(-.262, -.40, .80), (-.275, -.385, 1.52)], .012); ax2 = Geo().tube([(-.16, -.40, 1.50), (-.22, -.392, 1.53), (-.275, -.385, 1.535), (-.34, -.38, 1.52), (-.37, -.378, 1.50)], [.004, .011, .015, .012, .009])
    bk = Geo()
    for sx in (-.092, .092):
        for a, bb in (((sx, -.478, 1.30), (.024, .004, .016)), ((sx, -.445, .955), (.022, .004, .015))): bk.box(a, bb)
    for g, nm, mt in ((ax, 'AxeShaft', M['wood']), (ax2, 'AxeHead', M['metal']), (bk, 'Buckles', M['brass'])): o = g.obj(nm, mt, nm != 'Buckles', .002 if nm == 'Buckles' else 0); bind(o, {'chest': np.ones(len(o.data.vertices))})
    # lantern
    H = HAND; g = Geo(); a = np.linspace(-.35, pi+.35, 24); g.tube(np.stack([.075*np.cos(a), 0*a, -.115+.10*np.sin(a)], -1)+H, .0035, 6)
    ring = lambda z0, r0: np.stack([r0*np.cos(np.linspace(0, 2*pi, 25)), r0*np.sin(np.linspace(0, 2*pi, 25)), 0*np.linspace(0, 1, 25)+z0], -1)+H
    def lathe(g, prof, k=24):
        prof = np.array(prof); th = np.arange(k)*2*pi/k; n = len(prof); v = np.stack([np.outer(prof[:, 0], np.cos(th)), np.outer(prof[:, 0], np.sin(th)), np.repeat(prof[:, 1:], k, 1)], -1).reshape(-1, 3)+H
        g.add(v, [(i*k+j, i*k+(j+1) % k, (i+1)*k+(j+1) % k, (i+1)*k+j) for i in range(n-1) for j in range(k)])
    lathe(g, [(0, -.33), (.062, -.33), (.066, -.322), (.066, -.29), (.055, -.272), (.036, -.262), (.034, -.25), (.02, -.248)])
    lathe(g, [(.045, -.135), (.05, -.128), (.036, -.105), (.030, -.088), (.036, -.085), (.022, -.07), (0, -.066)])
    for sx in (-1, 1): g.tube(np.array([(sx*.058, 0, -.29), (sx*.071, 0, -.25), (sx*.071, 0, -.14), (sx*.040, 0, -.108)])+H, .0055, 8)
    for zz in (-.215, -.175): g.tube(ring(zz, .050), .0018, 5, False)
    lm = M['lantern']; bind(g.obj('Lantern', lm, True), {'lantern': np.ones(g.n)})
    g = Geo(); lathe(g, [(.034, -.25), (.047, -.225), (.050, -.195), (.044, -.16), (.034, -.135)]); m, t = newmat('lglass')
    fres = t.n('ShaderNodeFresnel', IOR=1.45).outputs[0]; e = t.n('ShaderNodeEmission', Color=(1, .36, .08), Strength=1.6)
    base = t.mix(.35, t.n('ShaderNodeBsdfTransparent').outputs[0], e.outputs[0]); t.out(t.mix(fres, base, t.n('ShaderNodeBsdfGlossy', Roughness=.1).outputs[0])); o = g.obj('LanternGlass', m, True); bind(o, {'lantern': np.ones(g.n)}); o.visible_shadow = False
    g = Geo(); lathe(g, [(0, -.246), (.010, -.236), (.012, -.222), (.007, -.198), (0, -.176)], 12); m, t = newmat('flame'); t.out(t.n('ShaderNodeEmission', Color=(1, .45, .12), Strength=60).outputs[0]); o = g.obj('Flame', m, True); bind(o, {'lantern': np.ones(g.n)}); o.visible_shadow = False
_n = np.array(WR[-1])-np.array(EL[-1]); HAND = np.array(WR[-1])+_n/np.linalg.norm(_n)*.075+(0, 0, -.01)

# ---------- walk ----------
def ank(k): x, y = foot_plant(k); return np.array([x, y, path_h(y)-.075+ANK])
def foot_pose(side, f):
    """world ankle position and pitch at frame f; side -1 lands on even steps, +1 on odd"""
    par = 1 if side == 1 else 0; k = int(np.floor(f/STEPF)); k = k if k % 2 == par else k-1; t = f-k*STEPF; SW = 15; st = 2*STEPF-SW
    a, b = ank(k), ank(k+2)
    if t < st: lift = ss(st-9, st, t); return a+np.array([0, .075*lift, .085*lift]), -.55*lift
    u = (t-st)/SW; e = u*u*(3-2*u); p = a*(1-e)+b*e; p[2] += .085*(1-u)**1.5+.20*np.sin(pi*u**.85); p[1] += .075*(1-u)
    return p, -.55*(1-ss(0, .55, u))+.28*np.sin(pi*u)*(u > .4)*ss(.4, .8, u)
R_ = lambda ax, a: Matrix.Rotation(a, 4, ax)
def about(p, R): p = Vector(p); return Matrix.Translation(p)@R@Matrix.Translation(-p)
def pose(f):
    y = FPS_V*f; ph = 2*pi*f/(2*STEPF)            # one stride
    gz = float(np.mean([path_h(y+q) for q in (-.4, 0, .4)])); D = {}
    sway = -.030*sin(ph+.5); bob = -.055-.020*cos(2*ph-.4); surge = .018*sin(2*ph)
    root = Matrix.Translation((MAN_X+sway, y+surge, gz-.055+bob))
    D['hips'] = root@about((0, 0, HIP), R_('Z', .09*sin(ph+pi/2))@R_('Y', .035*sin(ph))@R_('X', -.05))
    D['hem'] = D['hips']@about((0, 0, 1.05), R_('X', .035*sin(2*ph-1.2))@R_('Y', -.05+.03*sin(ph-.8)+.012*sin(f*.41)))
    D['chest'] = D['hips']@about((0, 0, 1.02), R_('Z', -.15*sin(ph+pi/2))@R_('Y', -.045*sin(ph-.3))@R_('X', -.10-.018*sin(2*ph)))
    D['head'] = D['chest']@about((0, 0, 1.58), R_('Z', .07*sin(ph+pi/2)+.05*sin(f*.021))@R_('X', -.09+.03*sin(2*ph-.6)))
    a = .27*sin(ph+pi/2+.2)
    D['armU1'] = D['chest']@about(SH[1], R_('X', a+.03)); D['armL1'] = D['armU1']@about(EL[1], R_('X', .10+.16*max(0, sin(ph+pi/2-.3))))
    b = -.07*sin(ph+pi/2); D['armU-1'] = D['chest']@about(SH[-1], R_('X', b+.10)@R_('Y', .03*sin(2*ph))); D['armL-1'] = D['armU-1']@about(EL[-1], R_('X', .06+.05*sin(2*ph+.8)))
    hp = D['armL-1']@Vector(HAND); D['lantern'] = Matrix.Translation(hp)@R_('X', .13*sin(ph+.4)+.03*sin(f*.33))@R_('Y', -.07+.06*sin(2*ph+1.))@Matrix.Translation(-Vector(HAND))
    for s in (-1, 1):
        A, pit = foot_pose(s, f); A = Vector(A); h0 = Vector((s*.105, 0, HIP)); H = D['hips']@h0; l1, l2 = HIP-KNEE, KNEE-ANK
        v = A-H; d = v.length
        if d > (l1+l2)*.999: H = A-v*((l1+l2)*.999/d); v = A-H; d = v.length
        fw = Vector((0, 1, 0)); n = v/d; fw = (fw-n*fw.dot(n)).normalized(); ca = (l1*l1+d*d-l2*l2)/(2*l1*d); K = H+n*(l1*ca)+fw*(l1*np.sqrt(max(0, 1-ca*ca)))
        def seg(p0, p1, r0):
            q = Vector((0, 0, -1)).rotation_difference((p1-p0).normalized()); return Matrix.Translation(p0)@q.to_matrix().to_4x4()@Matrix.Translation(-r0)
        D[f'leg{s}'] = seg(H, K, h0); D[f'shin{s}'] = seg(K, A, Vector((s*LX, 0, KNEE)))
        D[f'foot{s}'] = Matrix.Translation(A)@R_('X', pit)@Matrix.Translation(-Vector((s*LX, 0, ANK)))
    return D
def build_arm(F):
    ad = bpy.data.armatures.new('Rig'); o = bpy.data.objects.new('Rig', ad); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT')
    for b in BONES: e = ad.edit_bones.new(b); e.head = (0, 0, 0); e.tail = (0, 0, 1)
    bpy.ops.object.mode_set(mode='OBJECT'); prev = {}
    rest = {b: ad.bones[b].matrix_local.copy() for b in BONES}
    for f in range(0, F+2):
        D = pose(f)
        for b in BONES:
            m = rest[b].inverted()@D[b]@rest[b]; pb = o.pose.bones[b]; q = m.to_quaternion()
            if b in prev and prev[b].dot(q) < 0: q.negate()
            prev[b] = q; pb.location = m.to_translation(); pb.rotation_quaternion = q; pb.keyframe_insert('location', frame=f); pb.keyframe_insert('rotation_quaternion', frame=f)
    return o

# ---------- scarf: position-based cloth in gusting wind ----------
def scarf_sim(F, NL, NW, anchor, wdir, seed, dl):
    rng = np.random.default_rng(seed); n = NL*NW; ij = np.arange(n).reshape(NL, NW); cut = int(NL*.70)
    keep = np.ones((NL-1, NW-1), bool)                                                 # torn: slits, bites, frayed end
    for j in range(NW-1): keep[int(cut+rng.integers(0, int(NL*.27))):, j] &= rng.random() > .35
    for j in (2, 5, 7):
        if j < NW-1: keep[int(cut+rng.integers(-4, 6)):, j] = False
    for _ in range(9): a = rng.integers(8, NL-3); e = rng.choice([0, NW-2]); keep[a:a+rng.integers(1, 4), e] = False
    keep[int(NL*.55):int(NL*.55)+3, NW//2] = False
    X = np.zeros((n, 3)); d = np.array(wdir, float); d /= np.linalg.norm(d); wv = np.array([0, -.35, 1.]); wv -= d*(wv@d); wv /= np.linalg.norm(wv)
    piv = lambda f: np.array(pose(f)['chest']@Vector(anchor))
    li, wi = np.divmod(np.arange(n), NW); off = lambda p, sq: p+np.outer(li*dl, d)+np.outer((wi-(NW-1)/2)*dl*sq, wv)
    sq = np.minimum(1, .35+li/10); X = off(piv(-60), 1)*1.0; X = piv(-60)+np.outer(li*dl, d)+((wi-(NW-1)/2)*dl*sq)[:, None]*wv; V = np.zeros_like(X)
    C = []
    def con(a, b, st, ok=None):
        a, b = a.ravel(), b.ravel()
        if ok is not None: a, b = a[ok.ravel()], b[ok.ravel()]
        C.append((a, b, st))
    for q in (0, 1): con(ij[q:-1:2], ij[q+1::2], 1.)
    crossok = np.ones((NL, NW-1), bool); crossok[1:] = keep; 
    for q in (0, 1): con(ij[:, q:-1:2], ij[:, q+1::2], 1., crossok[:, q::2])
    for q in (0, 1): con(ij[q:-1:2, :-1], ij[q+1::2, 1:], .5, keep[q::2]); con(ij[q:-1:2, 1:], ij[q+1::2, :-1], .5, keep[q::2])
    for q in range(4): con(ij[q:-2:4], ij[q+2::4][:len(ij[q:-2:4])], .10)
    R0 = [np.maximum(np.linalg.norm((np.outer((li[b]-li[a])*dl, [1, 0])+np.outer((wi[b]-wi[a])*dl, [0, 1])), axis=1), 1e-6) for a, b, _ in C]
    pin = li == 0; SUB = 10; dt = 1/24/SUB; out = []
    for f in range(-60, F+2):
        p0, p1 = piv(f-1), piv(f)
        for sidx in range(SUB):
            tm = (f+sidx/SUB)/24; Xg = X.reshape(NL, NW, 3); tu = np.gradient(Xg, axis=0); tw = np.gradient(Xg, axis=1); N = np.cross(tu, tw).reshape(-1, 3); N /= np.linalg.norm(N, axis=1)[:, None]+1e-9
            gust = 1+.30*np.sin(tm*1.9+seed)+.20*np.sin(tm*4.7+2); W = d*8.2*gust+np.array([0, 0, .9])
            q = X*2.4-d*tm*13; tb = np.stack([noise3(q[:, 0], q[:, 1]+9*k+seed, q[:, 2]) for k in range(3)], -1)*np.array([2.5, 5.5, 5.5])
            rel = W+tb-V; A = N*np.einsum('ij,ij->i', N, rel)[:, None]*7.5+rel*.55; V = V+dt*(A+np.array([0, 0, -9.8])); Xo = X; X = X+dt*V
            pv = p0+(p1-p0)*(sidx+1)/SUB; X[pin] = pv+((wi[pin]-(NW-1)/2)*dl*.35)[:, None]*wv
            for _ in range(9):
                for (a, b, st), r in zip(C, R0):
                    e = X[b]-X[a]; L = np.linalg.norm(e, axis=1)+1e-9; w = np.where(pin[a], 0, 1.); u = np.where(pin[b], 0, 1.); g = (e/L[:, None])*((L-r)/np.maximum(w+u, 1)*st)[:, None]; X[a] += g*w[:, None]; X[b] -= g*u[:, None]
                c = pv+np.array([-.115, .15, 0]); q = X-c; q2 = q[:, :2]/np.array([.31, .20]); r = np.linalg.norm(q2, axis=1); m = (r < 1) & (X[:, 2] < c[2]+.02) & ~pin   # body
                X[m, :2] = c[:2]+q[m, :2]/r[m, None]
            V = (X-Xo)/dt*.996
        if f >= 0: out.append(X.copy())
    out = np.array(out, np.float32); fa = np.stack([ij[:-1, :-1], ij[1:, :-1], ij[1:, 1:], ij[:-1, 1:]], -1)[keep]
    used = np.unique(fa); mp = -np.ones(n, int); mp[used] = np.arange(len(used)); out = out[:, used]
    return out, mp[fa], np.stack([li*dl, wi*dl, li*0.], -1)[used].astype(np.float32)
def scarf_get(F, *a, dl=.021): a = (F, *a, dl); return memo(WALK+inspect.getsource(height)+inspect.getsource(scarf_sim)+repr(a), lambda: scarf_sim(*a))
def scarf(F, cache, name, mat, *a):
    out, faces, rest = scarf_get(F, *a); path = os.path.abspath(f'{cache}/{name}.mdd')
    with open(path, 'wb') as h:
        h.write(struct.pack('>2i', len(out), out.shape[1])); h.write(struct.pack(f'>{len(out)}f', *[i/24 for i in range(len(out))])); h.write(out.astype('>f4').tobytes())
    o = mesh(name, out[1], faces, mat); at = o.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', rest.ravel())
    m = o.modifiers.new('sim', 'MESH_CACHE'); m.cache_format = 'MDD'; m.filepath = path; m.frame_start = 0; m.forward_axis = 'POS_Y'; m.up_axis = 'POS_Z'; m.interpolation = 'LINEAR'
    m = o.modifiers.new('sub', 'SUBSURF'); m.levels = m.render_levels = 2; m = o.modifiers.new('sol', 'SOLIDIFY'); m.thickness = .006; return o
