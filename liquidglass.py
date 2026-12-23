#!/usr/bin/env python3
"""Liquid glass page twin rendered with standard-library terminal pixels."""
import argparse, json, math, os, re, select, signal, shutil, sys, termios, time, tty

SEED = 20261220

# ================================ PAGE ================================
# Pure page maths, index.html: lines 70-119.
PLASTER_TILE = 12
ICOSA_EDGE = math.acos(1 / math.sqrt(5))
DETAIL_MAX = 64
DETAIL_MIN = 16
DETAIL_REF_PX = 2160
FOV = 35                         # index.html line 165: PerspectiveCamera(35, 1, 0.1, 60)
CAM_Z, WALL_Z = 6, -3            # index.html lines 164, 189
ENV_TURN = -1.0                  # index.html line 144
SHAPE_COLORS = [0xff7a3d, 0xff3d81, 0xffcf3f, 0x2bb3a3, 0x6a5cff, 0xff9e7a] # l.213
GLASS = dict(roughness=0.03, transmission=1, thickness=1.6, ior=1.33, dispersion=1.2, iridescence=1, clearcoat=1) # l.233


def view_size(fov_deg, aspect, dist):
    h = 2 * math.tan((fov_deg * math.pi) / 360) * dist
    return {"w": h * aspect, "h": h}


def plaster_repeat(w, h):
    rx, ry = w / PLASTER_TILE, h / PLASTER_TILE
    return {"rx": rx, "ry": ry, "ox": 0.5 - rx / 2, "oy": 0.5 - ry / 2}


def env_to_world(d, turn):
    c, s = math.cos(turn), math.sin(turn)
    return {"x": d["x"] * c + d["z"] * s, "y": d["y"], "z": -d["x"] * s + d["z"] * c}


def blob_detail(short_side_px):
    d = math.ceil(DETAIL_MAX * math.sqrt(short_side_px / DETAIL_REF_PX))
    return max(DETAIL_MIN, min(DETAIL_MAX, d))


def lerp(x, y, a):
    return x + (y - x) * a


def clamp(x, a, b):
    return max(a, min(b, x))


def qnormalize(q):
    n = math.sqrt(q[0]*q[0] + q[1]*q[1] + q[2]*q[2] + q[3]*q[3])
    return [x / n for x in q]


def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return [ax*bw + aw*bx + ay*bz - az*by, ay*bw + aw*by + az*bx - ax*bz,
            az*bw + aw*bz + ax*by - ay*bx, aw*bw - ax*bx - ay*by - az*bz]


def q_from_to(a, b):
    dot = a[0]*b[0] + a[1]*b[1] + a[2]*b[2]
    if dot < -0.999999:
        axis = [1, 0, 0] if abs(a[0]) < 0.9 else [0, 1, 0]
        c = [a[1]*axis[2]-a[2]*axis[1], a[2]*axis[0]-a[0]*axis[2], a[0]*axis[1]-a[1]*axis[0]]
        return qnormalize([*c, 0])
    c = [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]
    return qnormalize([c[0], c[1], c[2], 1 + dot])


def qslerp(a, b, t):
    dot = a[0]*b[0] + a[1]*b[1] + a[2]*b[2] + a[3]*b[3]
    if dot < 0: b = [-v for v in b]; dot = -dot
    if dot > 0.9995: return qnormalize([a[i] + (b[i]-a[i])*t for i in range(4)])
    theta = math.acos(clamp(dot, -1, 1)); st = math.sin(theta)
    x, y = math.sin((1-t)*theta)/st, math.sin(t*theta)/st
    return [a[i]*x + b[i]*y for i in range(4)]


def qrotate(q, v):
    t = [2*(q[1]*v[2]-q[2]*v[1]), 2*(q[2]*v[0]-q[0]*v[2]), 2*(q[0]*v[1]-q[1]*v[0])]
    return [v[0]+q[3]*t[0]+q[1]*t[2]-q[2]*t[1], v[1]+q[3]*t[1]+q[2]*t[0]-q[0]*t[2], v[2]+q[3]*t[2]+q[0]*t[1]-q[1]*t[0]]


def seeded(seed):
    state = seed & 0xffffffff
    def rng():
        nonlocal state
        state = (state + 0x6D2B79F5) & 0xffffffff
        z = state; z = ((z ^ (z >> 15)) * (z | 1)) & 0xffffffff
        z ^= (z + (((z ^ (z >> 7)) * (z | 61)) & 0xffffffff)) & 0xffffffff
        return ((z ^ (z >> 14)) & 0xffffffff) / 4294967296
    return rng


class Scene:
    """Page state. frame() follows index.html animation loop lines 382-438."""
    def __init__(self, seed=SEED, width=120, height=40):
        self.rng = seeded(seed); self.width=width; self.height=height
        self.front = view_size(FOV, width / max(1,height-2), CAM_Z)
        self.back = view_size(FOV, width / max(1,height-2), CAM_Z-WALL_Z)
        self.wall = (self.back['w']*1.1, self.back['h']*1.1)
        self.rep = plaster_repeat(*self.wall); self.blob_size=min(self.front['w'],self.front['h'])*.24
        self.pointer=[0.,0.,0.]; self.active=False; self.pos=[0.,0.,0.]; self.vel=[0.,0.,0.]
        self.pull=[1.,0.,0.]; self.pull_amt=0.; self.wobble=0.; self.splash=0.; self.splash_t=10.; self.t=0.
        self.rot=[0.,0.,0.]; self.quat=[0.,0.,0.,1.]; self.shapes=[]
        for i,col in enumerate(SHAPE_COLORS):
            self.shapes.append(dict(a=(i/len(SHAPE_COLORS))*math.pi*2,r=1.25+(i%3)*.35,z=-1.6-(i%2)*.6,speed=.12+i*.015,tilt=self.rng()*math.pi, color=col))

    def pointer_at(self, x, y):
        self.pointer=[(x/self.width-.5)*self.front['w'],-(y/max(1,self.height-2)-.5)*self.front['h'],0.]; self.active=True

    def click(self, x, y):
        self.pointer_at(x,y); self.splash=1.; self.splash_t=0.

    def frame(self, delta, still=False):
        dt=min(delta,.05)
        if not still: self.t += dt
        self.splash_t += dt
        goal=[v*.28 for v in (self.pointer if self.active else [0.,0.,0.])]
        if still: self.pos=goal[:]; self.vel=[0.,0.,0.]
        else:
            for i in range(3): self.vel[i] += (goal[i]-self.pos[i])*26*dt
            damping=math.exp(-6*dt)
            for i in range(3): self.vel[i] *= damping; self.pos[i] += self.vel[i]*dt
        speed=math.sqrt(self.vel[0]**2+self.vel[1]**2+self.vel[2]**2)
        self.wobble=lerp(self.wobble,min(speed/(self.front['h']*.6),1.5),.1)
        to=[(self.pointer if self.active else self.pos)[i]-self.pos[i] for i in range(3)]
        length=math.sqrt(to[0]**2+to[1]**2+to[2]**2)
        target=clamp(length/self.blob_size*.18,0,.42) if self.active else 0
        self.pull_amt=lerp(self.pull_amt,target,1 if still else 1-math.exp(-dt*8))
        if to[0]**2+to[1]**2+to[2]**2 > 1e-8:
            local=[v/length for v in to]
            local=qrotate([self.quat[0],self.quat[1],self.quat[2],-self.quat[3]],local)
            pt=q_from_to(self.pull,local); ps=qslerp([0,0,0,1],pt,1 if still else 1-math.exp(-dt*10))
            self.pull=qrotate(ps,self.pull)
            pn=math.sqrt(self.pull[0]*self.pull[0]+self.pull[1]*self.pull[1]+self.pull[2]*self.pull[2])
            self.pull=[v/pn for v in self.pull]
        if not still:
            self.rot[1] += dt*.12; self.rot[0]=math.sin(self.t*.2)*.25
            sy,cy=math.sin(self.rot[1]/2),math.cos(self.rot[1]/2); sx,cx=math.sin(self.rot[0]/2),math.cos(self.rot[0]/2)
            self.quat=qnormalize([sx*cy, cx*sy, -sx*sy, cx*cy])
            for s in self.shapes:
                a=s['a']+self.t*s['speed']; s['p']=[math.cos(a)*s['r']*1.25,math.sin(a)*s['r']*.8,s['z']]; s['rotation']=[s['tilt']+self.t*.2,a,s['tilt']*.5]
        else:
            for s in self.shapes: s['p']=[math.cos(s['a'])*s['r']*1.25,math.sin(s['a'])*s['r']*.8,s['z']]

RAMP=' .,:-~=+*vxo%#&W@'

def render(scene, w, h, ascii_mode=False):
    out=[]; ph=max(2,h-2); aspect=w/ph
    for y in range(ph):
        row=[]
        for x in range(w):
            nx=(x/w-.5)*2; ny=(.5-y/ph)*2
            # Warm plaster approximation and six soft colour shapes, behind glass.
            grain=math.sin(x*.29+y*.17)*2+math.sin(x*.071-y*.11)*2
            r,g,b=188+grain,174+grain,151+grain
            for s in scene.shapes:
                p=s.get('p',[0,0,s['z']]); sx=p[0]/scene.front['w']*2; sy=p[1]/scene.front['h']*2
                radius=.06 if int(s['color'])%2 else .08
                d=math.sqrt((nx-sx)**2+(ny-sy)**2)
                if d<radius:
                    a=(1-d/radius)*.75; c=s['color']; r=r*(1-a)+((c>>16)&255)*a; g=g*(1-a)+((c>>8)&255)*a; b=b*(1-a)+(c&255)*a
            # Liquid sphere, with page parameters driving radial displacement and iridescent bands.
            dx=nx-scene.pos[0]/scene.front['w']*2; dy=ny-scene.pos[1]/scene.front['h']*2
            rad=math.sqrt(dx*dx+dy*dy); size=.48
            if rad<size:
                ang=math.atan2(dy,dx); wave=math.sin(ang*5+scene.t*.35)*(.025+.03*scene.wobble)+math.sin(ang*9-scene.splash_t*12)*math.exp(-scene.splash_t*2.2)*scene.splash*.025
                edge=size+wave
                if rad<edge:
                    band=math.sin(ang*3+rad*45+scene.t*1.3)
                    ir=(.5+.5*band)
                    rr,gg,bb=205+35*ir,225-60*ir,240-10*ir
                    alpha=.72 if rad<size*.88 else .92
                    r=r*(1-alpha)+rr*alpha; g=g*(1-alpha)+gg*alpha; b=b*(1-alpha)+bb*alpha
                    shine=max(0,1-math.sqrt((dx+.16)**2+(dy-.18)**2)/.18)*.65
                    r=r*(1-shine)+255*shine;g=g*(1-shine)+255*shine;b=b*(1-shine)+255*shine
            rgb=tuple(max(0,min(255,int(c))) for c in (r,g,b))
            if ascii_mode:
                lum=(rgb[0]*.2126+rgb[1]*.7152+rgb[2]*.0722)/255; row.append(RAMP[min(len(RAMP)-1,int(lum*(len(RAMP)-1)))])
            else: row.append(rgb)
        out.append(row)
    return out

def snapshot(scene,w,h):
    art=render(scene,w,h,True); lines=[f'LIQUID GLASS · t {scene.t:.2f}s · pull {scene.pull_amt:.3f}', 'pointer drag · click ripple · Space pause · Q/Esc quit']
    lines += [''.join(row) for row in art]
    return '\n'.join(v[:w].ljust(w) for v in lines[:h])+'\n'

def dump_scene(scene, frames=240):
    rows=[]
    for i in range(frames):
        scene.frame(1/60)
        if i % 12 == 0: rows.append({'frame':i+1,'t':scene.t,'position':scene.pos[:],'velocity':scene.vel[:],'pull':scene.pull[:],'pullAmt':scene.pull_amt,'wobble':scene.wobble,'splashT':scene.splash_t,'shapes':[s.get('p') for s in scene.shapes]})
    return rows

def selftest(control=False):
    failures=[]
    v=view_size(90,2,1)
    checks=[abs(v['w']-4)<1e-12 and abs(v['h']-2)<1e-12, PLASTER_TILE==12, blob_detail(2160)==64,
            abs(env_to_world({'x':1,'y':0,'z':0},0)['x']-1)<1e-12]
    if control: checks[0]=False
    for i,c in enumerate(checks): print(('PASS' if c else 'FAIL')+f' page math {i+1}')
    s=Scene(); s.pointer_at(97,14)
    for _ in range(180): s.frame(1/60)
    checks2=[s.t>2.99,abs(math.sqrt(s.pull[0]*s.pull[0]+s.pull[1]*s.pull[1]+s.pull[2]*s.pull[2])-1)<1e-9,s.pull_amt>0,s.wobble>=0]
    for i,c in enumerate(checks2): print(('PASS' if c else 'FAIL')+f' frame state {i+1}')
    return 1 if not all(checks+checks2) else 0

CSI_RE=re.compile(rb'\x1b\[([0-?]*)([ -/]*)([@-~])')
ESC_PREFIX_RE=re.compile(rb'\x1b(?:\[[0-?]*[ -/]*|O)')
ESC_WAIT=.25

def read_keys(fd, pending):
    ready,_,_=select.select([fd],[],[],0)
    if ready:
        try: pending.extend(os.read(fd,128))
        except OSError: pass
    keys=[]
    while pending:
        if pending[0]!=27: keys.append(bytes([pending.pop(0)])); continue
        m=CSI_RE.match(pending)
        if m: keys.append(m.group(0)); del pending[:m.end()]; continue
        if len(pending)>=3 and pending[1]==79: keys.append(bytes(pending[:3])); del pending[:3]; continue
        if len(pending)==1: break
        if pending[1] not in (91,79): keys.append(bytes([pending.pop(0)])); continue
        break
    return keys

def enter():
    sys.stdout.write('\x1b[?1049h\x1b[?25l\x1b[?1000h\x1b[?1006h');sys.stdout.flush()
def leave(old):
    try: termios.tcsetattr(sys.stdin.fileno(),termios.TCSADRAIN,old)
    finally: sys.stdout.write('\x1b[?1006l\x1b[?1000l\x1b[?25h\x1b[?1049l');sys.stdout.flush()

def live(seed):
    for sig in (signal.SIGTERM, signal.SIGHUP): signal.signal(sig, lambda n, _: sys.exit(128 + n))
    fd=sys.stdin.fileno(); old=termios.tcgetattr(fd); tty.setcbreak(fd); enter(); pending=bytearray(); esc_since=None; paused=False; quit_now=False; last=time.monotonic(); frame_count=0; second=last
    try:
        while not quit_now:
            now=time.monotonic(); dt=min(now-last,.05); last=now
            for k in read_keys(fd,pending):
                if k in (b'q',b'Q',b'\x1b'): quit_now=True
                elif k==b' ': paused=not paused
                elif k.startswith(b'\x1b[<'):
                    try:
                        parts=k[3:-1].split(b';'); x=int(parts[1]);y=int(parts[2]); sc.click(x,y)
                    except Exception: pass
            if pending!=b'\x1b': esc_since=None
            elif esc_since is None: esc_since=now
            elif now-esc_since>=ESC_WAIT: quit_now=True
            if quit_now: break
            if not paused: sc.frame(dt)
            cols,lines=shutil.get_terminal_size((80,24)); sc.width=cols; sc.height=lines
            if cols<40 or lines<16:
                sys.stdout.write('\x1b[HMake the terminal at least 40x16.');sys.stdout.flush();time.sleep(1/30);continue
            art=render(sc,cols,lines-2)
            text=[f'LIQUID GLASS · t {sc.t:6.2f}s · wobble {sc.wobble:.2f} · pull {sc.pull_amt:.2f} · {"PAUSED" if paused else "LIVE"}', 'Mouse move pulls · click ripples · Space pause · Q/Esc quit']
            for y,row in enumerate(art):
                bits=[]
                for x in range(cols):
                    top=row[x]; bot=art[y+1][x] if y+1<len(art) else top
                    bits.append(f'\x1b[38;2;{top[0]};{top[1]};{top[2]}m\x1b[48;2;{bot[0]};{bot[1]};{bot[2]}m▀')
                text.append(''.join(bits)+'\x1b[0m')
            sys.stdout.write('\x1b[H'+'\n'.join(text[:lines])+'\x1b[J');sys.stdout.flush()
            frame_count+=1
            delay=1/30-(time.monotonic()-now)
            if delay>0: time.sleep(delay)
    finally: leave(old)

def main():
    p=argparse.ArgumentParser();p.add_argument('--at',type=float);p.add_argument('--seed',type=int,default=SEED);p.add_argument('--selftest',action='store_true');p.add_argument('--selftest-control',action='store_true');p.add_argument('--dump',type=int);p.add_argument('--bench',type=int,help=argparse.SUPPRESS)
    a=p.parse_args()
    if a.selftest:return selftest()
    if a.selftest_control:return selftest(True)
    if a.dump is not None: print(json.dumps(dump_scene(Scene(a.seed),a.dump),separators=(',',':')));return 0
    if a.at is not None:
        w=int(os.getenv('COLUMNS','80'));h=int(os.getenv('LINES','24'))
        if w<40 or h<16: print('Make the terminal at least 40x16.');return 0
        s=Scene(a.seed,w,h)
        for _ in range(max(0,math.ceil(a.at*60))):s.frame(1/60)
        sys.stdout.write(snapshot(s,w,h));return 0
    if a.bench is not None:
        s=Scene(a.seed); start=time.perf_counter()
        for _ in range(a.bench):s.frame(1/60);render(s,120,38)
        elapsed=time.perf_counter()-start; print(f'frame rate: {a.bench/elapsed:.1f} fps');return 0
    global sc
    sc=Scene(a.seed)
    live(a.seed);return 0

if __name__=='__main__':
    try: raise SystemExit(main())
    except KeyboardInterrupt: raise SystemExit(130)
