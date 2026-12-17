"""Idealized two-view sensitivity and visibility tests. No camera accuracy assumptions validated."""
import math
import numpy as np
rng=np.random.default_rng(412)
n=20000
print('Two exact camera locations. Independent Gaussian centre-picking error of 2 px per view.')
print('7680 px around horizon. Absolute radial error, metres.')
print('Range  baseline   angle    median    p95')
for d in (3,5,10):
    for b in (.5,2,4):
        theta=math.atan2(.5*b,d)
        a,c=rng.normal([theta,-theta],2*math.pi*2/7680,(n,2)).T
        depth=b/(np.tan(a)-np.tan(c))
        x=-b/2+depth*np.tan(a)
        median,p95=np.percentile(np.hypot(depth-d,x),[50,95])
        print('%5.1f  %7.1f  %6.1f   %7.3f  %6.3f'%(d,b,math.degrees(2*theta),median,p95))

# x along street, y across. Sightline to trunk at x=0, y=5.
# Opaque van fills x=[-2.5,2.5], y=[1,3]. Test 2-D visibility of one point only.
for y in (0,4):
    walk=np.linspace(-5,5,101)
    visible=np.ones(len(walk),dtype=bool)
    for edge in (1,3):
        if y<edge<5:
            visible &= abs(walk*(5-edge)/(5-y))>2.5
    print('View from y=%s, visible samples %d of 101'%(y,visible.sum()))
    assert visible.sum()==(101 if y==4 else 0)
# Idealised motion vs scale under known orientation. Difference velocities
# against integrated acceleration. Unknown additive constant bias.
t=np.arange(0,60,.001)
truth=1.7
for walking in (True,False):
    pos=1.2*t
    if walking: pos+=.04*np.sin(2*np.pi*1.6*t)
    acc=np.gradient(np.gradient(pos,.001),.001)+.03+rng.normal(0,.05,len(t))
    # Weighted acceleration integral equals second difference of positions.
    step=120
    j=np.arange(step,len(t)-step,step)
    w=(step-np.abs(np.arange(-step,step+1)))*1e-6
    y=np.convolve(acc,w,mode='same')[j]
    p=pos/truth
    x=p[j+step]-2*p[j]+p[j-step]
    if x.std()<1e-7:
        print('Constant velocity: scale unobservable')
        assert not walking
    else:
        estimate,bias=np.linalg.lstsq(np.column_stack((x,np.ones_like(x))),y,rcond=None)[0]
        print('Ideal 1D varying motion: known scale',truth,'estimated',round(estimate,4))
        assert abs(estimate-truth)<.02
