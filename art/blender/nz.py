"""Vectorised noise helpers shared by the asset scripts (numpy only)."""
import numpy as np
def _hash(i, j, k, seed):
    h = (i.astype(np.uint32)*374761393 + j.astype(np.uint32)*668265263 + k.astype(np.uint32)*2147483647 + np.uint32(seed*1274126177 & 0xffffffff)) & 0xffffffff
    h = ((h ^ (h >> 13))*np.uint32(1274126177)) & 0xffffffff
    return h ^ (h >> 16)
def perlin(p, seed=0):
    f = np.floor(p); d = (p-f).astype(np.float32); c = f.astype(np.int64)
    u = d*d*d*(d*(d*6-15)+10); out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = _hash(c[:, 0]+dx, c[:, 1]+dy, c[:, 2]+dz, seed)
                a = (h & 1023)/1023*2*np.pi; z = ((h >> 10) & 1023)/511.5-1; r = np.sqrt(np.maximum(0, 1-z*z))
                g = r*np.cos(a)*(d[:, 0]-dx)+r*np.sin(a)*(d[:, 1]-dy)+z*(d[:, 2]-dz)
                w = (u[:, 0] if dx else 1-u[:, 0])*(u[:, 1] if dy else 1-u[:, 1])*(u[:, 2] if dz else 1-u[:, 2])
                out = out+w*g
    return (out*1.5).astype(np.float32)
def fbm(p, f, octaves, gain=.5, seed=0, ridged=False):
    t = 0; a = 1
    for o in range(octaves):
        n = perlin(p*f*2.03**o+17.3*o, seed+o)
        t = t+a*((1-2*np.abs(n)) if ridged else n); a *= gain
    return t
def cells(p, f, seed=0):
    """Distance to nearest and second nearest jittered point, plus nearest cell id in 0..1."""
    q = p*f; c = np.floor(q).astype(np.int64); d1 = np.full(len(p), 9e9, np.float32); d2 = d1.copy(); idn = np.zeros(len(p), np.float32)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                g = c+np.array([dx, dy, dz])
                j = np.stack([(_hash(g[:, 0], g[:, 1], g[:, 2], seed+s) & 65535)/65535 for s in (1, 2, 3)], 1)
                d = np.linalg.norm(g+j-q, axis=1).astype(np.float32); near = d < d1
                d2 = np.where(near, d1, np.minimum(d2, d)); idn = np.where(near, j[:, 0], idn); d1 = np.where(near, d, d1)
    return d1, d2, idn
