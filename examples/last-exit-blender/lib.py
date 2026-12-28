"""Shared helpers: numpy noise, SDF primitives, mesh/material shortcuts, terrain height field."""
import numpy as np, bpy
from skimage.measure import marching_cubes

# ---------- noise ----------
_r = np.random.default_rng(7); _P = _r.permutation(4096).astype(np.int64)
_G = _r.normal(size=(4096, 3)); _G /= np.linalg.norm(_G, axis=1)[:, None]; _G = _G.astype(np.float32)*1.6
def noise3(x, y, z):
    x, y, z = np.broadcast_arrays(*[np.asarray(a, np.float32) for a in (x, y, z)])
    X, Y, Z = np.floor(x), np.floor(y), np.floor(z); fx, fy, fz = x-X, y-Y, z-Z
    X, Y, Z = X.astype(np.int64), Y.astype(np.int64), Z.astype(np.int64)
    s = lambda t: t*t*t*(t*(t*6-15)+10); u, v, w = s(fx), s(fy), s(fz); o = 0
    for i in (0, 1):
        a = _P[(X+i) & 4095]
        for j in (0, 1):
            b = _P[(a+Y+j) & 4095]
            for k in (0, 1):
                g = _G[_P[(b+Z+k) & 4095]]
                o = o+(g[..., 0]*(fx-i)+g[..., 1]*(fy-j)+g[..., 2]*(fz-k))*(u if i else 1-u)*(v if j else 1-v)*(w if k else 1-w)
    return o
def fbm(x, y, z=0., o=4, g=.5):
    r, a = 0, 1.
    for i in range(o): r = r+a*noise3(x*2**i+13.7*i, y*2**i-7.1*i, np.asarray(z)*2**i+3.3*i); a *= g
    return r
def ss(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)

# ---------- SDF ----------
def capsule(P, a, b, ra, rb=None):
    rb = ra if rb is None else rb; a, b = np.array(a, float), np.array(b, float); d = b-a
    t = np.clip(sum((P[i]-a[i])*d[i] for i in range(3))/(d@d), 0, 1)
    return np.sqrt(sum((P[i]-a[i]-t*d[i])**2 for i in range(3)))-(ra+(rb-ra)*t)
def ellipsoid(P, c, r):
    k0 = np.sqrt(sum(((P[i]-c[i])/r[i])**2 for i in range(3))); k1 = np.sqrt(sum(((P[i]-c[i])/r[i]**2)**2 for i in range(3)))
    return k0*(k0-1)/np.maximum(k1, 1e-6)
def rbox(P, c, h, r):
    q = [np.abs(P[i]-c[i])-h[i]+r for i in range(3)]
    return np.sqrt(sum(np.maximum(a, 0)**2 for a in q))+np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0)-r
def smin(a, b, k): h = np.clip(.5+.5*(b-a)/k, 0, 1); return b*(1-h)+a*h-k*h*(1-h)
def grid(lo, hi, s): return np.meshgrid(*[np.arange(lo[i], hi[i], s, dtype=np.float32) for i in range(3)], indexing='ij')
def surf(d, lo, s):
    v, f, _, _ = marching_cubes(np.asarray(d, np.float32), 0, spacing=(s, s, s)); return v+np.array(lo), f[:, ::-1]

# ---------- mesh ----------
def mesh(name, v, f, mat=None, smooth=True, coll=None):
    v = np.asarray(v, np.float32); me = bpy.data.meshes.new(name)
    if isinstance(f, np.ndarray):
        n, k = f.shape; me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel())
        me.loops.add(n*k); me.loops.foreach_set('vertex_index', f.ravel().astype(np.int32))
        me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(n, dtype=np.int32)*k); me.update(calc_edges=True)
    else: me.from_pydata([tuple(map(float, p)) for p in v], [], f); me.update()
    me.polygons.foreach_set('use_smooth', [smooth]*len(me.polygons))
    if mat: me.materials.append(mat)
    o = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(o); return o
class Geo:
    """Accumulates many primitives into one mesh."""
    def __init__(s): s.v, s.f, s.n = [], [], 0
    def add(s, v, f): s.v.append(np.asarray(v, float)); s.f += [tuple(int(i)+s.n for i in q) for q in f]; s.n += len(v); return s
    def box(s, c, h, R=None):
        v = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)*h
        if R is not None: v = v@np.asarray(R).T
        return s.add(v+c, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    def tube(s, pts, r, k=8, caps=True):
        p = np.asarray(pts, float); n = len(p); r = np.broadcast_to(r, n); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]+1e-9
        up = np.array([0, 1., 0]) if abs(t[:, 1]).mean() < .7 else np.array([1., 0, 0])
        a = np.cross(t, up); a /= np.linalg.norm(a, axis=1)[:, None]+1e-9; b = np.cross(t, a)
        th = np.arange(k)*2*np.pi/k
        v = (p[:, None]+r[:, None, None]*(np.cos(th)[None, :, None]*a[:, None]+np.sin(th)[None, :, None]*b[:, None])).reshape(-1, 3)
        f = [(i*k+j, i*k+(j+1) % k, (i+1)*k+(j+1) % k, (i+1)*k+j) for i in range(n-1) for j in range(k)]
        if caps: f += [tuple(range(k))[::-1], tuple(range((n-1)*k, n*k))]
        return s.add(v, f)
    def obj(s, name, mat, smooth=False, bevel=0, coll=None):
        o = mesh(name, np.concatenate(s.v), s.f, mat, smooth, coll)
        if bevel: m = o.modifiers.new('b', 'BEVEL'); m.width = bevel; m.segments = 2; m.limit_method = 'ANGLE'
        return o
def rotm(rx=0, ry=0, rz=0):
    from mathutils import Euler; return np.array(Euler((rx, ry, rz)).to_matrix())
def snowcap(name, c, hx, hy, R, mat, t=.16, seed=0, s=None):
    """Lumpy settled snow sitting on a flat top of half-size hx,hy."""
    s = s or max(min(hx, hy)/9, .02); nx, ny = [max(6, min(140, int(2*h/s))) for h in (hx, hy)]
    x, y = np.meshgrid(np.linspace(-1.03, 1.03, nx), np.linspace(-1.03, 1.03, ny), indexing='ij')
    px, py = x*hx, y*hy; e = np.minimum((1.03-abs(x))*hx, (1.03-abs(y))*hy)
    q = t*2.2; z = t*np.sqrt(np.clip(1-(1-np.clip(e/q, 0, 1))**2, 0, 1))*(1+.45*fbm(px/t*.12+seed, py/t*.12, seed*1.7, 3))-.03*t
    wob = .25*t*noise3(px/t*.5, py/t*.5, seed+.5); px = px+wob*(e < 2*s); py = py+wob*(e < 2*s)
    V = np.stack([px, py, z], -1).reshape(-1, 3)@np.asarray(R).T+c
    i = np.arange(nx*ny).reshape(nx, ny); F = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    return mesh(name, V, F, mat)

# ---------- terrain ----------
MAN_X, STEP, STEPF = -1.15, .55, 18
FPS_V = STEP/STEPF            # metres per frame
DINER = (6.2, 40.)
def ice_c(y): return 1.15+.062*np.maximum(y, -6)+.35*np.sin(y*.21+.6)
def _saw(p, k=.74): t = p-np.floor(p); return np.where(t < k, (t/k)**1.5, 1-(np.maximum(t-k, 0)/(1-k))**.8)
def height(x, y, ripples=True):
    x, y = np.asarray(x, np.float32), np.asarray(y, np.float32)
    s = abs(x-ice_c(y))-(1.35+.03*np.clip(y, 0, 45))+.55*fbm(x*.55, y*.33, 1.5, 4)+3*ss(46, 60, y)
    h = -.12+.27*ss(-.15, .75, s)
    grow = ss(1.6, 9, s); far = ss(45, 110, y)
    p = (x*.80-y*.60)/7.5+.55*fbm(x*.07, y*.07, 4., 3)
    big = _saw(p)*(.75+.55*noise3(x*.05, y*.05, 9.))
    h = h+grow*(.25+1.25*big)+far*2.0*(.5+fbm(x*.02, y*.02, 2., 3))
    p2 = (x*.86-y*.51)/1.7+.6*fbm(x*.28, y*.22, 7., 3)
    h = h+.23*_saw(p2, .8)*ss(.75, 2.6, s)*ss(-.45, .25, noise3(x*.16, y*.16, 3.)+.15)*(1-.75*np.exp(-((x-MAN_X)/.55)**2))
    h = h-.75*np.exp(-((x-10)/5)**2-((y-19)/6)**2)*ss(2, 4, s)                      # wind-scoured hollow that keeps the truck visible
    dx, dy = x-DINER[0], y-DINER[1]
    h = h*(1-.8*np.exp(-(dx/9)**2-(dy/7)**2))+.42*np.exp(-(dx/9)**4-((dy+1)/4)**4)*(1+.5*noise3(x*.5, y*.5, 1.))
    if ripples:
        p3 = (x*.88-y*.47)/.43+.95*fbm(x*.45, y*.4, 11., 2)
        h = h+.078*_saw(p3, .80)*ss(.05, .6, s)*ss(-.6, .1, noise3(x*.35, y*.35, 5.)+.1)*(1-ss(25, 50, y))
    return h
def path_h(y): return float(np.mean(height(np.full(5, MAN_X), y+np.linspace(-.2, .2, 5), False)))+.02
def foot_plant(k): return np.array([MAN_X+(.12 if k % 2 else -.12), STEP*k+.24])

# ---------- shader DSL ----------
class T:
    def __init__(s, tree): s.t = tree
    def n(s, kind, props=None, **ins):
        nd = s.t.nodes.new(kind)
        for k, v in (props or {}).items(): setattr(nd, k, v)
        for k, v in ins.items(): s.set(nd, k.replace('_', ' '), v)
        return nd
    def set(s, nd, key, v):
        i = nd.inputs[key]
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
        elif v is not None: i.default_value = (*v, 1) if i.type == 'RGBA' and len(v) == 3 else v
    def m(s, op, a, b=None, c=None, clamp=False):
        nd = s.t.nodes.new('ShaderNodeMath'); nd.operation = op; nd.use_clamp = clamp
        for i, v in enumerate((a, b, c)): s.set(nd, i, v)
        return nd.outputs[0]
    def vm(s, op, a, b=None, scale=None):
        nd = s.t.nodes.new('ShaderNodeVectorMath'); nd.operation = op; s.set(nd, 0, a)
        if b is not None: s.set(nd, 1, b)
        if scale is not None: s.set(nd, 'Scale', scale)
        return nd.outputs['Value' if op in ('LENGTH', 'DOT_PRODUCT', 'DISTANCE') else 'Vector']
    def mr(s, v, a, b, c=0., d=1.): return s.n('ShaderNodeMapRange', {'interpolation_type': 'SMOOTHSTEP'}, Value=v, From_Min=a, From_Max=b, To_Min=c, To_Max=d).outputs[0]
    def col(s, f, a, b, mode='MIX'):
        nd = s.t.nodes.new('ShaderNodeMix'); nd.data_type = 'RGBA'; nd.blend_type = mode
        for k, v in (('Factor_Float', f), ('A_Color', a), ('B_Color', b)):
            i = next(q for q in nd.inputs if q.identifier == k)
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
            elif i.type == 'RGBA' and not hasattr(v, '__len__'): i.default_value = (v, v, v, 1)
            else: i.default_value = (*v, 1) if i.type == 'RGBA' and len(v) == 3 else v
        return next(q for q in nd.outputs if q.identifier == 'Result_Color')
    def noise(s, vec, scale, detail=3., rough=.55, dist=0.): return s.n('ShaderNodeTexNoise', Vector=vec, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist).outputs[0]
    def sep(s, v): return s.n('ShaderNodeSeparateXYZ', Vector=v).outputs
    def pos(s): return s.n('ShaderNodeNewGeometry').outputs['Position']
    def mix(s, f, a, b): 
        nd = s.t.nodes.new('ShaderNodeMixShader'); s.set(nd, 0, f); s.t.links.new(a, nd.inputs[1]); s.t.links.new(b, nd.inputs[2]); return nd.outputs[0]
    def out(s, sh): s.t.links.new(sh, s.t.nodes.new('ShaderNodeOutputMaterial').inputs[0])
def newmat(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    m.node_tree.nodes.clear(); return m, T(m.node_tree)
