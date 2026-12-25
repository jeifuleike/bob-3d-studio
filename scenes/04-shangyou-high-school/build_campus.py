"""Rebuild the old campus in Bob. Map units are pixels of satellite_z18_raw.png.
X east, Y south, elevation up. A single conversion at export makes Bob Z-up.
Python 3.10+, standard library only.
"""
import json
import random
from collections import defaultdict
from contextlib import contextmanager
from math import sin, cos, pi, radians, hypot, ceil, atan2, exp
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "out" / "campus"
CACHE.mkdir(parents=True, exist_ok=True)
CX, CY, BASE = 416, 566, 28
rng = random.Random(1941)
rand, pick = rng.uniform, rng.choice
meshes = defaultdict(lambda: [[], []])
zone = "Site"
origin = (0, 0, 0, 1, 0)

def world(x,y,z):
    a,b,h,c,s = origin
    return a+c*x-s*y, b+c*y+s*x, h+z

@contextmanager
def local(x,y,z=0,angle=0,scale=1):
    global origin
    old = origin
    t = atan2(old[4],old[3]) + radians(angle)
    scale*=hypot(old[3],old[4])
    origin = (*world(x,y,z),cos(t)*scale,sin(t)*scale)
    try:
        yield
    finally:
        origin = old

def mesh(mat,points,faces):
    verts, polys = meshes[zone,mat]
    k = len(verts)+1
    verts.extend(world(*p) for p in points)
    polys.extend(tuple(k+i for i in reversed(face)) for face in faces)

def loft(mat,rings):
    # Rings run clockwise in screen coordinates, increasing in height.
    n = len(rings[0])
    k = n*(len(rings)-1)
    faces = [tuple(reversed(range(n))),tuple(range(k,k+n))]
    for j in range(0,k,n):
        for i in range(n):
            a,b=j+i,j+(i+1)%n
            faces.append((a,b,b+n,a+n))
    mesh(mat,[p for row in rings for p in row],faces)

def slab(m,p,z,h):
    loft(m,[[(x,y,v) for x,y in p] for v in (z,z+h)])

def rect(x,y,w,d):
    return [(x-w/2,y-d/2),(x+w/2,y-d/2),(x+w/2,y+d/2),(x-w/2,y+d/2)]

def box(m,x,y,z,w,d,h):
    slab(m,rect(x,y,w,d),z,h)

def arc(x,y,r,a=0,b=360,n=32):
    return [(x+r*cos(t),y+r*sin(t)) for t in
            (radians(a+(b-a)*i/n) for i in range(n+1))]

def post(m,x,y,z,r,h,n=10):
    slab(m,arc(x,y,r,n=n)[:-1],z,h)

def beam(m,a,b,w,h=None):
    # Rectangular section along an arbitrary 3D line.
    x,y,z=a
    dx,dy,dz=(b[i]-a[i] for i in range(3))
    l=hypot(dx,dy)
    if l<1e-7:
        box(m,x,y,min(z,b[2]),w,h or w,abs(dz))
        return
    c,s=dx/l,dy/l
    r=(h or w)*.5/hypot(l,dz)
    loft(m,[[(u-s*i*w/2-j*c*dz*r,v+c*i*w/2-j*s*dz*r,t+j*l*r)
             for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]] for u,v,t in (a,b)])

def band(m,left,right,z,h):
    loft(m,[[(a,b,z),(c,d,z),(c,d,z+h),(a,b,z+h)]
            for (a,b),(c,d) in zip(left,right)])

def path(m,points,w,z,h=.07,closed=False):
    for a,b in zip(points,points[1:]+(points[:1] if closed else [])):
        beam(m,(*a,z+h/2),(*b,z+h/2),w,h)

def oval(m,x,y,z,rx,ry,rz,n=18):
    loft(m,[[(x+rx*cos(t)*cos(a),y+ry*sin(t)*cos(a),z+rz*sin(a))
             for t in [i*2*pi/n for i in range(n)]]
            for a in map(radians,[-84,-56,-28,0,28,56,84])])

def gable(x,y,z,w,d,rise,slate=False):
    # Shallow pitches with alternating pantile pans and raised ridge caps.
    main,trim,edge = ('slate','lead','iron') if slate else ('tile','pan','ridge')
    with local(x,y,z):
        for s in [-1,1]:
            beam(main,(0,0,rise),(0,s*d/2,0),w,.64)
            box(edge,0,s*d/2,-.54,w+.35,.55,.76)
            count=int(w/(3.2 if slate else 1.38))
            for i in range(count):
                xx=w*((i+.5)/count-.5)
                beam(trim,(xx,0,rise+.38),(xx,s*d/2,.38),.22,.19)
            for k in range(1,5):
                box(edge,0,s*d*k/10,rise*(1-k/5)+.3,w,.13,.1)
        box(edge,0,0,rise+.16,w+.8,.86,.82)
        for s in [-1,1]:
            for t in [-1,1]:
                beam(edge,(s*w/2,0,rise+.26),(s*w/2,t*d/2,.22),.52,.54)
            # end wall
            loft('ivory',[[(a,b,h) for a,b in rect(s*(w/2-1.48),0,.6,dd)]
                          for dd,h in [(d-1,-.45),(.2,rise-.1)]])

def pavilion(x,y,z,w,d,rise,span=.5,flare=1.25):
    # Curved eaves with upturned corner ridges on all four slopes.
    with local(x,y,z):
        def at(i,t,k):
            v=(1-k)*(1-k)
            a,b=rect(0,0,w*(1-k)+span*k,d*(1-k)+.22*k)[i]
            c,e=rect(0,0,w*(1-k)+span*k,d*(1-k)+.22*k)[(i+1)%4]
            return a+(c-a)*t,b+(e-b)*t,rise*(.6*k+.4*k*k)+flare*v*(2*t-1)**6
        for i in range(4):
            n=max(6,int((w if i%2==0 else d)/1.1))
            for j in range(n):
                for k in range(4):
                    face=[at(i,t,u) for t,u in [(j/n,k/4),((j+1)/n,k/4),((j+1)/n,(k+1)/4),(j/n,(k+1)/4)]]
                    # Separate terracotta pans interlock without coincident edges.
                    lift=.035*((j%3)+3*(k%2)+6*(i%2))
                    loft('tile' if j%3 else 'pan',[[(a,b,h-.58+lift) for a,b,h in face],
                                                   [(a,b,h+lift) for a,b,h in face]])
                    if j==0:
                        beam('ridge',face[0],face[3],.56,.61)
                    for f in (.25,.75):
                        a,b,c=at(i,(j+f)/n,k/4)
                        p,q,r=at(i,(j+f)/n,(k+1)/4)
                        beam('pan',(a,b,c+lift+.045),(p,q,r+lift+.054),.144,.16)
                beam('ridge',at(i,(j-.04)/n,0),at(i,(j+1.04)/n,0),.66)
                a,b,h=at(i,j/n,0)
                c,e,g=at(i,(j+1)/n,0)
                beam('soffit',(a,b,h-.62),(c,e,g-.62),.56,.54+.034*(j%2))
        box('ridge',0,0,rise,span+.9,.82,.8)
        post('ridge',0,0,rise+.27,.46,.55)
        post('soffit',0,0,rise+.81,.116,.96)
        oval('brass',0,0,rise+1.37,.225,.225,.2,8)

def glazing(x,y,z,w,h,front=1,fine=True):
    box('frame',x,y,z,w,.39,h)
    mat=pick(['glass','aqua','winlit','shade','glass','winlit'])
    box(mat,x,y+.16*front,z+.21,w-.4,.18,h-.42)
    for f in ([-.24,0,.24] if fine else [0]):
        box('sash',x+f*w,y+.27*front,z+.12,.13,.12,h-.24)
    box('sash',x,y+.26*front,z+h*.70,w-.16,.13,.14)
    box('ivory',x,y+.18*front,z-.1,w+.34,.69,.26)

def school(w,d,floors,bays,kind='class',roof=True):
    fh=7.25 if kind!='dorm' else 6.6
    h=floors*fh
    deep=4.2 if kind=='main' else 3.65
    y=d/2
    bay=w/bays
    box('plinth',0,0,0,w+1,d+1,.8)
    box('plaster',0,-deep/2,.42,w,d-deep,h-.22)
    for i in range(floors):
        z=i*fh
        box('ivory',0,0,z+.12,w+.66,d+.8,.57)
        box('ivory',0,y-.58,z+fh-.65,w+.62,1.18,.94)
        box('plinth',0,-y-.25,z+fh-.3,w+.4,.4,.32)
        if i:
            box('ivory',0,y-.48,z+.56,w,.54,1.33)
            box('rail',0,y-.48,z+1.9,w,.68,.24)
            box('ivory',0,y-.48,z+2.15,w,.72,.23)
        for j in range(bays):
            a=bay*(j+.5)-w/2
            if j%3==1:
                box('frame',a-1.4,y-deep+.16,z+.6,2.55,.35,5.16)
                box('door',a-1.4,y-deep+.35,z+.68,2.17,.14,4.8)
                box('aqua',a-1.4,y-deep+.46,z+3.32,1.74,.12,1.82)
                glazing(a+1.6,y-deep+.1,z+2.08,bay*.34,3.56)
            else:
                glazing(a,y-deep+.1,z+2.08,bay*.79,3.66)
                # Subtle exterior white AC outdoor unit with dark fan grille on upper-floor bays
                if i>0 and j%3==2:
                    box('ivory',a+bay*.28,y-deep+.42,z+.78,1.25,.58,.92)
                    post('iron',a+bay*.28,y-deep+.72,z+1.24,.28,.06,8)
            glazing(a,-y-.1,z+2,bay*.72,3.75,-1,kind=='main')
        for s in [-1,1]:
            for t in [-1,1]:
                box('glass',s*(w/2+.06),t*d*.175-1,z+2.03,.24,3.25,3.5)
                box('sash',s*(w/2+.2),t*d*.175-1,z+2.03,.15,.2,3.5)
                box('ivory',s*(w/2+.25),t*d*.175-1,z+1.86,.56,3.67,.28)
            box('ivory',s*(w/2-.5),y-deep/2,z+.54,.96,deep,1.78 if i else .36)
    for j in range(bays+1):
        x=(w-.94)*(j/bays-.5)
        box('ivory',x,y-.52,0,1.14,1.27,h+.4)
        box('plinth',x,y-.52,0,1.45,1.55,1.07)
        if kind=='main':
            for i in range(1,floors+1):
                box('ivory',x,y-.52,i*fh-.85,1.62,1.63,.68)
    for s in [-1,1]:
        post('lead',s*(w/2-.85),-y-.56,.1,.25,h,7)
    box('ivory',0,0,h,w+1.6,d+1.65,.81)
    box('soffit',0,0,h+.81,w+1.1,d+1.3,.42)
    if roof:
        gable(0,0,h+1.36,w+2.9,d+3,3.35 if kind=='main' else 3.08)
    return h

def stairs(x,y,z,w,n,rise=.35,run=.65):
    for i in range(n):
        box('step',x,y+i*run,z,w,run+.01,(n-i)*rise)

# Sign geometry is created in the same local frames as its supports.
signs=[]
def sign(name,words,x,y,z,size,pitch,vertical=False,color='e5b862',turn=0):
    t=atan2(origin[4],origin[3])*180/pi+turn
    signs.append((zone,name,words,world(x,y,z),size,pitch,vertical,color,t))

def sign_geometry(groups):
    contours=json.loads((ROOT/'facade_type.json').read_text())
    contours.update(json.loads((ROOT/'inscription.json').read_text()))
    def inside(p,loop):
        x,y=p
        return sum((a>y)!=(b>y) and x<u+(v-u)*(y-a)/(b-a)
                   for (u,a),(v,b) in zip(loop,loop[1:]+loop[:1]))%2
    for char in sorted(set(''.join(s[2] for s in signs))):
        solids=[]
        holes=[]
        for loop in contours[str(ord(char))]:
            points=[(x-500,500-y) for x,y in loop]
            if points[0]==points[-1]:
                points.pop()
            area=sum(x*v-y*u for (x,y),(u,v) in zip(points,points[1:]+points[:1]))
            if area<0:
                solids.append((points,[]))
            else:
                holes.append(points)
        for h in holes:
            for p,cuts in solids:
                if inside(h[0],p):
                    cuts.append(h)
                    break
        parts=[f'extrude2d({p},54,holes={cuts})' for p,cuts in solids]
        yield f'_cn{ord(char)} = join([{", ".join(parts)}]) | rot(90,0,0)'
    for area,name,words,(x,y,z),size,pitch,vertical,color,t in signs:
        pieces=[]
        for i,ch in enumerate(words):
            a=(i-(len(words)-1)/2)*pitch*.001
            dx,dz=(0,-a) if vertical else (a,0)
            pieces.append(f'_cn{ord(ch)} | scale({size/1000000:.10f}) | move({dx},0,{dz})')
        groups[area].append(name)
        em = ', emissive="#ff2e1f", emission_strength=(3.5 if night_mode==1 else 1.4)' if 'GateLed' in name else ''
        yield (f'{name} = join([{", ".join(pieces)}]) | rot(0,0,{-t}) | '
               f'move({(x-CX)*.001},{(CY-y)*.001},{(z+BASE)*.001}) | '
               f'mat("letter",color="#{color}",metallic=.38,roughness=.32{em})')

def flat_roof(w,d,h,trim='coral',rim=1.18):
    box('roof',0,0,h,w+.45,d+.55,.41)
    for s in [-1,1]:
        box('ivory',0,s*(d/2-.21),h+.27,w,.53,rim)
        box('ivory',s*(w/2-.24),0,h+.29,.55,d-.53,rim)
        beam(trim,(0,s*(d/2-.73),h+rim+.4),(0,s*(d/2+1.35),h+.56),w+2.52,.32)
        beam(trim,(s*(w/2-.73),0,h+rim+.4),(s*(w/2+1.35),0,h+.56),d+2.52,.31)
        box('ivory',0,s*(d/2+1.21),h+.16,w+2.72,.38,.46)
    for i in range(1,int(w/7)):
        box('joint',-w/2+7*i,0,h+.41,.083,d-1.1,.027)
    for side in [-1,1]:
        box('joint',0,side*d*.22,h+.41,w-1.2,.078,.028)

def rail_panel(x,y,z,w):
    # Recessed railings behind the parabolic solid white spandrels
    sections=[]
    for k in range(17):
        u=k/8-1
        a=x+u*w*.5
        sections.append([(a,y+v,z+h) for v,h in
                         [(-.22,0),(.22,0),(.22,.33+1.49*u*u),(-.22,.33+1.49*u*u)]])
    loft('ivory',sections)
    box('ivory',x,y,z+1.74,w+.07,.62,.36)
    for k in range(1,12):
        u=k/6-1
        box('baluster',x+u*w*.5,y-.13,z+.22,.068,.085,1.56)

def teaching_front(w,d,title,center):
    fh=7.32
    y=d/2
    mid=10.45
    bay=(w-mid)/12
    box('plinth',0,0,0,w,d,.76)
    # Real central opening, not a solid block behind the stage.
    for s in [-1,1]:
        box('plaster',s*(w+mid)/4,-2.28,.5,(w-mid)/2,d-4.56,21.5)
        box('ivory',s*(mid/2-.26),-2.14,0,.54,d-4.28,22.18)
        for j in range(7):
            a=s*(mid/2+bay*j)
            box('ivory',a,y-.5,0,.97,1.16,22.3)
            box('plinth',a,y-.5,0,1.09,1.24,.83)
            if j in (2,6):
                post('drain',a+.33*s,y+.22,.37,.171,22.24,8)
            if j==6:
                break
            a+=s*bay*.5
            for i in range(3):
                h=i*fh
                if i:
                    rail_panel(a,y-.51,h+.39,bay-.77)
                if j%3==1:
                    box('navy',a,y-4.45,h+.52,2.24,.22,5.17)
                    box('shade',a,y-4.27,h+4.73,1.93,.16,.78)
                    box('brass',a+.79,y-4.29,h+2.69,.18,.23,.17)
                    box('frame',a+1.61,y-4.37,h+5,.87,.15,.42)
                else:
                    glazing(a,y-4.44,h+2.07,bay*.73,3.58)
                    for k in range(-4,5):
                        box('grille',a+k*.44,y-4.03,h+2.1,.055,.09,3.49)
                    box('grille',a,y-4,h+3.82,4.12,.087,.077)
                glazing(a,-y-.07,h+2.08,bay*.71,3.58,-1,False)
    for i in range(4):
        h=i*fh
        if center and i==1:
            for s in [-1,1]:
                box('ivory',s*(w+mid)/4,0,h,(w-mid)/2,d+.41,.54)
            box('step',0,-2.32,h,mid,15.48,.54)
        else:
            box('ivory',0,0,h,w+1.1,d+.41,.54)
        if i:
            if center and i==1:
                for s in [-1,1]:
                    box('ivory',s*(w+mid)/4,y-.51,h-.41,(w-mid)/2,1.07,.81)
            else:
                box('ivory',0,y-.51,h-.41,w+1,1.07,.81)
                box('ivory',0,y+.79,h-.04,mid+.6,2.84,.53)
            box('frame',0,-y,h-6.72,mid,.29,5.9)
            for k in range(-4,5):
                box('sash',k*1.09,-y+.19,h-6.72,.1,.12,5.85)
    for s in [-1,1]:
        box('ivory',s*mid/2,y+1.67,fh,.68,.79,15.3)
        beam('ivory',(s*mid/2,y,fh*2-2.2),(s*mid/2,y+1.8,fh*2-.2),.62)
    box('ivory',0,y+1.78,14.66,mid+.72,.83,3.21)
    box('mahogany',0,y+2.224,15.42,mid-.35,.12,1.97)
    sign({'鸿文楼':'HongwenName','胜文楼':'ShengwenName','腾文楼':'TengwenName','汇文楼':'HuiwenName'}[title],title,0,y+2.277,16.4,1.86,3.15)
    flat_roof(w+1,d,22.39)
    box('ivory',0,y+1.3,22.07,mid+2.6,4.37,.52)
    beam('coral',(0,y-.72,24.14),(0,y+3.41,22.71),mid+2.74,.33)
    for j in range(round(w/.62)):
        x=-w*.5+.31+j*.62
        beam('coral',(x,y-.72,24.14),(x,y+1.37,23.13),.088,.118)
    if center:
        for s in [-1,1]:
            for a in (10.8,17.88,24.96,32.04):
                for dx in [-.76,.76]:
                    box('baluster',a*s+dx,5,22.76,.1,.1,4.98)
                    beam('baluster',(a*s+dx,3.1,22.69),(a*s+dx,5,26.72),.1)
            sign('MottoWest' if s<0 else 'MottoEast','爱我犹中' if s<0 else '报效祖国',
                 21.42*s,5.04,26.71,3.28,7.08,False,'c48320')
    # Small tiled lanterns on each roof, taller at the centre
    with local(0,5.26,22.71,0,1 if center else .78):
        tall=5.48 if center else 3.52
        box('ridge',0,0,0,12.2,9.23,.45)
        for s in [-1,1]:
            for t in [-1,1]:
                box('rose',s*5.38,t*3.91,.23,.89,.89,tall)
                beam('rose',(s*5.38,t*3.91,tall-1.66),(s*3.87,t*3.91,tall),.65,.88)
            box('rose',0,s*3.9,tall-.4,11.69,.92,.94)
            box('rose',s*5.38,0,tall-.34,.91,8.02,.87)
        pavilion(0,0,tall+1.02,14.39,11.29,4.17,.7,.7)

def main_hall():
    global zone
    zone='Assembly'
    with local(449,593,.27,-1):
        for x,w,title in [(-92,80,'腾文楼'),(0,84,'鸿文楼'),(92,80,'汇文楼')]:
            with local(x,0):
                teaching_front(w,20,title,x==0)
                if x:
                    stairs(0,12.44,0,10.4,3,.22,.58)
                    gable(0,1,22.96,9,9,1.72)
        for side in [-1,1]:
            with local(47*side,0):
                for k in range(3):
                    box('ivory',0,0,7.32*k,9.91,19.84,.6)
                    if k:
                        rail_panel(0,9.46,7.32*k+.56,9.45)
                        box('ivory',0,-9.46,7.32*k+.56,9.45,.54,2)
                box('roof',0,0,15.24,8.94,17.91,.21)
            # Continuous sloped green grass embankments + stone retaining curb flush with north edge of red track!
            # Cleanly broken only at the bowed rostrum (±20.5) and the two wing entrance stairs (±92 ± 6.2)
            for cx,cw in [(53.5,64.0),(116.5,36.0)]:
                with local(cx*side,15.6):
                    # Sloped green grass bank from building terrace (y=-4.8, z=1.65) down to track edge (y=+5.4, z=0.32)
                    loft('lawn',[[(a,b,z) for a,b in rect(0,v,w,d)] for z,v,w,d in
                                [(0.15,0.4,cw,10.2),(1.65,-2.0,cw-.6,5.2)]])
                    # Crisp white stone retaining curb & drainage channel along the track edge (y=+5.6)
                    box('step',0,5.55,.15,cw+.4,.75,.55)
                    box('iron',0,6.1,.15,cw+.2,.45,.18)
                    # Low stainless-steel terrace handrail along top of embankment
                    box('silver',0,-4.4,2.85,cw-1.0,.12,.12)
                    for k in range(max(2,int(cw/8))):
                        px=-cw/2+4+k*8
                        post('silver',px,-4.4,1.6,.08,1.28,6)
            # Compact ornamental trees planted cleanly along the green embankment (zero step/column clipping!)
            for tx in (31,42,56,70,108,122):
                tree(tx*side,15.2,rand(2.2,2.75),1.35)
        sign('SchoolSpirit','团结文明',132.01,2.27,13.14,2.19,3.3,True,'45382e',-90)
        sign('SchoolSpiritB','科学进取',132.01,-1.51,11.24,2.19,3.3,True,'45382e',-90)
        # Generously bowed white-tiled rostrum sitting FLUSH on the north edge of the red running track (per 2021_stage.jpg!)
        rows=[]
        for i in range(51):
            u=i/25-1
            x=14.4*u
            y=23.2-2.65*u*u
            rows.append([(x,10.1,0),(x,y,0),(x,y,2.93),(x,10.1,2.93)])
            box('joint',x,y,0,.033,.055,2.98)
            if abs(u)<.445 or .72<abs(u)<.91:
                box('shade',x,y-.03,1.84,.58,.24,.9)
                if i%2==0:
                    box('mahogany',x,y+.045,1.86,.16,.14,.84)
        loft('porcelain',rows)
        loft('coral',[[(x,y+.15,z*.115+2.91) for x,y,z in row] for row in rows])
        for i in range(1,6):
            band('joint',[(row[1][0],row[1][1]) for row in rows],[(row[1][0],row[1][1]+.051) for row in rows],i*.49,.034)
        for s in [-1,1]:
            # Silver folding security gates flanking the central stair entrance
            for k in range(4):
                gx=s*(6.0+k*.58)
                box('silver',gx,9.85,3.2,.08,.12,3.4)
            box('silver',s*6.88,9.85,6.55,2.0,.14,.12)
            box('silver',s*6.88,9.85,4.9,2.0,.12,.10)
        for s in [-1,1]:
            stairs(s*17.12,12.25,0,5.74,11,.294,.65)
            beam('silver',(s*14.28,12.25,5.15),(s*14.28,19,2.04),.16)
            for j in range(6):
                post('silver',s*14.28,12.25+j*1.29,2.9-j*.6,.088,2.29,7)
            box('porcelain',s*9.27,10.45,3.15,7.6,2.91,4.75)
            for j in range(23):
                box('step',s*(5.73+j*.31),11.924,3.2,.046,.06,4.61)
            beam('silver',(s*5.34,7.6,9.79),(s*5.34,14.95,5.19),.16)
            for j in range(6):
                post('silver',s*5.34,7.6+j*1.41,7.66-j*.89,.097,2.2,7)
        stairs(0,5.86,3.21,10.67,16,.29,.58)
        for x in range(-12,13,2):
            if x:
                post('ridge',x,18.26,3.23,.56,.86)
                ph=rand(0,pi)
                for k in range(6):
                    t=ph+2*pi*k/6
                    r_leaf=rand(.58,.82)
                    beam('jade' if k%2 else 'leaf',(x,18.26,4),(x+r_leaf*cos(t),18.26+r_leaf*sin(t),rand(4.85,5.25)),.24,.11)
        post('step',0,19.46,3.21,.77,.63)
        post('silver',0,19.46,3.44,.16,23.99,12)
        # Flagpole halyard rope & top pulley ring
        post('ivory',.24,19.46,3.9,.035,23.2,6)
        post('brass',0,19.46,27.05,.28,.12,10)
        oval('brass',0,19.46,27.5,.43,.43,.5,8)
        def cloth(x,v,d=0):
            return x*.69,19.46+.26*sin(.98*x)+d,26.95-.076*x+.13*sin(1.25*x)-v*.69
        loft('flag',[[cloth(i*.3,v,d) for d,v in [(-.07,6),(.07,6),(.07,0),(-.07,0)]]
                     for i in range(31)])
        for x,v,r in [(1.5,1.5,.9),(3,.6,.3),(3.6,1.2,.3),(3.6,2.1,.3),(3,2.7,.3)]:
            angle=-pi/2 if r>.5 else atan2(1.5-v,1.5-x)
            def tip(j):
                t=angle+pi*.2*j
                scale=r*(.382 if j%2 else 1)
                return x+scale*cos(t),v+scale*sin(t)
            vertices=[cloth(*tip(j),d) for d in (.054,.129) for j in range(10)]
            vertices.extend([cloth(x,v,.054),cloth(x,v,.129)])
            faces=[]
            for j in range(10):
                k=(j+1)%10
                faces.extend([(j,k,k+10,j+10),(20,k,j),(21,j+10,k+10)])
            mesh('star',vertices,faces)

def gate():
    global zone
    zone='Entrance'
    with local(668,780,.44,-26):
        # East gate in the first ten seconds of the 2021 aerial film.
        box('ashlar',-20,0,0,5.4,5.4,20.16)
        for i in range(4):
            z=4.71+i*3.06
            x=-17.3+i*1.78
            box('ashlar',x+.84,0,z,1.82,5.38,19.94-z)
            box('ivory',x+.02,2.75,z-3.05,.34,.18,3.27)
            box('ivory',x+.88,2.76,z,1.98,.16,.32)
        box('ashlar',-3,0,16.27,39.4,5.35,4.36)
        box('ivory',-1.73,2.72,16.14,24.56,.13,.33)
        box('iron',-.2,0,13.13,22.42,4.84,3.15)
        box('shade',-.2,2.45,13.41,21.71,.13,2.51)
        # Glowing red LED motto display across the East Gate electronic screen!
        sign('GateLedLeft','团结文明',-5.2,2.58,14.68,1.35,2.15,False,'ff2a1f')
        sign('GateLedRight','科学进取',4.8,2.58,14.68,1.35,2.15,False,'ff2a1f')
        for j in range(4):
            beam('ivory',(9.16+1.36*j,2.76,16.33),(12.64+1.36*j,2.76,20.51),.18,.48)
            box('ivory',-20,2.74,.68+j*.71,5.45,.19,.29)
        for j in range(11):
            box('joint',-22.4+j*3.58,2.68,16.32,.04,.055,4.21)
        for j in range(8):
            box('joint',-20,2.71,1.96+j*1.95,5.32,.04,.043)
        for j,x in enumerate([-21.22,-20.05,-18.88]):
            box('brass' if j==0 else 'lead',x,2.79,5.4,.98,.24,5.31)
            for h in range(9):
                box('frame',x,2.93,5.92+.48*h,.43,.12,.19)
        # Approximate school badge silhouette, not a fabricated emblem texture.
        for s in [-1,1]:
            beam('blue',(-19.1,2.98,15.4),(-19.1+s*1.99,2.98,13.74),.31,.87)
            beam('emerald',(-19.1,2.98,12.61),(-19.1+s*2.05,2.98,13.75),.35,.88)
        box('aqua',-19.1,2.93,13.39,3.44,.25,.63)
        post('silver',11.84,.17,0,.61,16.57,14)
        post('silver',13.78,.17,0,.52,16.57,14)
        box('tablet',21,-.85,0,13.82,10.83,10.34)
        box('plinth',21,-.85,0,14,10.98,1.04)
        glazing(22.68,4.63,3.51,5.84,4.75)
        glazing(17.39,4.63,3.51,3.66,4.62)
        box('glass',28,-.85,2.86,.29,8.99,5.66)
        for x in range(15,28):
            box('sash',x,4.97,3.47,.093,.094,4.85)
        for y in range(-5,4):
            box('sash',28.17,y,2.86,.11,.13,5.73)
        box('ivory',19.73,-.23,9.98,20.23,13.51,.42)
        box('ashlar',19.73,-.23,10.38,20.02,13.28,2.34)
        box('ivory',19.73,-.23,12.72,20.24,13.49,.31)
        # Narrow, separate name stele above the canopy
        box('tablet',22.28,-1,13.02,4.79,2.2,14.93)
        for s in [-1,1]:
            post('tablet',22.28+s*2.35,-1,13,.98,14.98,14)
        for j in range(7):
            box('joint',22.28,.117,13.38+j*2.23,4.91,.043,.034)
        sign('school_name','上犹中学',22.28,.091,20.58,3.41,3.58,True,'ce9d4c')
        for x in [-39,-29.78]:
            box('mahogany',x,0,2.34,9.04,1.26,5.28)
            box('step',x,.64,2.94,8.21,.18,4.16)
            box('ivory',x,.75,3.29,7.78,.09,3.36)
            # Campus poster header bar & framed multi-column notice cards (replaces blank grey panel)
            box('flag',x,.81,6.05,7.4,.06,.52)
            for px,pcol in [(-2.4,'blue'),(0,'apricot'),(2.4,'emerald')]:
                box(pcol,x+px,.81,4.25,2.05,.06,2.1)
                box('ivory',x+px,.84,4.45,1.65,.04,1.3)
            for s in [-1,1]:
                post('iron',x+3.46*s,0,0,.24,2.49)
        for x in [-41,-34,-27,-20,-14,13,18,25,31]:
            post('ashlar',x,8,0,.82,.37)
            oval('step',x,8,1.03,1.06,1.06,1.01,12)
        # Two retractable grilles with metal scissor links
        for side,n in [(-1,8),(1,6)]:
            for i in range(n):
                x=(16.8 if side<0 else 11.1)*side-side*1.18*i
                box('silver',x,0,.27,.23,.7,3.64)
                box('iron',x,0,.07,.45,.72,.52)
                box('silver',x,0,3.8,1.12,.85,.35)
                for e in [-1,1]:
                    beam('silver',(x,.36,2.1+e*1.5),(x-1.18*side,.36,2.1-e*1.5),.13)
            box('lead',x-side*.96,0,.08,1.3,1.31,4.21)
            box('flag',x-side*.96,.68,2.48,.92,.1,1.33)

# sRGB colour, microfacet roughness, metalness
palette = {
    'coral':'d67c73','roof':'625c59','rose':'a95854','grille':'8a9799','baluster':'6c767a',
    'teal':'244d49','canopy':'607f8b','drain':'a85c54','porcelain':'e3dfd4','mahogany':'7d3027','navy':'183350',
    'bronze':'664837','brickred':'bd624d','apricot':'e7cd96','cream':'efe4ce',
    'plaster':'e1dfce','ivory':'f5f3e9','step':'d3cebf','plinth':'a5aaa6',
    'tile':'943727','pan':'b44730','ridge':'813024','soffit':'64332b',
    'slate':'454e55','lead':'687681','iron':'303d47','shade':'203340',
    'glass':'315366','aqua':'59818a','door':'50696b','sash':'b9c8c8',
    'frame':'3b4c56','rail':'65847f','flag':'e31a14','lacquer':'a6221c',
    'silver':'ced8df','brass':'e3b05b','ashlar':'a9a9a5','joint':'686866',
    'star':'ffcd20','azalea':'ca5450','flower':'f5c17d','tablet':'d3d1c7','paving':'c7c3b7','paint':'fbf6e3','asphalt':'505960',
    'run':'b24332','redcourt':'ca7256','emerald':'397e68','blue':'47789e',
    'grass':'86a339','turf':'41692f','lawn':'5f8040','pond':'366c62',
    'earth':'394e33','bark':'624934','hedge':'426238','goldleaf':'83983f',
    'pine':'183d2a','jade':'315636','leaf':'41733e','fern':'60833c',
    'moss':'385f30','fir':'214633','laurel':'416631','cedar':'275030',
    'lamp_glow':'fff4d6','winlit':'315366',
}
def material(m):
    metal={'silver':.75,'brass':.86,'lead':.42,'rail':.35,'sash':.42,'iron':.38}
    rough={'silver':.29,'brass':.31,'glass':.19,'aqua':.21,'winlit':.19,'shade':.33,'pond':.07,'lamp_glow':.15}
    args=f'color="#{palette[m]}", roughness={rough.get(m,.81)}, metallic={metal.get(m,.0)}'
    if m in ('aqua','glass','shade','winlit'):
        args+=', clearcoat=0.44'
    if m=='pond':
        args+=', clearcoat=0.88'
    if m=='lamp_glow':
        args+=', emissive="#ffcf78", emission_strength=(9.5 if night_mode==1 else 0.0)'
    if m=='winlit':
        args+=', emissive="#ffbc62", emission_strength=(2.4 if night_mode==1 else 0.0)'
    if m in ('ashlar','plaster','tile','paving','asphalt','ivory','pan','step','run','turf','grass','lawn'):
        col=palette[m]
        alt=''.join(f'{round(int(col[i:i+2],16)*.91):02x}' for i in (0,2,4))
        args+=f', color2="#{alt}", shader="noise", scale=520, rough_var=0.08'
    if m in ('cedar','jade','leaf','fir','pine','moss','fern','laurel','goldleaf','hedge'):
        col=palette[m]
        alt=''.join(f'{round(int(col[i:i+2],16)*.69):02x}' for i in (0,2,4))
        args+=f', color2="#{alt}", shader="noise", scale=880, bump=.007'
        return f'smooth(angle=54) | mat("foliage", {args})'
    return f'mat("campus", {args})'

def lettering():
    chars=json.loads((ROOT/'inscription.json').read_text())
    out=[]
    for i,code in enumerate([19978,29369,20013,23398]):
        polys=[]
        for loop in chars[str(code)]:
            p=[(int(x)-500,500-int(y)) for x,y in loop]
            if p[0]==p[-1]:
                p.pop()
            polys.append(p)
        hole=',holes='+str(polys[1:]) if i==2 else ''
        parts=[f'extrude2d({p}, 47{hole})' for p in (polys[:1] if i==2 else polys)]
        out.append(f'_glyph{i} = join([{", ".join(parts)}]) | rot(90,0,0)')
    # The lintel is one vector inscription. Counter edges wind opposite to the exterior.
    latin=[]
    for loop in chars['lintel']:
        p=[(x-7225,548-y) for x,y in loop]
        if p[0]==p[-1]:
            p.pop()
        if sum(x*v-y*u for (x,y),(u,v) in zip(p,p[1:]+p[:1]))<0:
            latin.append([p,[]])
        else:
            latin[-1][1].append(p)
    pieces=[f'extrude2d({p},78,holes={holes})' for p,holes in latin]
    out.append('_lintel = join(['+', '.join(pieces)+']) | rot(90,0,0)')
    out.append('gate_letters = _lintel | scale(.00000174) | move(-.0048,-.00266,.01853) | rot(0,0,26) | move(.252,-.214,.02844) | mat("ink",color="#e4dac0",metallic=.35,roughness=.3)')
    out.append('plaque_name = join(['+', '.join(f'_glyph{i} | scale(0.000012) | move({(i-1.5)*.016:.6f},-.3596,.016)' for i in range(4))+']) | mat("brass",color="#edc17c",roughness=.34)')
    return out

def write_scene():
    lines=['# Generated by build_campus.py. Rebuild out/campus on a fresh checkout.',
           'cam_mode = 0','for_glb = 0','night_mode = 0']
    groups=defaultdict(list)
    for (area,m),(v,f) in sorted(meshes.items()):
        name=area+'_'+m
        with (CACHE/(name+'.obj')).open('w',encoding='ascii') as file:
            file.writelines(f'v {x-CX:.5f} {CY-y:.5f} {z+BASE:.5f}\n' for x,y,z in v)
            file.writelines('f '+' '.join(map(str,face))+'\n' for face in f)
        lines.append(f'{name} = load("out/campus/{name}.obj", yup=false) | scale(0.001) | {material(m)}')
        groups[area].append(name)
    lines+=lettering()
    groups['Entrance'].append('gate_letters')
    lines.extend(sign_geometry(groups))
    lines.extend(f'group("{area}",{json.dumps(names)})' for area,names in groups.items())
    lines.append((ROOT/'studio.inc').read_text(encoding='utf-8-sig'))
    (ROOT/'scene.pipe').write_text('\n'.join(lines),encoding='utf8')
    print(len(meshes),'meshes,',sum(len(f) for v,f in meshes.values()),'polygons')




def court(x,y,blue=False):
    with local(x,y,0,scale=1 if blue else .873):
        box('redcourt',0,0,0,31.9,56.5,.17)
        box('blue' if blue else 'emerald',0,0,.17,29.4,53,.11)
        def stripe(p,closed=False):
            path('paint',p,.34,.345,.045,closed)
        stripe(rect(0,0,28.3,52),True)
        stripe([(-14.2,0),(14.2,0)])
        stripe(arc(0,0,3.45))
        for s in [-1,1]:
            box('redcourt',0,s*20.45,.28,9.15,11,.06)
            stripe(rect(0,s*20.45,9.15,11),True)
            stripe(arc(0,s*14.95,3.4))
            p=arc(0,0,12.25,0,180,30)
            stripe([(12.25,s*26)]+[(a,s*(23-bb)) for a,bb in p]+[(-12.25,s*26)])
            box('rail',0,27.1*s,.24,1.9,1.95,1.52)
            beam('rail',(0,27.35*s,1.04),(0,26.84*s,6.61),.45)
            beam('rail',(0,26.91*s,6.57),(0,23.5*s,6.57),.38)
            beam('rail',(0,27.1*s,4.3),(0,23.5*s,6.47),.25)
            box('sash',0,23.5*s,5.71,3.6,.17,2.35)
            box('emerald',0,23.37*s,5.91,3.25,.1,1.95)
            box('ivory',0,23.29*s,6.14,1.6,.08,1.17)
            box('emerald',0,23.21*s,6.24,1.31,.08,.9)
            path('flag',arc(0,22.61*s,.51,n=12),.14,6.16,.12)

def court_fence(x,y,w,d,h=5.8,open_side=None):
    # Perimeter ball-stop sports fence with slender posts, top/mid rails and fine mesh bars
    with local(x,y,0):
        sides=[('N',0,-d/2,w,0),('S',0,d/2,w,0),('W',-w/2,0,d,90),('E',w/2,0,d,90)]
        for tag,sx,sy,L,ang in sides:
            if tag==open_side:
                continue
            with local(sx,sy,0,ang):
                n=max(3,round(L/9.5))
                for i in range(n+1):
                    px=-L/2+L*i/n
                    post('emerald',px,0,.15,.16,h,6)
                for hz in (.45,h*.52,h):
                    box('emerald',0,0,hz,L,.14,.14)
                for k in range(1,int(L/1.8)):
                    box('grille',-L/2+k*1.8,0,.45,.045,.045,h-.45)

def floodlight(x,y,ang=0,h=25.5):
    # Stadium high-mast floodlight pole with angled LED light bank
    with local(x,y,0,ang):
        box('plinth',0,0,0,2.2,2.2,1.3)
        post('silver',0,0,1.2,.44,h*.45,10)
        post('ivory',0,0,1.2+h*.43,.32,h*.57,10)
        box('lead',0,0,h+1.0,4.6,.75,.28)
        for row,dz in [(-.35,0),(.35,1.05)]:
            box('lead',0,row*.6,h+1.35+dz,4.2,.52,.22)
            for j in range(-2,3):
                box('iron',j*.92,row*.6+.18,h+1.35+dz,.68,.46,.52)
                box('lamp_glow',j*.92,row*.6+.44,h+1.35+dz,.58,.09,.42)

def pitch():
    global zone
    zone='Athletics'
    with local(478,710,0,-1):
        def stadium(r):
            return arc(75,0,r,-90,90,64)+arc(-75,0,r,90,270,64)
        # Extended north & south 100m straight aprons cleanly tangent to NW curve (zero sharp red corner!)
        slab('run',stadium(90),0,.31)
        box('run',6,-81.5,0,248,27.5,.305)
        box('run',4,78,0,292,24,.30)
        slab('step',[(138,-68),(156,-68),(164,-18)],0,.305)
        slab('step',[(138,68),(164,68),(164,18)],0,.305)
        # White inner drainage curb ring separating track from field
        path('step',stadium(69.5),.72,.31,.07,True)
        for i in range(9):
            r=70.1+2.27*i
            path('paint',stadium(r),.335,.32,.045,True)
            if i<8:
                t=(i*2.27*2*pi)/r
                path('paint',[(75+rr*sin(t),rr*cos(t)) for rr in (r,r+2.25)],.26,.32,.05)
                box('paint',-65+i*.44,-r-1.135,.32,.24,2.23,.06)
                box('paint',-47,-r-1.13,.32,.64,.25,.06)
        # 100m sprint straight finish line right in front of rostrum (x=-29)
        box('paint',-29,-79.2,.325,.55,18.2,.05)
        for i in range(8):
            box('iron',-29,-71.2-i*2.27,.335,.55,1.0,.05)
        # East D-zone: long-jump runway + sandpit (north) & high-jump landing mat (south)
        box('run',120,-42,.31,34,11,.04)
        path('paint',[(103,-45.5),(126,-45.5)],.18,.355,.04)
        path('paint',[(103,-38.5),(126,-38.5)],.18,.355,.04)
        box('paint',124,-42,.36,.55,4.2,.04)
        box('step',134,-42,.32,14.5,8.2,.18)
        box('apricot',134,-42,.36,13.4,7.1,.16)
        # Distance marker flags along the long-jump runway + compact sports scoreboard on west apron
        for fx in [110,118,125]:
            post('ivory',fx,-46.8,.32,.07,1.85,6)
            box('flag',fx+.35,-46.8,1.85,.65,.08,.42)
        with local(-150,-32,.32,90):
            for sx in [-2.6,2.6]:
                post('iron',sx,0,0,.18,5.6,6)
            box('iron',0,0,3.2,6.4,.42,2.8)
            box('shade',0,.22,3.4,5.8,.08,2.2)
            for dx in [-1.6,-.6,.6,1.6]:
                box('flag',dx,.28,4.3,.55,.06,.75)
        box('blue',124,26,.32,12,8.5,1.35)
        box('ivory',124,26,1.67,11.6,8.1,.16)
        for s in [-1,1]:
            post('silver',116.5,26+s*4.8,.32,.14,4.2,6)
        beam('flag',(116.5,21.2,3.6),(116.5,30.8,3.6),.11)
        # West D-zone: shot-put concrete throwing circle + white sector lines
        post('step',-132,0,.32,4.4,.08,24)
        path('paint',arc(-132,0,4.2,n=24),.25,.41,.04)
        path('paint',[(-132,0),(-104,-14)],.22,.36,.04)
        path('paint',[(-132,0),(-104,14)],.22,.36,.04)
        # Two covered team dugouts along the south sideline (facing north toward pitch, keeping rostrum clear)
        for sx in [-38,38]:
            with local(sx,65.8,.32,180):
                box('step',0,0,0,12,3.2,.18)
                for j in [-5.4,0,5.4]:
                    post('iron',j,-1.2,.18,.12,3.2,6)
                    beam('iron',(j,-1.2,3.38),(j,1.3,3.05),.12)
                box('aqua',0,0,3.22,12.2,2.9,.14)
                box('ivory',0,-.65,1.05,10.8,.85,.22)
                for j in [-4.5,0,4.5]:
                    box('iron',j,-.65,.18,.25,.75,.88)
        # 4 corner stadium floodlight masts just outside track apron facing the pitch (SE clear of East Gate)
        for fx,fy,fa in [(-158,-93,-38),(142,-93,38),(-156,93,-142),(114,89,148)]:
            floodlight(fx,fy,fa,26.5)
        for i in range(16):
            box('turf' if i%2==0 else 'grass',-97.5+13*i,0,.32,13,127,.19)
        def white(p,closed=False):
            path('paint',p,.51,.514,.05,closed)
        white(rect(0,0,201,124),True)
        white([(0,-62),(0,62)])
        white(arc(0,0,17.6,n=72))
        post('paint',0,0,.52,.56,.07)
        for s in [-1,1]:
            x=100.5*s
            for a,d in [(32,77),(10.52,35)]:
                white([(x,-d/2),(x-s*a,-d/2),(x-s*a,d/2),(x,d/2)])
            white([(x-s*(21+a),b) for a,b in arc(0,0,17.6,-51,51,25)])
            post('paint',x-21*s,0,.52,.47,.07)
            for t in [-1,1]:
                white([(x-s*a,t*(62-b)) for a,b in arc(0,0,2,0,90,12)])
                post('ivory',x,t*62,.52,.09,3.06,6)
                box('flag',x+.52,t*62,2.92,1.05,.12,.68)
                post('paint',x,t*7,.54,.18,4.72,8)
                beam('paint',(x,t*7,5.23),(x+3.8*s,t*7,.58),.15)
                beam('paint',(x,t*7,.58),(x+3.8*s,t*7,.58),.16)
            for i in range(17):
                beam('sash',(x,-7+i*.875,5.23),(x+3.8*s,-7+i*.875,.58),.052)
            for i in range(7):
                box('sash',x+3.8*s*i/6,0,5.2-4.62*i/6,.055,14,.06)
            box('paint',x,0,5.13,.35,14.33,.35)
    # 2026 registration map: hoops, pickleball and volleyball across the south + ball-stop fences & lights
    for i in range(3):
        court(422+i*28.5,829-i*.82)
    court_fence(450.5,828.2,86.5,51.5,5.4)
    for i in [0,1]:
        with local(507+27.5*i,826,0):
            box('blue',0,0,0,27.2,46,.19)
            for a in [-9,9]:
                path('paint',rect(0,a,23,12),.22,.2,.066,True)
                box('emerald',0,a,.191,7.35,11.62,.039)
                for j in [-1,1]:
                    box('paint',3.72*j,a,.22,.19,12,.06)
                    box('paint',7.68*j,a,.22,7.54,.17,.069)
                    post('iron',0,a+6.6*j,.22,.144,1.94)
                box('ivory',0,a,2.08,.19,13.2,.14)
                for k in range(4):
                    box('frame',0,a,.71+.32*k,.046,13.2,.054)
    court_fence(520.8,826,56,48.5,5.2)
    with local(563,825):
        box('redcourt',0,0,0,26,44,.21)
        path('paint',rect(0,0,18,36),.28,.22,.063,True)
        for s in [-1,1]:
            post('silver',s*10,0,0,.19,5.2)
            box('paint',0,6*s,.24,18,.28,.046)
        box('paint',0,0,5,20,.12,.19)
        for i in range(6):
            box('frame',0,0,3.2+i*.3,20,.068,.067)
    court_fence(563,825,28,46.5,5.2)
    # Court lighting poles along the south courts
    for lx in [408,451,494,548,577]:
        for ly in [802,852]:
            post('silver',lx,ly,.1,.18,9.8,8)
            box('iron',lx,ly,9.9,1.8,.55,.35)
    for x in [253,285]:
        court(x,663,True)
    court_fence(269,663,66,58.5,5.4)
    for lx in [236,269,302]:
        post('silver',lx,634,.1,.18,9.6,8)
        box('iron',lx,634,9.7,1.8,.55,.35)


def observatory():
    # Two frequency subdivisions of each icosahedron face form the silver radome.
    rings=[]
    for s in (1,-1):
        for i in range(5):
            a=2*pi*(i+.25-.25*s)/5
            rings.append((2*cos(a)/5**.5,2*sin(a)/5**.5,s/5**.5))
    rings.extend([(0,0,1),(0,0,-1)])
    faces=[]
    for i in range(5):
        j=(i+1)%5
        faces.extend([(10,i,j),(i,i+5,j),(j,i+5,j+5),(11,j+5,i+5)])
    for _ in range(2):
        split={}
        def midpoint(a,b):
            edge=tuple(sorted([a,b]))
            if edge not in split:
                v=[x+y for x,y in zip(rings[a],rings[b])]
                l=sum(x*x for x in v)**.5
                split[edge]=len(rings)
                rings.append(tuple(x/l for x in v))
            return split[edge]
        new=[]
        for a,b,c in faces:
            i,j,k=midpoint(a,b),midpoint(b,c),midpoint(c,a)
            new.extend([(a,i,k),(i,b,j),(k,j,c),(i,j,k)])
        faces=new
    post('ivory',0,0,0,4.39,4.1,32)
    for a in range(0,360,30):
        with local(0,0,0,a):
            box('aqua',0,4.36,.84,1.06,.19,2.48)
    post('step',0,0,4.1,4.92,.71,32)
    post('silver',0,0,4.81,4.39,1.16,32)
    mesh('silver',[(5.55*x,5.55*y,8.56+5.55*z) for x,y,z in rings],faces)
    # Rooftop circular observation deck railing around observatory base
    path('silver',arc(0,0,7.2,n=28),.14,2.1,.14,True)
    path('silver',arc(0,0,7.2,n=28),.10,1.05,.10,True)
    for a,b in arc(0,0,7.2,n=16)[:-1]:
        post('silver',a,b,0,.11,2.15,6)

def sidetower(x,y,top,w=9):
    box('ivory',x,y,0,w,5.1,top)
    box('frame',x,y+2.56,1,w*.46,.34,top-4.92)
    for k in range(5):
        box('teal',x,y+2.77,k*(top-5)/5+1,w*.445,.13,(top-5)/5-.21)
        h=k*(top-5)/5+1
        for f in (-.11,0,.11):
            box('sash',x+w*f,y+2.86,h,.096,.14,(top-5)/5-.21)
        box('rail',x,y+2.88,h+.72*(top-5)/5,w*.448,.11,.14)
        box('frame',x,y+2.86,h,w*.45,.16,.18)

def academic():
    global zone
    # The flat-roof block below the hillside, with a glass stair core and a radome
    zone='SideHall'
    with local(366,441,1.78,-7.4):
        box('plinth',0,0,-1.9,158,26.4,2.03)
        school(156,25,5,20,roof=False)
        flat_roof(156,25,37.5,'step',1.06)
        sidetower(0,11,39.35,10)
        sign('SideName','思德楼',0,13.55,37.44,2.25,2.95,False,'4e3726')
        with local(0,7.6,38.12):
            observatory()
        for s in [-1,1]:
            x=45*s
            box('ivory',x,10,0,11.54,9,40.52)
            box('cream',x,14.51,0,5.13,.09,35)
            for k in range(5):
                glazing(x,14.59,k*7.14+1.45,3.07,4.71)
            for j in range(4):
                with local(x+1.56*(j-1.5),14.57,37.62,45):
                    box('frame',0,0,0,.75,.4,.69)
            for a in [-3.94,3.94]:
                box('ivory',x+a,10,40.4,.77,6.8,2.85)
            for j in range(2):
                box('joint',x,10,41.76+j*1.43,13.2,10.1,.48)
        stairs(0,14,-1.56,14,6,.34)
    with local(482,428,.27,-7):
        school(64,24,5,8,roof=False)
        flat_roof(64,24,37.5,'step')
        sidetower(19,11,39.17,10)
        sign('ZhixingName','知行楼',19,13.57,37.86,1.69,2.14,False,'5e4532')
    zone='Classrooms'
    with local(446,520,.25,-1):
        school(124,22,5,16,roof=False)
        flat_roof(124,22,37.49,'step')
        for s in [-1,1]:
            sidetower(s*54.5,11,38.75,13)
            a=14.7*s
            box('ivory',a,12.49,0,11,7.3,39.2)
            for k in range(5):
                glazing(a,16.24,k*7.4+1.8,9.72,4.47)
                post('ivory',a,16.37,k*7.4+.14,2.11,1.48,14)
            for j in range(12):
                u=-1+j/6
                v=u+1/6
                beam('step',(a+u*5.36,16.71,35.77-1.83*u*u),
                     (a+v*5.36,16.71,35.77-1.83*v*v),.58,.59)
            box('ivory',a+s*5.51,16.33,0,.61,.98,40.08)
        box('ivory',0,12.54,0,18.72,6.23,40.46)
        for k in range(5):
            h=k*7.16
            for x in [-6,6]:
                glazing(x,15.73,h+1.76,4.78,4.34)
            box('navy',0,15.74,h+.62,4.26,.32,5.54)
            for x in [-.31,.31]:
                box('ivory',x,16.03,h+.67,.18,.32,5.54)
            pts=[(x,17.24+1.76*(1-(x/9)**2)) for x in range(-9,10)]
            band('ivory',[(x,15.1) for x,y in pts],pts,h+.14,.5)
            band('coral' if 0<k<4 else 'ivory',[(x,y-.45) for x,y in pts],pts,h+.627,2.19)
            band('step',[(x,y-.49) for x,y in pts],[(x,y+.085) for x,y in pts],h+2.83,.19)
        box('ivory',0,17.29,30.34,18.73,3.54,2.97)
        sign('HoudeName','厚德楼',0,19.05,31.86,2.26,3.32,False,'584435')
        for x in [-9.4,9.4]:
            box('ivory',x,17.34,0,.97,3.73,41.15)
        flat_roof(40,22,39.46)
        box('step',0,-2,37.4,39,17.68,2.22)
        box('coral',0,14.3,39.44,40.58,7.71,.92)
        # Houde grand ground-floor entrance canopy, steps & rooftop stair/HVAC penthouses
        stairs(0,18.2,0,16.5,5,.28,.55)
        box('ivory',0,18.6,6.8,19.4,5.4,.52)
        box('aqua',0,18.6,7.32,18.6,4.8,.16)
        for s in [-1,1]:
            post('ivory',s*8.4,20.6,0,.48,6.8,10)
            box('ivory',s*44,0,37.9,11,9,3.8)
            box('step',s*44,0,41.7,12,10,.45)
        for hx in [-10,-4,4,10]:
            box('plinth',hx,-5,39.8,3.2,4.4,1.9)
            post('lead',hx,-5,41.7,1.05,.25,8)
    zone='Library'
    # Rebuilt to match satellite_z18_raw.png: deep 4F block (w=88, d=33), glazed east-south atrium,
    # horizontal sun-shading louvers, cantilevered entrance canopy, rooftop stair monitor & HVAC,
    # plus west connecting wing toward Shangde Hall.
    with local(342,523,.24,-1):
        school(88,33,4,11,roof=False)
        flat_roof(88,33,30.26)
        # Prominent rooftop central stair/elevator penthouse + skylight monitor + HVAC chillers
        box('ivory',15,-4,30.6,15,12,4.4)
        box('step',15,-4,35.0,16,13,.55)
        box('aqua',15,-4,35.55,11,8,.42)
        box('ivory',-18,-3,30.6,18,9,2.1)
        box('aqua',-18,-3,32.7,16.5,7.5,.45)
        for hx in [-32,-26,-10,28,34]:
            box('plinth',hx,-10,30.6,3.4,4.2,1.8)
            post('lead',hx,-10,32.4,1.1,.24,8)
        # Multi-story architectural glass curtain-wall atrium on the east-south facade
        box('ivory',24,14.8,0,26.5,6.2,31.4)
        box('shade',24,17.65,.8,24.2,.6,29.1)
        box('teal',24,18.02,.9,23.6,.22,28.8)
        for k in range(4):
            hz=k*7.25
            # Visible horizontal floor slab bands + projecting white sun-shading fins
            box('ivory',24,18.42,hz+.25,24.8,1.15,.52)
            box('silver',24,18.78,hz+4.65,24.2,.75,.16)
            box('silver',24,18.78,hz+5.55,24.2,.75,.16)
        for i in range(11):
            mx=12.4+i*2.32
            box('sash',mx,18.22,.85,.18,.38,28.95)
        # Grand cantilevered glass entrance canopy & stone steps
        stairs(24,20.2,0,16,5,.26,.55)
        box('ivory',24,20.8,6.65,18.8,6.2,.44)
        box('aqua',24,20.8,7.09,17.8,5.4,.18)
        for sx in [15.8,32.2]:
            post('silver',sx,23.2,0,.38,6.65,10)
        # Solid east corner marble pylon with vertical 图书馆 sign
        box('ivory',40.8,15.2,0,7.2,6.8,31.6)
        box('coral',40.8,15.2,31.6,7.6,7.2,.45)
        sign('BookName','图书馆',40.8,18.65,24.2,2.76,4.23,True,'57422c')
        # West 3F connecting wing linking Library to Shangde Hall (visible on satellite x=280..312)
        with local(-55,-4,0):
            school(26,20,3,3,roof=False)
            flat_roof(26,20,22.95)
    zone='West'
    # Aligned pixel-for-pixel to sat_west_buildings.png (zero corner collisions, clean y=612 cross road!):
    # (158,492) Hongzhuan 2, (158,532) Hongzhuan 1, (240,504) Shangde Hall,
    # (161,578) West-mid 5F, (256,550) South-of-Shangde 4F, (256,584) Low 3F wing, (188,646) Minxing Hall
    for x,y,w,d,f,n,ang in [(161,578,76,22,5,9,-2),(188,646,78,28,5,9,0),
                            (240,504,80,24,4,9,-2),(158,492,68,18,4,7,-2),
                            (158,532,68,18,4,7,-2),(256,550,92,20,4,10,-2),(256,584,88,18,3,9,-1)]:
        with local(x,y,.1,ang):
            school(w,d,f,n,roof=False)
            flat_roof(w,d,f*7.25+1.25)
            if y==646:
                sign('MinxingName','敏行楼',0,d/2+.03,30.18,1.86,2.64,False,'6e4928')
                box('ivory',0,d/2-.12,28.98,13,.28,2.52)
            if y==504:
                # Shangde Hall: facade sign, entrance portico & two rooftop solar/skylight arrays (per satellite)
                box('ivory',0,d/2-.08,29.1,15,.32,2.8)
                sign('ShangdeName','尚德楼',0,d/2+.12,30.45,1.95,2.75,False,'57422c')
                stairs(0,d/2+2.2,0,12,4,.25,.55)
                box('ivory',0,d/2+1.8,6.4,13.5,3.8,.42)
                for sy in [-5.2,4.8]:
                    for sx in range(-28,29,14):
                        box('plinth',sx,sy,30.6,10.5,4.2,.55)
                        beam('aqua',(sx,sy-1.8,31.15),(sx,sy+1.8,32.65),10.2,.18)
    # Zhihua Hall: open ground floor, eight upper levels and a roof service core
    with local(179,721,.19,-1):
        for j in range(10):
            for s in [-1,1]:
                box('ivory',(j-4.5)*10.64,10.84*s,0,1.28,1.32,8.63)
        box('plaster',0,0,7.93,100,26,53.72)
        box('ivory',0,0,0,19,18,8.03)
        for s in [-1,1]:
            box('brickred',48.82*s,-9.8,0,3.62,7.1,63.52)
            box('brickred',46*s,-13.26,0,8.76,.56,63.61)
            for k in range(8):
                for j in range(15):
                    glazing((j-7)*5.49,13.04*s,9.24+k*6.63,3.65,3.93,s,False)
                box('coral',s*50.11,3.52,7.93+k*6.64,.34,18.55,.27)
                for a in [-1.8,5.44]:
                    box('glass',s*50.06,a,9.41+k*6.63,.21,4,3.58)
        flat_roof(100,26,61.66,'step')
        box('ivory',-19,0,61.96,31,12,5.67)
        box('step',-19,0,67.61,33,14,.63)
        box('brickred',45,13.41,0,8.85,.82,63.49)
        sign('ZhihuaName','智华楼',45,13.8,49.87,3.67,6.47,True)
    # Indoor court & Lecture Hall. Dark slate roof with 2 recessed clerestory skylight bands (per satellite).
    zone='Gym'
    with local(274,757,.25,-1):
        box('step',0,0,0,78,69,18.6)
        box('plinth',0,0,0,79,70,2.9)
        for s in [-1,1]:
            box('lead',0,34.75*s,18.72,80,1.1,.53)
            for i in range(9):
                a=(i-4)*8.56
                glazing(a,34.53*s,11.34,7.59,5.17,s)
                box('ivory',a-4.27,34.64*s,0,1.12,1.8,18.76)
                box('glass',s*39.06,a*.885,10.83,.21,6.2,6.1)
                box('ivory',39*s,a*.885+3.75,0,1.63,.97,18.67)
            box('door',16*s,34.56,0,9,.49,6)
            box('lead',16*s,36.15,6,11,4.2,.47)
        # South Lecture Hall (报告厅) portico & steps
        stairs(0,36.8,0,22,4,.26,.55)
        box('ivory',0,36.5,6.8,24,4.8,.55)
        for sx in [-10.5,-3.5,3.5,10.5]:
            box('ivory',sx,38.4,0,.95,.95,6.8)
        # White perimeter parapet + 3 dark charcoal-slate roof bays + 2 recessed skylight clerestory strips
        for s in [-1,1]:
            box('ivory',0,34.6*s,18.6,80.4,1.2,1.65)
            box('ivory',39.6*s,0,18.6,1.2,70.4,1.65)
        box('slate',0,0,18.6,78.4,68.4,.55)
        for by,bd in [(-22,18),(0,18),(22,18)]:
            box('slate',0,by,19.15,76.5,bd,1.15)
            for k in range(-18,19,2):
                box('lead',k*2.05,by,20.32,.14,bd-.6,.16)
        for cy in [-11,11]:
            box('ivory',0,cy,19.15,74.5,4.2,.85)
            box('aqua',0,cy,20.0,73.2,3.4,.35)
    # SW angled sports equipment / annex building between Gym and south basketball courts (visible on satellite)
    with local(364,838,.2,14):
        box('plinth',0,0,0,66,19,.8)
        box('plaster',0,0,.8,64,17.5,9.2)
        for j in range(-4,5):
            glazing(j*6.8,8.8,3.2,4.4,3.4)
            glazing(j*6.8,-8.8,3.2,4.4,3.4,-1,False)
        flat_roof(64,17.5,10.0,'slate',.85)
        box('slate',0,0,10.42,63,16.5,.45)
    zone='Residence'
    for x,y,w,deg,z,f in [(228,439,89,-8,1.1,5),(372,406,155,-9,6,5),
                          (590,391,101,-4,.4,6),(580,311,99,-15,5,6)]:
        with local(x,y,z,deg):
            box('plinth',0,0,-z-.1,w+4,31,z+.18)
            school(w,25,f,round(w/7.33),'dorm',False)
            if x==372:
                # Xiangyang Court 1: terracotta pitched roof with blue central section (visible on satellite)
                flat_roof(w,25,f*6.6+1.26,'coral')
                gable(-38,0,f*6.6+2.2,74,25.5,3.4)
                gable(38,0,f*6.6+2.2,74,25.5,3.4)
                gable(0,0,f*6.6+2.35,28,25.5,3.6,True)
                box('blue',0,0,f*6.6+4.4,26,22,.45)
            else:
                flat_roof(w,25,f*6.6+1.26,'coral')
                box('ivory',w*.29,-1,f*6.6+1.55,14,12,4.24)
                box('step',w*.29,-1,f*6.6+5.79,15,13,.57)
            for i in range(f):
                box('coral',0,12.98,i*6.6+.47,w,.47,.56)
                box('cream',0,12.84,i*6.6+1.06,w,.43,1.11)
                if i:
                    for j in range(int(w/2.35)):
                        if rand(0,1)<.77:
                            box(pick(['navy','shade','aqua','plinth','ivory','ridge']),2.35*j-w/2+1.1,
                                11.61,i*6.6+3.42,1.27,.26,2.31)
            stairs(0,15.69,-z,12,ceil(z/.38),z/ceil(z/.38))
    zone='Service'
    with local(686,475,.0,-8):
        box('ivory',13,-20,0,64,27,37.6)
        box('ivory',-1,-3,0,37,54,37.58)
        post('ivory',-1,23.91,.03,18.54,37.56,48)
        box('plaster',-19.7,2,0,2.6,16,40.43)
        for i in range(5):
            h=i*7.4
            post('aqua',-1,24,h+1.99,18.9,4.64,48)
            for a,b in arc(-1,24,19.03,0,180,18):
                post('sash',a,b,h+1.94,.143,4.83,6)
            post('ivory',-1,24,h+1.6,19.28,.45,48)
            for s in [-1,1]:
                for j in range(4):
                    glazing(-11+j*15.8,-33.52 if s==-1 else -6.42,h+2,14.88,4.53,s)
                for j in range(3):
                    box('aqua',-1+s*18.55,18-j*11,h+2,.36,10.44,4.52)
        post('step',-1,24,37.6,19.69,1.3,48)
        box('step',13,-20,37.6,66,29,1.3)
        box('step',-1,-3,37.6,39,54,1.3)
        # Subtle roof parapet & skylight monitor on Service Building curved lobby (eliminates blank white roof)
        post('roof',-1,24,38.9,18.2,.18,48)
        box('roof',13,-20,38.9,63,26,.18)
        box('roof',-1,-3,38.9,36,51,.18)
        post('ivory',-1,22,39.05,7.2,1.4,28)
        post('aqua',-1,22,40.45,6.4,.35,28)
        # Champagne-gold 3D sign mounted high on the bright white curved top parapet beam (high contrast!)
        sign('ServiceName','服务大楼',-1,44.1,37.85,2.45,3.5,False,'e5ba62')
        box('ivory',2,-14,38.9,14,19,5)
        box('step',2,-14,43.9,15,20,.5)
        for i in range(4):
            box('plinth',17+6*i,-22,38.9,4,8,2.5)
            post('lead',17+6*i,-22,41.4,1.53,.38)


def road(points,width,z=.16,center=None,sidewalk=0,grates=True):
    # Mitred road with curbs, curbstone joints, optional sidewalks, center markings & stormwater grates
    def offset(distance):
        result=[]
        for i,(x,y) in enumerate(points):
            a,b=points[max(0,i-1)]
            c,d=points[min(i+1,len(points)-1)]
            l=hypot(c-a,d-b)
            result.append((x-(d-b)*distance/l,y+(c-a)*distance/l))
        return result
    a,b=offset(-width/2),offset(width/2)
    band('asphalt',a,b,.01,z)
    for s in [-1,1]:
        k=s*width/2
        band('step',offset(k-.575),offset(k+.575),z,.39)
        if sidewalk>0:
            band('paving',offset(k+s*.55),offset(k+s*(.55+sidewalk)),z,.31)
            band('step',offset(k+s*(.45+sidewalk)),offset(k+s*(.75+sidewalk)),z,.35)
        k-=s*1.36
        band('paint',offset(k-.135),offset(k+.135),z+.02,.05)
    if center=='double':
        for s in [-1,1]:
            band('apricot',offset(s*.36-.13),offset(s*.36+.13),z+.02,.055)
    # Segment-aligned details: dashed centerlines, curbstone block joints, sidewalk seams & flush gutter drain grates
    for (x1,y1),(x2,y2) in zip(points,points[1:]):
        L=hypot(x2-x1,y2-y1)
        if L<1e-3:
            continue
        ang=atan2(y2-y1,x2-x1)*180/pi
        with local(x1,y1,z,ang):
            if center=='dashed':
                for d in range(3,int(L)-2,8):
                    box('apricot',d,0,.02,4.2,.24,.05)
            # Curbstone joints every 6u & sidewalk paver seams
            for d in range(4,int(L)-2,6):
                for s in [-1,1]:
                    box('joint',d,s*width/2,.38,.09,1.18,.04)
                    if sidewalk>0:
                        box('joint',d,s*(width/2+.55+sidewalk/2),.30,.08,sidewalk-.1,.035)
            # Flush stormwater drain grates strictly in the outer gutter (never cutting white edge lines!)
            if grates and L>16:
                for d in range(12,int(L)-8,26):
                    for s in [-1,1]:
                        gy=s*(width/2-.74)
                        box('iron',d,gy,.005,2.0,.62,.025)
                        for g in range(-3,4):
                            box('lead',d+g*.26,gy,.022,.09,.48,.018)
                for d in range(22,int(L)-10,44):
                    post('iron',d,width*.22,.02,1.05,.05,12)
                    post('lead',d,width*.22,.055,.82,.03,12)

def plaza_tile(x,y,w,d,step=8,z=.12,ang=0):
    # Decorative granite-tiled courtyard/intersection apron with subtle dark border & grid seams
    with local(x,y,z,ang):
        box('step',0,0,0,w,d,.14)
        box('paving',0,0,.14,w-1.4,d-1.4,.04)
        for ix in range(1,int(w/step)):
            box('joint',-w/2+ix*step,0,.18,.08,d-1.2,.025)
        for iy in range(1,int(d/step)):
            box('joint',0,-d/2+iy*step,.18,w-1.2,.08,.025)

def round_plaza(x,y,r,z=.14):
    # Concentric two-tone stone medallion plaza (e.g., Alumni Plaza around Confucius statue)
    with local(x,y,z):
        post('step',0,0,0,r,.16,36)
        post('paving',0,0,.16,r-1.8,.05,36)
        post('step',0,0,.21,r*.68,.04,32)
        post('paving',0,0,.25,r*.44,.04,28)
        for k in range(8):
            a=k*pi/4
            beam('joint',(r*.44*cos(a),r*.44*sin(a),.24),(r*.96*cos(a),r*.96*sin(a),.24),.14,.04)

def walkway(points,w=5.2,z=.16):
    # Stone-paved campus pedestrian footpath with raised curbs and paver seams
    for (x1,y1),(x2,y2) in zip(points,points[1:]):
        L=hypot(x2-x1,y2-y1)
        if L<1e-3:
            continue
        ang=atan2(y2-y1,x2-x1)*180/pi
        with local(x1,y1,z,ang):
            box('step',L/2,0,0,L+w*.3,w,.14)
            box('paving',L/2,0,.14,L,w-.9,.04)
            for d in range(3,int(L)-1,4):
                box('joint',d,0,.18,.07,w-.9,.025)

def crosswalk(x,y,ang,w,d=7.2,n=7):
    with local(x,y,.23,ang):
        step=w/max(1,n)
        for i in range(n):
            yy=-w/2+(i+.5)*step
            box('paint',0,yy,.01,d,step*.52,.06)

def speed_bump(x,y,ang,w):
    with local(x,y,.23,ang):
        n=max(4,int(w/1.6))
        seg=w/n
        for i in range(n):
            yy=-w/2+(i+.5)*seg
            box('apricot' if i%2==0 else 'iron',0,yy,.01,1.15,seg-.04,.22)

def street_lamp(x,y,ang,h=12.2):
    # Modern tapered metallic curved-arm LED streetlamp
    with local(x,y,.28,ang):
        post('plinth',0,0,0,.58,.45,8)
        post('iron',0,0,.45,.30,h*.45,8)
        post('silver',0,0,.45+h*.43,.22,h*.57,8)
        beam('silver',(0,0,h+.2),(0,3.2,h+1.35),.18)
        box('iron',0,3.6,h+1.28,1.1,2.1,.28)
        box('lamp_glow',0,3.6,h+1.16,.88,1.75,.14)

def garden_lamp(x,y,h=5.8):
    with local(x,y,.22):
        post('iron',0,0,0,.32,.45,8)
        post('iron',0,0,.45,.15,h-1.1,8)
        post('lamp_glow',0,0,h-.65,.48,.78,10)
        post('iron',0,0,h+.13,.66,.22,10)

def trash_bin(x,y,ang=0):
    with local(x,y,.28,ang):
        box('plinth',0,0,0,2.5,1.1,.15)
        box('blue',-.58,0,.15,1.02,.88,1.75)
        box('emerald',.58,0,.15,1.02,.88,1.75)
        box('silver',0,0,1.9,2.35,.96,.22)
        box('iron',0,-.42,2.12,2.35,.12,.68)
        box('silver',0,0,2.78,2.45,1.08,.14)

def road_sign(x,y,ang,kind='school'):
    with local(x,y,.28,ang):
        post('silver',0,0,0,.13,6.4,8)
        if kind=='school':
            # Yellow school-zone diamond/triangle warning sign
            with local(0,.16,5.8,0):
                box('apricot',0,0,0,1.9,.12,1.9)
                box('iron',0,.07,.15,1.4,.06,1.4)
                box('apricot',0,.11,.15,1.15,.06,1.15)
        else:
            # Multi-blade campus wayfinding signpost
            for hz,dx,col in [(5.6,1.2,'blue'),(4.7,-1.1,'emerald'),(3.8,1.1,'blue')]:
                box(col,dx,0,hz,2.4,.14,.62)
                box('paint',dx,.08,hz,1.8,.05,.18)

def display_kiosk(x,y,ang):
    # Red-framed campus cultural showcase board with framed multi-column poster panels & pitched tile cap
    with local(x,y,.26,ang):
        for sx in [-3.4,3.4]:
            post('iron',sx,0,0,.22,5.6,8)
        box('mahogany',0,0,1.8,7.4,.55,3.6)
        for s in [-1,1]:
            box('ivory',0,.29*s,2.1,6.6,.10,2.9)
            box('flag',0,.35*s,4.45,6.2,.05,.44)
            for px,pcol in [(-2.0,'blue'),(0,'apricot'),(2.0,'emerald')]:
                box(pcol,px,.35*s,2.9,1.75,.05,1.85)
                box('ivory',px,.38*s,3.1,1.35,.04,1.1)
        gable(0,0,5.45,8.2,1.8,.75)

def bus_shelter(x,y,ang):
    # Modern urban bus stop shelter with glass back lightbox, canopy & bench
    with local(x,y,.32,ang):
        box('step',0,0,0,14.5,5.0,.28)
        for sx in [-5.8,0,5.8]:
            post('iron',sx,-1.6,.28,.22,5.6,8)
            beam('iron',(sx,-1.6,5.7),(sx,1.9,5.35),.22)
        box('aqua',0,.15,5.58,13.6,3.8,.18)
        box('silver',0,.15,5.48,13.8,4.0,.14)
        # Back illuminated advertising lightbox
        box('iron',-2.6,-1.45,.8,5.4,.42,3.8)
        box('paint',-2.6,-1.22,1.1,4.8,.08,3.2)
        box('aqua',3.0,-1.45,1.2,4.8,.16,3.4)
        # Waiting bench & bus stop sign post
        box('silver',2.8,-.65,1.1,4.6,.95,.18)
        for sx in [1.1,4.5]:
            box('iron',sx,-.65,.28,.25,.75,.85)
        post('silver',7.6,1.2,.28,.14,6.2,8)
        box('blue',7.6,1.2,5.2,1.3,.18,1.8)
        box('paint',7.6,1.3,5.5,.95,.06,.8)

def car(x,y,ang,col='ivory'):
    with local(x,y,.20,ang):
        box(col,0,0,.48,8.6,3.9,1.58)
        loft('shade',[[(a,b,h) for a,b in rect(-.45,0,l,w)]
                      for h,l,w in [(2.05,5.2,3.55),(3.02,3.6,2.85)]])
        box(col,-.45,0,3.02,3.68,2.92,.16)
        for sx in [-2.6,2.6]:
            for sy in [-1.82,1.82]:
                box('iron',sx,sy,0,1.45,.52,1.32)
        for sy in [-1.25,1.25]:
            box('paint',4.32,sy,1.22,.12,.68,.38)
            box('flag',-4.32,sy,1.22,.12,.68,.38)

def fence(points,picket='iron'):
    for a,b in zip(points,points[1:]):
        dx,dy=b[0]-a[0],b[1]-a[1]
        l=hypot(dx,dy)
        with local(*a,0,angle=atan2(dy,dx)*180/pi):
            box('plinth',l/2,0,.15,l,1.24,1.18)
            for h in [1.4,3.83,4.33]:
                box(picket,l/2,0,h,l,.25,.18)
            for k in range(1,int(l)):
                box(picket,k,0,1.3,.16,.17,3.4)
            for k in range(ceil(l/11)):
                x=k*l/ceil(l/11)
                box('step',x,0,0,1.95,1.87,4.95)
                box('ivory',x,0,4.89,2.3,2.2,.41)

def garden(x,y,w,d):
    box('step',x,y,.09,w+.98,d+.98,.78)
    box('lawn',x,y,.87,w,d,.16)
    for i in [-1,1]:
        box('hedge',x,y+(d/2-1.05)*i,1,w-1.36,1.6,1.35)

def lakeside():
    global zone
    zone='Pond'
    def cross_fence(points,z=1.4):
        for a,b in zip(points,points[1:]):
            span=hypot(a[0]-b[0],a[1]-b[1])
            count=ceil(span/6.4)
            with local(*a,z,atan2(b[1]-a[1],b[0]-a[0])*180/pi):
                box('ivory',span/2,0,1.77,span,.21,.21)
                for i in range(count):
                    left=span*i/count
                    right=span*(i+1)/count
                    box('ivory',left,0,0,.25,.25,2.2)
                    for e in [-1,1]:
                        beam('ivory',(left,0,.98+.62*e),(right,0,.98-.62*e),.12)
    cross_fence([(567,509),(535,509),(535,419),(591,419)],.74)
    cross_fence([(597,419),(641,419),(641,509),(573,509)],.74)
    for x,y in [(570,510),(594,417)]:
        for i in range(4):
            box('step',x,y+i,.06,5.67,1.04,(4-i if x==570 else 1+i)*.398)
    pts=[(594,420),(594,459),(570,471),(570,510)]
    for a,b in zip(pts,pts[1:]):
        beam('soffit',(*a,1.39),(*b,1.39),5.41,.59)
        l=hypot(b[0]-a[0],b[1]-a[1])
        with local(*a,0,atan2(b[1]-a[1],b[0]-a[0])*180/pi):
            for j in range(ceil(l)):
                box('bark',j,0,1.68,.13,5.25,.065)
            for s in [-1,1]:
                cross_fence([(0,2.41*s),(l,2.41*s)],1.72)
                for k in range(0,int(l),6):
                    box('plinth',k,2.41*s,.61,.61,.56,1.02)
    # Campus plaza, figure and low clipped hedge
    with local(611,516,.04):
        post('step',0,0,0,9.76,.48,28)
        box('iron',0,0,.48,6.77,5.1,.47)
        box('rose',0,0,.95,5.87,4.62,2.97)
        box('bronze',0,0,3.92,6.4,4.86,.48)
        loft('bronze',[[(x,y,h) for x,y in arc(0,0,r,n=14)[:-1]]
                       for h,r in [(4.4,2.06),(6.12,1.57),(8.78,1.27),(9.4,.79)]])
        oval('bronze',0,.14,9.87,.83,.81,1.08,12)
        oval('bronze',0,-.24,10.93,.47,.47,.38,9)
        for s in [-1,1]:
            beam('bronze',(s*1.37,0,8.66),(s*.16,1.57,8.53),1.24,1.68)
            beam('bronze',(s*1.32,.62,7.63),(s*1.61,.87,4.52),.46,.59)
    for x in [548,560,584,632]:
        garden(x,517,15,5.1)
    # Single clean circular tree planter at Alumni Plaza (631,548); SE Service Park handled cleanly in grounds()
    post('step',631,548,0,9.8,.76,32)
    post('lawn',631,548,.76,9.2,.27,32)
    tree(631,548,6.2,1.03)
    post('hedge',631,548,1.03,7.8,.68,28)
    post('lawn',631,548,1.04,6.4,.70,28)
    # Reading Corridor (阅读长廊) along the north bank of the big lake (per 2026 map)
    with local(564,413,.06):
        box('step',0,0,0,50,6.6,.48)
        for j in range(-4,5):
            post('ivory',j*5.8,-2.5,.48,.26,5.2,8)
            post('ivory',j*5.8,2.5,.48,.26,5.2,8)
        box('soffit',0,0,5.55,50.8,6.8,.38)
        gable(0,0,5.95,52,7.8,1.55)
        for j in range(-3,4,2):
            box('bark',j*6.2,-1.4,1.35,4.6,1.1,.22)
            for sx in [-1.8,1.8]:
                box('plinth',j*6.2+sx,-1.4,.48,.35,.9,.88)
    # Jinxiu Pavilion (锦绣亭) at the west edge of Alumni Plaza / Yingfeng Road
    with local(545,528,.08):
        post('step',0,0,0,6.8,.62,8)
        post('plinth',0,0,.62,6.0,.38,8)
        for s in [-1,1]:
            for t in [-1,1]:
                post('rose',s*3.4,t*3.4,1.0,.32,5.4,10)
        box('rose',0,3.4,6.0,7.2,.42,.52)
        box('rose',0,-3.4,6.0,7.2,.42,.52)
        box('rose',3.4,0,6.0,.42,7.2,.52)
        box('rose',-3.4,0,6.0,.42,7.2,.52)
        pavilion(0,0,6.65,10.2,10.2,3.45,.4,.72)
        post('step',0,0,1.0,1.15,1.4,12)
        for a,b in arc(0,0,2.2,n=4)[:-1]:
            post('step',a,b,1.0,.52,.88,10)
    # Pond and two sculpted islands behind the library (cleanly south of Lvchun Road, compact trees clear of fence & benches!)
    with local(342,491,.04):
        box('step',0,0,0,82,21,.88)
        box('pond',0,0,.88,77.5,16.5,.28)
        cross_fence([(-40,-9.5),(40,-9.5),(40,9.5),(-40,9.5),(-40,-9.5)],.88)
        # Water ripples & lily pads
        for i in range(18):
            rx,ry=rand(-34,34),rand(-6.5,6.5)
            if hypot(rx+19,ry)>7.5 and hypot(rx-20,ry)>7.5:
                post('fern' if i%3 else 'rail',rx,ry,1.16,rand(.5,1.05),.06,8)
        # Two terraced stone-rimmed islands with compact trees (never piercing north fence or benches)
        for ix,ir in [(-19,6.6),(20,6.5)]:
            post('step',ix,0,.88,ir+.8,.72,24)
            post('lawn',ix,0,1.6,ir,.42,24)
            tree(ix,1.2,3.1,1.92)
            for a,b in arc(ix,0,ir*.62,n=6)[:-1]:
                crown(pick(['moss','hedge','azalea','flower']),a,b,2.35,1.15,.85)
        # Arched timber-and-stone footbridge connecting the two islands
        for k in range(13):
            u=k/6-1
            bx=.5+u*12.5
            bz=1.85+.85*(1-u*u)
            box('soffit',bx,0,bz,2.2,2.8,.28)
            for s in [-1,1]:
                post('ivory',bx,s*1.25,bz+.28,.11,1.2,6)
        for s in [-1,1]:
            pts=[(.5+(k/6-1)*12.5,s*1.25,3.05+.85*(1-(k/6-1)**2)) for k in range(13)]
            for a,b in zip(pts,pts[1:]):
                beam('ivory',a,b,.14)
    # Taoliyuan (桃李园): east & west formal gardens north of Houde Hall (cleanly south of Lvchun Road)
    for gx in [418,468]:
        with local(gx,487,.05):
            box('step',0,0,0,42,19,.45)
            box('lawn',0,0,.45,39.5,16.5,.16)
            box('paving',0,0,.61,39.5,2.6,.08)
            box('paving',0,0,.61,2.6,16.5,.08)
            post('step',0,0,.62,3.6,.52,20)
            post('lawn',0,0,1.14,3.1,.16,20)
            for a,b in arc(0,0,2.0,n=8)[:-1]:
                crown(pick(['azalea','flower']),a,b,1.72,.95,.75)
            for sx in [-12,12]:
                for sy in [-4.5,4.5]:
                    tree(sx,sy,3.2,.62)
                    crown('azalea',sx+1.1,sy-.9,4.2,1.1,.85)
                    crown('flower',sx-1.1,sy+.9,4.4,1.0,.8)
    # Guihuayuan (桂花园): full-width formal osmanthus garden beds tightly linking Library/Houde to Lantian Road
    for gx,gw in [(336,56),(406,56),(476,56)]:
        with local(gx,554,.06):
            box('step',0,0,0,gw,15,.62)
            box('lawn',0,0,.62,gw-1.6,13.4,.16)
            for ox in [-gw*.34,0,gw*.34]:
                tree(ox,0,4.6,.78)
                crown('flower',ox+1.2,1.1,5.1,1.35,1.05)
                crown('flower',ox-1.1,-1.2,5.3,1.2,.95)

def approach():
    global zone
    zone='Avenue'
    # Straight Longmen Road from East Gate apron (664,764) straight NNW to Alumni Plaza (626,584) per satellite
    # Trees start at i=24 (clear of East Gate & guardhouse!), high-canopy camphors clear of streetlamps (h=8.6) & shrubs!
    points=[(664,764),(626,584)]
    for a,b in zip(points,points[1:]):
        l=hypot(a[0]-b[0],a[1]-b[1])
        with local(*a,0,atan2(b[1]-a[1],b[0]-a[0])*180/pi):
            for s in [-1,1]:
                box('lawn',l/2,12.8*s,.01,l,5.8,.21)
                for i in range(18,int(l)-10,30):
                    # Lamp pole cleanly on curb verge (y=9.85*s), clear of shrubs (y=13.1*s) & below high tree crowns!
                    post('lead',i,9.85*s,.21,.18,8.2,8)
                    post('ivory',i,9.85*s,1.8,.19,6.6,8)
                    beam('ivory',(i,9.85*s,8.4),(i,7.6*s,9.25),.18)
                    oval('lead',i,7.2*s,9.24,.46,.98,.26,9)
                    oval('lamp_glow',i,7.2*s,9.16,.38,.86,.24,9)
                # Neat continuous trimmed boxwood hedgerow along outer verge (replaces overlapping low-poly shrub balls!)
                box('hedge',l/2,14.2*s,.22,l-18,1.55,1.35)
                box('moss',l/2,14.2*s,1.52,l-19,1.25,.28)
            for i in range(5,int(l)-3,7):
                box('apricot',i,0,.22,3.52,.29,.055)
            for s in [-1,1]:
                for i in range(24,int(l)-8,15):
                    x,y=i,12.2*s
                    tree(x,y,rand(4.2,5.0),.21)
                    post('ivory',x,y,0,.52,3.2,8)
                    # Raised stone tree pit curb around each camphor tree (completely clear of outer hedgerow!)
                    box('step',x,y,.12,3.0,3.0,.32)
                    box('earth',x,y,.42,2.3,2.3,.06)
                    if i%30==9:
                        for dx in [-.6,0,.6]:
                            oval('azalea',x+7.5+dx,14.2*s,1.86,.32,.32,.18,8)
    # Speed bumps, cultural showcase boards & classified trash bins aligned to straight Longmen Road (-102 deg)
    speed_bump(662,754,-102,16.2)
    speed_bump(630,602,-102,16.2)
    for kx,ky in [(675,714),(665,668),(655,622)]:
        display_kiosk(kx,ky,78)
    for tx,ty in [(677,738),(663,650),(649,600)]:
        trash_bin(tx,ty,-102)
    # Straight red vertical steel picket fence along the track side of Longmen Road (per satellite & 2025_avenue.jpg)
    fence([(612,608),(648,764)],'brickred')
    for x,y,d in [(688,668,140),(710,662,132)]:
        with local(x,y,0,-12):
            box('plinth',0,0,.02,17.2,d,.23)
            for s in [-1,1]:
                beam('canopy',(0,0,6.81),(7.9*s,0,5.41),d,.41)
                for j in range(-int(d/2)+1,int(d/2),2):
                    beam('teal',(0,j,7.03),(7.9*s,j,5.63),.15)
                for j in range(-int(d/2)+1,int(d/2),11):
                    post('iron',6.88*s,j,.18,.14,5.6,6)
            for k in range(-int(d/2)+4,int(d/2)-1,3):
                if rand(0,1)<.28:
                    continue
                for s in [-1,1]:
                    with local(s*4.21,k,.24):
                        for a in [-1.38,1.38]:
                            with local(a,0,.79):
                                beam('iron',(0,-.13,-.47),(0,.13,.47),.49,1.07)
                        box(pick(['navy','ridge','ivory','teal']),0,0,.84,3.26,1.02,.94)
                        box('iron',0,0,1.73,1.94,1.01,.28)
                        post('silver',1.41,0,1.68,.12,1.16,6)
                        box('iron',1.41,0,2.81,.17,1.62,.13)
    # West entrance: gate pillars, guardhouse kiosk, vehicle barrier arm & notice board (continuous road runs through!)
    with local(229,832,0,14):
        for x in [-11,11]:
            box('ashlar',x,0,0,3.52,4.22,8.35)
            box('step',x,0,8.35,4,4.68,.61)
        for i in range(-9,10):
            box('silver',i,0,.32,.23,.58,3.25)
        box('silver',0,0,3.58,18.65,.65,.24)
        # Guardhouse kiosk on west side + retractable yellow/black barrier arm
        box('ivory',-16.5,-2.5,0,7.2,6.2,6.4)
        box('plinth',-16.5,-2.5,0,7.5,6.5,.6)
        glazing(-16.5,.65,2.2,4.6,2.8)
        box('step',-16.5,-2.5,6.4,8.6,7.6,.65)
        box('apricot',-7.8,2.2,.2,1.2,1.2,2.4)
        box('flag',-3.0,2.2,2.0,8.6,.18,.26)
        for k in range(-3,4):
            box('paint',-3.0+k*1.2,2.31,2.0,.45,.08,.26)
        display_kiosk(18.5,1.5,0)

def grounds():
    global zone
    zone='Landscape'
    box('paving',416,566,-3.2,652,696,3.2)
    # stepped courtyard paving (kept below road asphalt z=.22 so no slab ever cuts across internal roads)
    for x,y,w,d in [(449,598,274,38),(358,518,284,34),(271,749,91,92),(195,630,164,18)]:
        box('step',x,y,.01,w,d,.13)
    for i in range(47):
        box('plinth',311+5.94*i,611.3,.14,.084,13.3,.04)
    for y in [606,610,614,617]:
        box('plinth',449,y,.14,276,.073,.043)
    # Main outer boulevard (double yellow line, paved sidewalks, drain grates) & connected internal road network
    outer_pts=[(94,810),(166,832),(229,851),(293,868),(356,881),(417,888),
               (467,888),(516,882),(571,866),(624,843),(678,815),(735,781)]
    road(outer_pts,23,.22,'double',4.8,True)
    # Straight Longmen Road stopping cleanly at the inner edge of the East Gate apron (y=762)
    road([(624,574),(664,762)],18,.22,None,0,True)
    # Connected internal campus roads WITH paved sidewalks, dashed centerlines, curbs & drain grates:
    # 1. West Ring Road + Lvchun Road (routes cleanly NORTH of Hongzhuan 2 (154,492), zero wall/pond overlap!)
    road([(114,800),(112,675),(112,567),(113,480),(130,473),(210,472),(298,470),(420,463),(524,454)],7.8,.23,'dashed',1.1,True)
    # 2. Smooth West Gate driveway cleanly between 5-a-side pitch (y=797) and SW fence (y=814..838)
    road([(222,850),(229,832),(234,809),(180,807),(114,800)],8.5,.24,'dashed',1.0,False)
    # 3. West-Central Cross Road connecting West Ring Road smoothly into Lantian Road (no dead-end stub!)
    road([(112,614),(208,613),(302,612),(316,570)],10.5,.23,'dashed',1.6,True)
    # 4. Lantian Road (continuous central east-west spine at z=.24 connecting smoothly into Yingfeng & Alumni Plaza)
    road([(316,570),(440,569),(526,568),(584,566),(626,560)],11.5,.24,'dashed',2.0,True)
    # 5. Yingfeng Road (north-south spine up to dorm parking turnaround apron, no grass dead-end!)
    road([(524,334),(522,417),(524,508),(526,568)],11.5,.24,'dashed',2.0,True)
    # 6. Dorm & Service Building lakeside access spur + turnaround apron at north end of Yingfeng Road
    road([(524,358),(586,358)],10.0,.24,None,1.5,False)
    box('asphalt',524,338,.01,18,16,.24)
    # East Gate asphalt driveway cutout seamlessly crossing the north sidewalk (y=21.8 in gate local frame)
    with local(668,780,.23,-26):
        box('asphalt',-2,21.8,0,22,6.2,.30)
    # Decorative granite intersection plazas & Alumni Plaza concentric medallion (all safely below asphalt z=.23)
    round_plaza(614,536,24,.12)
    plaza_tile(525,568,14,14,3.5,.06)
    plaza_tile(524,454,14,14,3.5,.06)
    plaza_tile(314,572,14,14,3.5,.06)
    plaza_tile(112,614,14,14,3.5,.06)
    # Full-campus granite-tiled plazas (z=.04..0.18: strictly below sports courts z=.27 & roads z=.23!)
    plaza_tile(449,610,272,16,6.0,.06)          # Front 3 buildings forecourt
    plaza_tile(316,748,22,102,6.0,.06)          # Gym-to-Track promenade
    plaza_tile(280,814,76,22,6.0,.05)           # Gym south plaza (strictly east of West Gate driveway!)
    plaza_tile(680,475,78,108,7.0,.05)          # Service Building & east lakefront plaza
    plaza_tile(592,350,104,76,7.0,.05)          # Guangming/Qianjin dorm courtyard
    plaza_tile(220,574,176,118,8.0,.04)         # West academic cluster courtyard
    plaza_tile(412,534,210,56,7.0,.04)          # Library / Houde courtyard tiling
    plaza_tile(502,528,34,54,5.0,.05)           # Houde-to-Yingfeng courtyard paving
    plaza_tile(404,436,216,44,7.0,.04)          # Side / Zhixing courtyard tiling
    walkway([(648,520),(648,422),(604,413)],4.6,.14)
    walkway([(366,544),(366,570)],6.2,.14)
    walkway([(446,542),(446,569)],7.0,.14)
    walkway([(235,532),(235,556)],5.0,.14)
    walkway([(588,370),(588,342)],5.6,.14)
    # Continuous landscaped green verge + perimeter wall along the entire west campus border (eliminates bare west strip!)
    with local(96.5,642,.04):
        box('step',0,0,0,10.5,326,.22)
        box('lawn',0,0,.22,9.2,324,.12)
        for wy in range(-152,155,14):
            crown(pick(['hedge','moss','laurel']),0,wy,.85,2.4,1.5)
        for wy in range(-140,145,28):
            tree(-1.2,wy,rand(4.2,5.6),.34)
    fence([(92,800),(92,482)])
    # Lush foundation lawns, shrub borders, pergolas & pocket gardens filling every remaining gap:
    # 1. Hillside foot greenbelt along Feifeng Hill & east border (SAT-verified: ZERO structure or greenery overlaps!)
    for hx,hy,hw,hd,ha in [(142,456,64,18,-14),(236,404,88,16,-10),(372,380,146,24,-9),
                           (496,356,56,28,-16),(586,275,108,16,-14),(702,286,74,38,-4),
                           (698,368,62,54,0),(724,506,16,40,0)]:
        with local(hx,hy,.06,ha):
            box('step',0,0,0,hw,hd,.28)
            box('lawn',0,0,.28,hw-1.4,hd-1.4,.14)
            for k in range(max(2,int(hw/16))):
                sx=-hw/2+8+k*16
                crown(pick(['hedge','moss','laurel','fern']),sx,0,.85,2.6,1.4)
    # 2. Central oval garden between Qianjin Court & Guangming Court (explicitly on 2026_north_map.jpg!)
    with local(634,350,.08,-6):
        post('step',0,0,0,15,.45,28)
        post('lawn',0,0,.45,13.6,.18,28)
        for a,b in arc(0,0,8.8,n=10)[:-1]:
            crown(pick(['hedge','moss','azalea','flower']),a,b,1.2,2.1,1.3)
        tree(0,0,5.2,.62)
    # 3. Clean, unified SE Service Building Pocket Park (replaces 6 overlapping rectangles/circles!)
    with local(686,558,.08):
        box('step',0,0,0,54,36,.42)
        box('lawn',0,0,.42,51.6,33.6,.16)
        # Criss-cross granite park walkways sitting cleanly ON TOP of lawn
        box('paving',0,0,.58,51.6,3.4,.08)
        box('paving',0,0,.58,3.4,33.6,.08)
        # Central circular stone tree planter with trimmed hedge ring
        post('step',0,0,.58,6.4,.42,28)
        post('lawn',0,0,1.0,5.6,.16,28)
        tree(0,0,5.4,1.16)
        for a,b in arc(0,0,4.2,n=8)[:-1]:
            oval(pick(['azalea','flower']),a,b,1.45,.62,.62,.38,8)
        # Two wooden park benches cleanly placed beside the north/south park walkways
        for bx,by,ba in [(-14,-4.2,0),(14,4.2,180)]:
            with local(bx,by,.66,ba):
                for a in [-1.8,1.8]:
                    box('plinth',a,0,0,.65,1.1,.85)
                for j in [-.42,0,.42]:
                    box('soffit',0,j,.86,4.8,.36,.18)
        # Four neat corner ornamental shrubs strictly inside the 4 lawn quadrants
        for qx in [-16,16]:
            for qy in [-10,10]:
                crown(pick(['moss','hedge','laurel']),qx,qy,1.35,2.4,1.3)
    # 4. West campus pocket gardens (SAT-verified: ZERO overlaps with buildings, roads, or courts!)
    for gx,gy,gw,gd in [(274,801,56,8),(336,796,42,14),(142,772,34,48)]:
        garden(gx,gy,gw,gd)
    for px,py,pa in [(316,748,90)]:
        # Shaded campus pergola with wooden beams & climbing greenery
        with local(px,py,.16,pa):
            for sx in [-9,-3,3,9]:
                for sy in [-2.6,2.6]:
                    post('bark',sx,sy,0,.24,4.2,8)
            for sy in [-2.6,2.6]:
                box('bark',0,sy,4.2,20,.28,.32)
            for sx in range(-9,10,2):
                box('soffit',sx,0,4.52,.22,6.2,.24)
            for sx in [-6,0,6]:
                crown(pick(['leaf','fern','azalea']),sx,0,4.9,2.8,1.1)
    # Round 3 micro-details: lakeside wooden benches, pond promenade pavers, Side Hall hedges, bike racks & west pavers
    plaza_tile(342,477.5,82,6.5,4.0,.05)
    for bx,by,ba in [(318,478,0),(342,478,0),(366,478,0),(647,442,90),(647,468,90),(647,494,90),
                     (316,722,90),(316,774,90),(181,740,0),(210,740,0),(506,522,90),(506,542,90)]:
        with local(bx,by,.22,ba):
            for a in [-1.9,1.9]:
                box('plinth',a,0,0,.7,1.2,.95)
            for j in [-.48,0,.48]:
                box('soffit',0,j,.96,5.2,.42,.20)
    # Park walkways & flowerbeds on the two south outer boulevard lawns (eliminates bare grass triangles)
    walkway([(115,876),(215,896),(320,904)],4.2,.24)
    walkway([(575,902),(655,878),(726,842)],4.2,.24)
    for fx,fy in [(180,886),(270,898),(635,888),(695,862),(506,510),(506,554)]:
        post('step',fx,fy,.22,3.4,.35,16)
        post('earth',fx,fy,.57,2.9,.08,16)
        for a,b in arc(fx,fy,1.65,n=6)[:-1]:
            crown(pick(['azalea','flower']),a,b,.95,.9,.62)
    for lx,ly in [(648,432),(648,464),(648,496),(254,804),(182,800),(132,740),(132,796)]:
        garden_lamp(lx,ly,5.4)
    # Foundation shrub borders flanking Side Hall steps & Zhihua Hall west/east edges
    for hx,hy,hw,hd,ha in [(336,455,28,3.2,-7.4),(396,447,28,3.2,-7.4),(124,721,4.5,24,-1),(234,721,4.5,24,-1)]:
        with local(hx,hy,.14,ha):
            box('step',0,0,0,hw,hd,.45)
            box('hedge',0,0,.45,hw-.7,hd-.7,1.15)
    # Outdoor student bicycle parking racks by Zhihua Hall & Guangming Dorm
    for rx,ry,ra in [(152,741,0),(210,741,0),(552,374,0)]:
        with local(rx,ry,.18,ra):
            box('step',0,0,0,18,4.2,.12)
            box('silver',0,-1.4,.85,17,.14,.14)
            for k in range(-7,8,2):
                box('iron',k,-.6,.12,.14,1.6,.95)
                if k%4!=0:
                    box(pick(['navy','flag','ivory','blue']),k,0,.75,.42,2.4,.85)
    # West Gate & Zhihua courtyard paving seams (strictly outside 5-a-side turf!)
    plaza_tile(181,738,84,12,6.0,.04)
    plaza_tile(126,760,18,74,6.0,.04)
    # Exact polyline sampler for outer boulevard streetscape alignment
    def on_outer(s,lat=0):
        rem=s
        for (x1,y1),(x2,y2) in zip(outer_pts,outer_pts[1:]):
            L=hypot(x2-x1,y2-y1)
            if rem<=L or (x2,y2)==outer_pts[-1]:
                dx,dy=(x2-x1)/L,(y2-y1)/L
                return x1+dx*rem-dy*lat, y1+dy*rem+dx*lat, atan2(dy,dx)*180/pi
            rem-=L
    # Internal pedestrian crosswalks & speed bumps at key campus junctions
    crosswalk(*on_outer(142,0),20.5,7.2,7)
    crosswalk(624,562,-10,11,5.2,5)
    crosswalk(526,556,90,11,4.8,5)
    crosswalk(512,568,0,11,4.8,5)
    crosswalk(512,456,-6,11,4.8,5)
    crosswalk(328,570,0,11,4.8,5)
    crosswalk(112,626,90,11,4.8,5)
    speed_bump(446,569,0,10.8)
    speed_bump(524,502,90,10.8)
    speed_bump(111,680,90,10.8)
    # Stone stairways climbing up to north hillside dorms (Qianjin Court)
    with local(582,340,.2,-15):
        stairs(0,0,0,9.5,14,.34,.75)
        for s in [-1,1]:
            beam('ivory',(s*4.9,0,6.2),(s*4.9,10.5,1.5),.18)
    # Outer boulevard speed bumps & lane arrows aligned to exact road geometry
    speed_bump(*on_outer(552,0),20.5)
    speed_bump(*on_outer(648,0),20.5)
    for ds,lat,flip in [(240,5.6,0),(370,5.6,0),(480,5.6,0),(290,-5.6,180),(450,-5.6,180)]:
        ax,ay,aa=on_outer(ds,lat)
        with local(ax,ay,.21,aa+flip):
            box('paint',0,0,0,5.2,.45,.04)
            beam('paint',(2.8,0,.02),(1.2,-1.1,.02),.45,.04)
            beam('paint',(2.8,0,.02),(1.2,1.1,.02),.45,.04)
    # Bus stop shelter on south sidewalk, traffic signs, trash bins & sculpted vehicles in exact lanes
    bx,by,ba=on_outer(386,18.2)
    bus_shelter(bx,by,ba+180)
    sx1,sy1,sa1=on_outer(515,-14.6)
    road_sign(sx1,sy1,sa1,'school')
    sx2,sy2,sa2=on_outer(178,-14.6)
    road_sign(sx2,sy2,sa2,'school')
    road_sign(632,556,-15,'wayfind')
    road_sign(518,560,0,'wayfind')
    road_sign(308,564,0,'wayfind')
    for ds,lat in [(335,-14.6),(435,-14.6),(525,-14.6),(245,-14.6),(460,15.0),(590,15.0)]:
        tx,ty,ta=on_outer(ds,lat)
        trash_bin(tx,ty,ta)
    for ds,lat,flip,col in [(225,5.6,0,'ivory'),(415,5.6,0,'aqua'),(545,-5.6,180,'iron')]:
        cx,cy,ca=on_outer(ds,lat)
        car(cx,cy,ca+flip,col)
    # Modern curved-arm LED streetlamps sampled strictly along BOTH sidewalks (never on asphalt or blocking gates)
    for ds in range(36,660,52):
        # North sidewalk (skip West Gate ~126..162 and East Gate ~568..636)
        if not (126<=ds<=162 or 568<=ds<=636):
            lx,ly,la=on_outer(ds,-14.3)
            street_lamp(lx,ly,la,11.6)
        # South sidewalk (skip bus shelter ~366..410)
        if not (366<=ds<=410):
            lx,ly,la=on_outer(ds,14.3)
            street_lamp(lx,ly,la+180,11.6)
    # Sidewalk park benches & trimmed hedge along the south-east outer boulevard verge
    for ds in [495,555,615]:
        px,py,pa=on_outer(ds,18.2)
        with local(px,py,.26,pa+180):
            for a in [-2.1,2.1]:
                box('plinth',a,0,0,.8,1.3,1.0)
            for j in [-.55,0,.55]:
                box('soffit',0,j,1.02,5.8,.48,.22)
    # Pedestrian safety guardrails flanking the East Gate apron on the outer boulevard
    for pts in [[(592,840),(632,821)],[(698,786),(726,770)]]:
        for a,b in zip(pts,pts[1:]):
            L=hypot(b[0]-a[0],b[1]-a[1])
            with local(*a,.30,atan2(b[1]-a[1],b[0]-a[0])*180/pi):
                for hz in [.5,1.85]:
                    box('ivory',L/2,0,hz,L,.14,.14)
                for k in range(0,int(L)+1,3):
                    post('silver',k,0,0,.11,2.0,6)
    # Campus garden lamps placed strictly on sidewalk outer edges (ZERO poles on asphalt!)
    for lx,ly in [(336,578),(382,578),(428,578),(474,578),(514,578),(562,576),(606,572),
                  (515,528),(515,482),(514,434),(514,386),
                  (119,750),(119,690),(119,630),(119,570),(126,512),
                  (210,479),(270,477),(340,474),(410,470),(470,466)]:
        garden_lamp(lx,ly,5.6)
    display_kiosk(398,579,0)
    display_kiosk(488,579,0)
    for tx,ty in [(445,578),(533,535),(368,578),(298,621)]:
        trash_bin(tx,ty,0)
    with local(668,780,.28,-26):
        box('step',4,0,-.29,92,38,.45)
        for i in range(-6,7):
            box('plinth',i*6,0,.16,.09,37.85,.035)
        for i in range(-3,4):
            box('plinth',4,i*6,.16,91.75,.11,.035)
        for i in range(-6,7):
            box('paint',i*2.66,27,-.11,1.26,7.9,.073)
    # SW perimeter fence cleanly south of West Ring Road & driveway (ZERO fence/road overlap!)
    fence([(98,812),(172,828),(216,838)])
    fence([(240,837),(308,853),(386,868),(422,871),(472,870),
           (527,862),(573,851),(628,808)])
    fence([(704,764),(722,746),(727,710),(726,614),(724,540)])
    # North-east water court and west hard courts
    box('plinth',588,464,.01,106,89,.78)
    box('pond',588,464,.79,102,85,.27)
    for i in range(42):
        x,y=rand(541,633),rand(425,504)
        box('rail',x,y,1.06,rand(.87,4.8),.22,.04)
    # 5-a-side soccer pitch oriented TRUE NORTH-SOUTH (x=188, y=772, w=44, d=56) matching sat_west_buildings.png!
    with local(188,772,0):
        box('turf',0,0,.04,44,56,.23)
        path('paint',rect(0,0,39,50),.28,.28,.06,True)
        path('paint',arc(0,0,5.2),.26,.28,.06)
        box('paint',0,0,.28,39,.26,.06)
        for s in [-1,1]:
            path('paint',rect(0,20.5*s,16,9),.26,.28,.07,True)
            box('paint',0,25.2*s,3.8,5.8,.18,.18)
            for t in [-1,1]:
                post('paint',2.9*t,25.2*s,.29,.09,3.55,6)
                beam('paint',(2.9*t,25.2*s,3.8),(2.9*t,27.2*s,.3),.10)
            for i in range(8):
                beam('sash',(-2.8+i*.8,25.2*s,3.8),(-2.8+i*.8,27.2*s,.3),.042)
    court_fence(188,772,46,58,4.2)
    for x,y,w,d in [(567,541,42,24),(604,601,24,27),
                    (147,686,36,18),(202,686,38,18)]:
        garden(x,y,w,d)
    # Drop-off and parking apron on the east half of the north bank (west half is Reading Corridor)
    for i in range(5):
        box('paint',608+i*5.2,413,.12,.18,9.45,.082)
    for x in [611,622]:
        box('iron',x,413,.13,3.78,8.24,1.52)
        box('ivory',x,413,1.66,3.84,8.28,.66)
        loft('glass',[[(a,b,h) for a,b in rect(x,412.7,w,w*1.53)]
                      for h,w in [(2.32,3.58),(3.19,2.87)]])
        box('ivory',x,412.7,3.19,2.9,4.51,.18)
    # Parking with painted bays, solar bollards and small vehicles
    for x,y,w,d in [(583,359,95,23),]:
        box('asphalt',x,y,.02,w,d,.15)
        for j in range(int(w/6)):
            box('paint',x-w/2+2+j*6,y-d/2+6,.18,.23,10.42,.04)
        for j in [1,3,4,8]:
            with local(x-w/2+5+j*6,y-d/2+6,.22):
                box(pick(['ivory','iron','aqua']),0,0,.49,3.79,8.42,1.63)
                loft('shade',[[(a,b,h) for a,b in rect(0,-.54,w,w*1.53)]
                              for h,w in [(2.11,3.65),(3.09,2.85)]])
                box('step',0,-.54,3.09,2.94,4.41,.19)
                for s in [-1,1]:
                    for t in [-1,1]:
                        box('iron',1.67*s,2.57*t,0,.58,1.4,1.37)
                    box('flag',s*1.36,4.23,1.27,.82,.12,.42)
    # South edge, cut lawns outside the street (old parabola streetlamps replaced by exact polyline lamps above)
    for p in [[(91,829),(170,855),(310,892),(388,909),(91,909)],
              [(544,906),(646,862),(741,807),(741,911),(544,911)]]:
        slab('lawn',p,.02,.21)

def foot(x):
    pts=[(90,476),(170,420),(259,396),(394,370),(488,347),(524,298),
         (635,260),(742,258)]
    for (a,b),(c,d) in zip(pts,pts[1:]):
        if x<=c:
            return b+(d-b)*(x-a)/(c-a)
    return pts[-1][1]

def height(x,y):
    f=max(0,foot(x)-y)
    roll=.72+.36*exp(-((x-229)/116)**2)+.23*exp(-((x-440)/90)**2)
    return f**1.055*roll*(.322+.033*sin(.024*x+.016*y)+.024*cos(.048*x-.025*y)
                           +.014*sin(.082*y+.04*x)+.009*cos(.117*x-.06*y))

def hill():
    global zone
    zone='Feifeng'
    nx,ny=110,48
    verts=[]
    faces=[]
    for j in range(ny+1):
        for i in range(nx+1):
            x=90+i*652/nx
            y=218+(foot(x)+2-218)*j/ny
            verts.append((x,y,height(x,y)-.11))
            if i and j:
                v=len(verts)-1
                faces.extend([(v-nx-2,v-nx-1,v),(v,v-1,v-nx-2)])
    edge=list(range(nx))+[i*(nx+1)+nx for i in range(ny)]+list(range(len(verts)-1,len(verts)-nx-1,-1))+[i*(nx+1) for i in range(ny,0,-1)]
    center=len(verts)
    verts.append((393,246,-1.5))
    for i in edge:
        verts.append((*verts[i][:2],-1.5))
    for k,a in enumerate(edge):
        b=edge[(k+1)%len(edge)]
        u,v=center+1+k,center+1+(k+1)%len(edge)
        faces.extend([(a,u,v,b),(center,v,u)])
    mesh('earth',verts,faces)
    for x in range(106,728,10):
        for y in range(230,469,10):
            a,b=x+rand(-3.5,3.5),y+rand(-3.5,3.5)
            if 104<a<728 and b>228 and b<foot(a)-3:
                # Wide clearing along the Feifeng Hill zig-zag stone stair trail so trail & twin red pavilions are clearly visible!
                trail_x=392+16*sin((366-b)*.048)
                if not (252<b<370 and abs(a-trail_x)<16.5):
                    tree(a,b,rand(6.2,9.8),height(a,b)-1.74,True)
    # Compact perimeter woodland bushes right along the north & west hill borders (fills bare earth edge without overhanging plinth!)
    for x in range(98,732,9):
        b=224+rand(0,3.5)
        if b<foot(x)-2:
            crown(pick(['pine','fir','cedar','jade']),x,b,height(x,b)+1.8,4.2,3.6)
    for y in range(226,466,9):
        a=96+rand(0,3.5)
        if y<foot(a)-2:
            crown(pick(['pine','fir','cedar','jade']),a,y,height(a,y)+1.8,4.2,3.6)
    # Feifeng Hill zig-zag stone stairway trail + two hillside viewing pavilions (per 2026_north_map.jpg)
    trail_pts=[(392,366),(376,334),(406,300),(382,262)]
    for (x1,y1),(x2,y2) in zip(trail_pts,trail_pts[1:]):
        L=hypot(x2-x1,y2-y1)
        steps=max(10,int(L/2.4))
        ang=atan2(y2-y1,x2-x1)*180/pi
        for k in range(steps):
            t=(k+.5)/steps
            sx,sy=x1+(x2-x1)*t,y1+(y2-y1)*t
            sz=height(sx,sy)+.95
            with local(sx,sy,sz,ang):
                box('step',0,0,-.85,3.2,6.4,1.35)
                for s in [-1,1]:
                    post('ivory',0,s*3.0,.5,.16,1.8,6)
    for px,py in [(376,334),(406,300)]:
        pz=height(px,py)+1.1
        with local(px,py,pz):
            post('step',0,0,-2.4,6.8,2.8,8)
            for s in [-1,1]:
                for t in [-1,1]:
                    post('rose',s*3.0,t*3.0,.4,.28,5.0,8)
            pavilion(0,0,5.6,9.4,9.4,3.1,.35,.60)

def crown(m,x,y,z,r,h):
    # Irregular, staggered rings make broadleaf bunches catch the light.
    n=6
    start=rand(0,pi)
    rows=[]
    for i,(e,s) in enumerate([(-.84,.48),(-.21,1),(.53,.83),(.93,.37)]):
        ring=[]
        for j in range(n):
            t=start+(j+i*.36)*2*pi/n
            d=r*s*rand(.8,1.22)
            ring.append((x+d*cos(t),y+d*sin(t),z+h*(e+rand(-.11,.11))))
        rows.append(ring)
    loft(m,rows)

def tree(x,y,r,z=.04,wild=False):
    mats=['pine','fir','cedar','jade','moss','laurel','leaf','fern','goldleaf']
    i=rng.randrange(0,5) if wild else rng.randrange(2,7)
    h=r*rand(1.13,1.65)
    if zone=='Avenue':
        h*=2.15
    post('bark',x,y,z-.37,r*.069,h+.81,7)
    crown(mats[i],x,y,z+h,r*.83,r*.89)
    n=4 if wild else 7
    for j in range(n):
        t=j*2*pi/n+rand(-.27,.27)
        a=x+.57*r*cos(t)
        b=y+.57*r*sin(t)
        c=z+h+r*rand(-.23,.52)
        if not wild:
            beam('bark',(x,y,z+h*.51),(a,b,c),r*.085)
        crown(mats[min(8,max(0,i+pick([-1,0,0,1])))],a,b,c,r*rand(.43,.66),r*rand(.5,.77))
    crown(mats[i+1],x-.11*r,y+.15*r,z+h+.64*r,.66*r,.59*r)
    if not wild:
        post('ivory',x,y,z-.04,r*.079,min(2.51,h*.53),8)
        # Secondary tufts and twig ends break up the silhouettes in close views.
        for j in range(18):
            t=2*pi*j/18
            f=rand(.54,1.08)
            a,b=x+r*f*cos(t),y+r*f*sin(t)
            c=z+h+r*(1.12-.8*f+rand(-.38,.27))
            crown(mats[i+pick([-1,0,1,2])],a,b,c,r*rand(.18,.34),r*rand(.23,.45))

        if zone in ('Assembly','Avenue','Pond'):
            # Fine peripheral sprigs use a separate seed to keep the site layout stable.
            seed=random.Random(str(world(x,y,z)))
            for j in range(43):
                t=2*pi*j/43
                v=seed.uniform(-.57,1.04)
                f=seed.uniform(.79,1.12)*(1-.45*v*v)
                a,b,c=x+r*f*cos(t),y+r*f*sin(t),z+h+r*(.22+v)
                m=mats[i+seed.choice([-1,0,1,2])]
                L=seed.uniform(.08,.195)*r
                beam('bark',(x+.43*r*cos(t),y+.43*r*sin(t),z+h*.91),(a,b,c),.077)
                oval(m,a,b,c,L,L*.9,L*.92,5)

def trees():
    global zone
    zone='Gardens'
    # Carefully spaced & sized so ZERO crowns ever clip fences, court nets, gates, pavilions, or walls!
    for x,y,n,dx,dy,r in [
        (134,825,5,17,4.2,2.9),(252,844,7,14,3.6,3.4),(411,796.8,11,14.75,-.12,2.05),
        (606,611,2,13,-9,6.2),(615,586,2,-3,-12,5.8),
        (728,608,4,-1,20,3.4),
        (156,682,5,15,0,5.2),(148,626,4,24,0,3.2),(315,645,3,-1,16,4.8),
        (310,698,2,0,12,3.8),(256,568,4,16,-1,5.0),(324,556,2,18,-.4,5.0),(398,554,3,20,-.4,5.4),
        (566,544,2,20,0,4.4),(132,514,3,16,-.46,3.8),
        (510,383,3,1,8,5.8),(660,311,7,.62,16,7.8),(596,406,2,14,-.2,4.0),
        (197,403,5,17,-3,6.5),(138,453,3,-1,13,6.6),(134,892,7,21,1.2,7.6),
        (651,879,6,15,-7,8.4),(691,902,3,19,-6,7.8),(694,392,4,11,0,7.0),
        (676,333,3,12,3,7.8),(667,288,5,14,1,8.0),(171,466,5,15,-2,5.2)]:
        for j in range(n):
            a,b=x+dx*j+rand(-1.1,1.1),y+dy*j+rand(-1.0,1.0)
            tree(a,b,r*rand(.85,1.15),max(height(a,b)-.8,.06))
    # South street verge compact trees (cleanly clear of iron fence, court nets & lamps!)
    for i in range(11):
        tree(402+i*18.0,860-((max(0,i-4))**2)*.42,rand(2.6,3.2))
    for x,y,r in [(606,784,3.8),(596,820,3.8),(591,838,3.6),(400,813,2.6),
                  (334,805,3.6),(358,806,3.6),(384,805,3.0),(718,572,6.5),(614,552,5.5)]:
        tree(x,y,r)

def planting():
    global zone
    zone='Gardens'
    def planter(x,y,w,d,ang=0,z=.04,flowers=False):
        with local(x,y,z,ang):
            box('step',0,0,-.12,w,d,1.15)
            box('earth',0,0,1.03,w-.53,d-.53,.11)
            for j in range(int(w/1.5)):
                for k in range(2):
                    a,b=-w/2+1.03+j*1.49,(-.16+.32*k)*d
                    h=rand(.67,1.24)
                    crown(pick(['moss','hedge','leaf','laurel']),a,b,1.68,1.37,h)
                    if flowers and k==1:
                        crown(pick(['azalea','flower','azalea']),a,b+.42,1.68+.9*h,.56,.39)
    for x,y,w,d in [(446,540,51,3),
                    (591,523,30,3),
                    (682,751,19,5),(596,826,18,4)]:
        planter(x,y,w,d)
    # Stone benches along the forecourt and on the path by the library
    for x,y in [(548,522),(571,522),(591,522),(379,830),(383,813)]:
        for a in [-2.1,2.1]:
            box('plinth',x+a,y,.1,.84,1.38,1.06)
        for j in [-.6,0,.6]:
            box('soffit',x,y+j,1.16,6,.53,.24)

if __name__ == '__main__':
    main_hall()
    gate()
    pitch()
    academic()
    grounds()
    lakeside()
    approach()
    hill()
    trees()
    planting()
    write_scene()
