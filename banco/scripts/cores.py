import math
def srgb2lin(c): return c/12.92 if c<=0.04045 else ((c+0.055)/1.055)**2.4
def lin2srgb(c): return 12.92*c if c<=0.0031308 else 1.055*c**(1/2.4)-0.055
def hex2rgb(h): h=h.lstrip('#'); return [int(h[i:i+2],16)/255 for i in (0,2,4)]
def rgb2hex(r): return '#'+''.join(f'{round(max(0,min(1,x))*255):02x}' for x in r)
def rgb2oklab(rgb):
    r,g,b=[srgb2lin(x) for x in rgb]
    l=0.4122214708*r+0.5363325363*g+0.0514459929*b; m=0.2119034982*r+0.6806995451*g+0.1073969566*b; s=0.0883024619*r+0.2817188376*g+0.6299787005*b
    l,m,s=[x**(1/3) for x in (l,m,s)]
    return (0.2104542553*l+0.7936177850*m-0.0040720468*s, 1.9779984951*l-2.4285922050*m+0.4505937099*s, 0.0259040371*l+0.7827717662*m-0.8086757660*s)
def oklab2rgb(L,a,b):
    l=(L+0.3963377774*a+0.2158037573*b)**3; m=(L-0.1055613458*a-0.0638541728*b)**3; s=(L-0.0894841775*a-1.2914855480*b)**3
    r=4.0767416621*l-3.3077115913*m+0.2309699292*s; g=-1.2684380046*l+2.6097574011*m-0.3413193965*s; bb=-0.0041960863*l-0.7034186147*m+1.7076147010*s
    return [lin2srgb(x) for x in (r,g,bb)]
def lch(h):
    L,a,b=rgb2oklab(hex2rgb(h)); return L, math.hypot(a,b), math.degrees(math.atan2(b,a))%360
def fromlch(L,C,H): return rgb2hex(oklab2rgb(L,C*math.cos(math.radians(H)),C*math.sin(math.radians(H))))
def lum(h): r,g,b=[srgb2lin(x) for x in hex2rgb(h)]; return 0.2126*r+0.7152*g+0.0722*b
def cr(a,b): x,y=sorted([lum(a),lum(b)]); return (y+0.05)/(x+0.05)
pal={'almond-silk':'#d0b8ac','powder-petal':'#f3d8c7','linen':'#efe5dc','porcelain':'#fbfefb','white':'#ffffff'}
for k,v in pal.items(): L,C,H=lch(v); print(f'{k:13s} {v}  L={L:.3f} C={C:.3f} H={H:.0f}')
print()
H=50  # matiz do almond silk / powder petal: a família quente da paleta
tok={
 'ink':fromlch(0.265,0.018,H), 'muted':fromlch(0.48,0.025,H), 'line':fromlch(0.865,0.022,H), 'hover':fromlch(0.958,0.010,60),
 'accent':fromlch(0.43,0.065,H), 'accent-hover':fromlch(0.37,0.06,H),
 'good':fromlch(0.47,0.085,145), 'good-soft':fromlch(0.935,0.03,140), 'bad':fromlch(0.49,0.13,30), 'bad-soft':fromlch(0.93,0.03,35),
 'warn':fromlch(0.50,0.10,70), 'warn-soft':fromlch(0.94,0.035,80),
}
for k,v in tok.items(): print(f'{k:12s} {v}')
bgs={'linen':pal['linen'],'white':'#ffffff','powder':pal['powder-petal']}
print()
for k in ['ink','muted','accent','good','bad','warn']:
    print(f'{k:8s}', '  '.join(f'{b}:{cr(tok[k],v):.2f}' for b,v in bgs.items()))
print('branco sobre accent', round(cr('#ffffff',tok['accent']),2), '| almond vs linen', round(cr(pal['almond-silk'],pal['linen']),2), '| line vs linen', round(cr(tok['line'],pal['linen']),2))
print('good on good-soft', round(cr(tok['good'],tok['good-soft']),2), 'bad on bad-soft', round(cr(tok['bad'],tok['bad-soft']),2), 'warn on warn-soft', round(cr(tok['warn'],tok['warn-soft']),2))
