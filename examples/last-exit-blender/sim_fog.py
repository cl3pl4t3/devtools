"""2D fluid sim of a sheared fog bank (Kelvin-Helmholtz). Writes one tileable-in-x PNG per
frame, so every curl in the shot is an evolving vortex and not a scrolling noise texture.
usage: python sim_fog.py <seed> <outdir>"""
import sys, os, numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter
from PIL import Image
seed, out = int(sys.argv[1]), sys.argv[2]; os.makedirs(out, exist_ok=True)
FRAMES, PRE = 360, [230, 260, 245][seed % 3]
NX, NY, LX, LY = 1280, 640, 4.0, 2.0
rng = np.random.default_rng(seed)
x = np.arange(NX)*LX/NX; y = np.arange(NY)*LY/NY; X, Y = np.meshgrid(x, y)
kx = np.fft.rfftfreq(NX, LX/NX)*2*np.pi; ky = np.fft.fftfreq(NY, LY/NY)*2*np.pi
KX, KY = np.meshgrid(kx, ky); K2 = KX**2+KY**2; K2i = np.where(K2 > 0, 1/np.maximum(K2, 1e-9), 0)
def band(k0, k1, p):
    f = np.fft.rfft2(rng.standard_normal((NY, NX))); K = np.sqrt(K2)
    f *= np.where((K > k0) & (K < k1), np.maximum(K, 1)**-p, 0); g = np.fft.irfft2(f, (NY, NX)); return g/g.std()
wob = sum(rng.uniform(.3, 1)*np.sin(2*np.pi*k*X/LX+rng.uniform(0, 6.3))/k**.55 for k in range(1, 30))
top = .46+.038*wob; d = .011
w = -(1/np.cosh((Y-top)/d)**2-1/np.cosh((Y-1.5)/d)**2)/d*.42 + 2.0*band(14, 130, .9)*(.35+.65*(Y < .75))
w -= w.mean()
c = np.clip(.5-.5*np.tanh((Y-top)/.045), 0, 1)*np.clip(.72+.34*band(5, 160, 1.15), .05, 1.35)
visc = np.exp(-6e-5*.005*K2); diff = np.exp(-7e-5*.005*K2)
# unresolved 3D turbulence: drifting small-scale eddies that shred the 2D spirals into wisps
ub = [(band(28, 150, 1.0), band(28, 150, 1.0)) for _ in range(3)]
def adv(f, sx, sy): return map_coordinates(f, [sy, sx], order=3, mode='grid-wrap')
def bake(im, path):
    """R = density, G = light surviving from the glow above (Beer-Lambert down each column), so crests shine and bellies go dark"""
    M = ('nearest', 'wrap'); r = gaussian_filter(im, .9, mode=M); s = gaussian_filter(im, 3.5, mode=M); L = gaussian_filter(np.exp(-np.cumsum(s, 0)/34), (2, 5), mode=M)
    Image.fromarray((np.stack([r, L, r*0], -1)*255).astype('u1')).save(path)
dt = .005
for i in range(PRE+FRAMES):
    F = np.fft.rfft2(w)*visc; psi = F*K2i
    u = np.fft.irfft2(1j*KY*psi, (NY, NX)); v = -np.fft.irfft2(1j*KX*psi, (NY, NX))
    w = np.fft.irfft2(F, (NY, NX))
    for j, (a, b) in enumerate(ub): r = np.roll(a, (i*(j-1), i*(2*j-3)), (0, 1)); q = np.roll(b, (i*(1-j), i*(3-2*j)), (0, 1)); u += .075*r; v += .075*q
    sx = (X-dt*u)*NX/LX; sy = (Y-dt*v)*NY/LY
    w = adv(w, sx, sy); c = np.fft.irfft2(np.fft.rfft2(adv(c, sx, sy))*diff, (NY, NX))
    c = np.maximum(c, .75*np.clip(1-Y/.12, 0, 1))
    if i >= PRE:
        bake(np.clip(c[:NY//2]/1.25, 0, 1)[::-1], f'{out}/f{i-PRE+1:04d}.png')
