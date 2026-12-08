"""Quadra 90: independent research lab, not integrated into Godot.
All values are provisional design parameters, not extracted from UFL.
Run: python quadra90_ufl_lab.py
"""
from dataclasses import dataclass
from math import hypot, sqrt, isfinite, sin, cos, tan, radians
import unittest

# Input semantics: a finger belongs to the command it pressed, never the
# new command that appears in the same location after a possession change.
HUD = {
    "attack": ("pass", "through", "shoot", "sprint"),
    "support": ("request_pass", "run", "switch", "sprint"),
    "defense": ("switch", "second_press", "slide", "contain"),
    "loose": ("switch", "intercept", "clear", "sprint"),
    "throw": ("throw",), "corner": ("cross", "short_pass"),
    "free_kick": ("shoot", "pass"), "wall": ("jump",),
    "penalty": ("shoot",), "keeper_penalty": ("dive",),
    "goal_kick": ("pass", "loft"), "kickoff": ("pass",),
    "opponent_restart": (), "paused": (), "replay": (), "goal": (),
    "half": (), "full": (),
}
HOLD = {"sprint", "contain", "second_press"}
@dataclass(frozen=True)
class Context:
    state: str
    athlete: int
    epoch: int  # increment on possession owner, restart or controlled athlete change

class InputGate:
    def __init__(self, ctx):
        self.ctx, self.touches = ctx, {}
    def change(self, ctx):
        if ctx != self.ctx:
            self.touches.clear()
        self.ctx = ctx
    def down(self, finger, command, t):
        if finger in self.touches or command not in HUD[self.ctx.state]:
            return False
        if any(a[0] == command for a in self.touches.values()):
            return False
        self.touches[finger] = (command, t, self.ctx)
        return True
    def held(self):
        return {a[0] for a in self.touches.values() if a[0] in HOLD}
    def up(self, finger, t, inside=True):
        action = self.touches.pop(finger, None)
        if not action or not inside or action[2] != self.ctx or action[0] in HOLD:
            return None
        if t < action[1]:
            return None
        return (action[0], min(1., .18 + (t-action[1])/.82))
    def clear(self):
        self.touches.clear()

# Tactics: estimate travel time with acceleration; compare arrival against
# a sampled trajectory. No proprietary parameters or code.
@dataclass(frozen=True)
class Athlete:
    id: int
    x: float
    y: float
    speed: float = 7.
    accel: float = 5.
    reaction: float = .16
    stamina: float = 1.
    keeper: bool = False
    active: bool = True

def arrival(p, x, y):
    if not p.active:
        return float("inf")
    d=max(0., hypot(x-p.x, y-p.y)-.45)
    v=p.speed*(.72+.28*max(0.,min(1.,p.stamina)))
    if v<=0 or p.accel<=0:
        return float("inf")
    ramp=v/p.accel
    ramp_d=.5*p.accel*ramp*ramp
    travel=sqrt(2*d/p.accel) if d<=ramp_d else ramp+(d-ramp_d)/v
    return p.reaction+travel

def intercept(p, path):
    for t,x,y,h in path:
        if h<=1.3 and arrival(p,x,y)<=t:
            return t
    return float("inf")

def switch_target(players, path, current):
    candidates=[(intercept(p,path),p.id) for p in players if p.active and not p.keeper and p.id!=current]
    valid=[a for a in candidates if isfinite(a[0])]
    return min(valid)[1] if valid else None

def cover_target(players, presser, user, x, y):
    eligible=[p for p in players if p.active and not p.keeper and p.id not in (presser,user)]
    return min(eligible,key=lambda p:(arrival(p,x,y),p.id)).id if eligible else None

# Camera prototype: keep the ball in view, not an arbitrarily distant
# controlled athlete. Out-of-frame teammate gets a directional indicator.
# The limits are design targets, not measurements from the reference.
def framing(ball, athlete, aspect=16/9, yaw=0., height=.13):
    elevation=.51
    eye=(sin(yaw)*cos(elevation),sin(elevation),cos(yaw)*cos(elevation))
    right=(cos(yaw),0.,-sin(yaw))
    up=(-sin(yaw)*sin(elevation),cos(elevation),-cos(yaw)*sin(elevation))
    focal=(ball[0],.5,ball[1])
    extent=tan(radians(42)/2)
    def dot(a,b): return sum(x*y for x,y in zip(a,b))
    def needed(point):
        d=tuple(x-y for x,y in zip(point,focal))
        return dot(d,eye)+max(abs(dot(d,right))/(extent*aspect*.76),abs(dot(d,up))/(extent*.72))+1.2
    need_ball=max(26.,needed((ball[0],height,ball[1])))
    need_athlete=max(needed((athlete[0],h,athlete[1])) for h in (.1,2.1))
    dist=max(need_ball,min(38.,need_athlete))
    def visible(point):
        d=tuple(x-y for x,y in zip(point,focal))
        depth=dist-dot(d,eye)
        return depth>0 and abs(dot(d,right))<=depth*extent*aspect and abs(dot(d,up))<=depth*extent
    return dist,visible((ball[0],height,ball[1])),not all(visible((athlete[0],h,athlete[1])) for h in (.1,2.1))

# Quality tier hysteresis to avoid flickering between adjacent presets.
class Quality:
    def __init__(self):
        self.tier=2
        self.bad=self.good=0
    def sample(self, frame_ms, hot=False):
        self.bad=self.bad+1 if frame_ms>36 or hot else 0
        self.good=self.good+1 if frame_ms<26 and not hot else 0
        if self.bad>=3 and self.tier>0:
            self.tier-=1; self.bad=self.good=0
        elif self.good>=12 and self.tier<2:
            self.tier+=1; self.bad=self.good=0
        return self.tier

class Checks(unittest.TestCase):
    def test_hud_contexts(self):
        for state,commands in HUD.items():
            for command in set(sum(HUD.values(),())):
                with self.subTest(state=state,command=command):
                    self.assertEqual(InputGate(Context(state,1,0)).down(1,command,0),command in commands)
    def test_state_transitions(self):
        for s,commands in HUD.items():
            for dst in HUD:
                if s==dst: continue
                for cmd in commands:
                    with self.subTest(s=s,dst=dst,cmd=cmd):
                        g=InputGate(Context(s,1,0));g.down(1,cmd,0)
                        g.change(Context(dst,1,1))
                        self.assertIsNone(g.up(1,.5))
                        self.assertFalse(g.held())
    def test_same_state_new_epoch_and_athlete(self):
        for ctx in (Context("attack",1,1),Context("attack",2,0)):
            g=InputGate(Context("attack",1,0));g.down(1,"shoot",0);g.change(ctx)
            self.assertIsNone(g.up(1,.3))
    def test_multitouch(self):
        g=InputGate(Context("defense",1,0))
        self.assertTrue(g.down(2,"second_press",0));self.assertTrue(g.down(3,"contain",0))
        self.assertFalse(g.down(4,"contain",0));self.assertEqual(g.held(),{"second_press","contain"})
        g.up(2,.4);self.assertEqual(g.held(),{"contain"})
        g.clear();self.assertFalse(g.held())
    def test_power_cancel(self):
        for dt,power in ((0,.18),(.41,.68),(2,1.)):
            g=InputGate(Context("attack",1,0));g.down(1,"shoot",0)
            self.assertAlmostEqual(g.up(1,dt)[1],power)
        g=InputGate(Context("attack",1,0));g.down(1,"shoot",0)
        self.assertIsNone(g.up(1,1,False))
    def test_intercept_not_nearest(self):
        path=[(i*.1,10*i*.1,0,.13) for i in range(1,31)]
        players=[Athlete(1,0,3,speed=3),Athlete(2,9,0),Athlete(3,10,0,keeper=True)]
        self.assertEqual(switch_target(players,path,0),2)
        self.assertIsNone(switch_target(players,path,2))
    def test_no_air_or_inactive_interception(self):
        path=[(i*.1,i,0,3.) for i in range(1,31)]
        self.assertIsNone(switch_target([Athlete(1,1,0)],path,0))
        self.assertIsNone(switch_target([Athlete(1,1,0,active=False)],[(3,1,0,.13)],0))
    def test_stamina_and_mirror(self):
        for x in range(-15,16):
            for y in range(-10,11):
                p=Athlete(1,x,y)
                tired=Athlete(1,x,y,stamina=.1)
                self.assertGreaterEqual(arrival(tired,9,3),arrival(p,9,3))
                self.assertAlmostEqual(arrival(p,9,3),arrival(Athlete(1,-x,-y),-9,-3))
    def test_framing(self):
        for aspect in (1.6,16/9,2.2):
            for yaw in (-.279,0,.279):
                for bx in (-50,0,50):
                    for by in (-32,0,32):
                        for ax in (-50,0,50):
                            for ay in (-32,0,32):
                                for h in (.13,3.,5.):
                                    dist,ball,marker=framing((bx,by),(ax,ay),aspect,yaw,h)
                                    self.assertTrue(ball)
                                    self.assertLessEqual(dist,38.)
                                    if (bx,by)==(ax,ay):self.assertFalse(marker)
        self.assertTrue(framing((-50,-32),(50,32))[2])
    def test_quality_hysteresis(self):
        q=Quality()
        for _ in range(2):self.assertEqual(q.sample(40),2)
        self.assertEqual(q.sample(40),1)
        for _ in range(11):self.assertEqual(q.sample(20),1)
        self.assertEqual(q.sample(20),2)
        for _ in range(6):q.sample(20,True)
        self.assertEqual(q.tier,0)
    def test_cover(self):
        p=[Athlete(1,0,0),Athlete(2,1,0),Athlete(3,4,0),Athlete(4,3,0,keeper=True)]
        self.assertEqual(cover_target(p,1,2,0,0),3)
        self.assertIsNone(cover_target(p[:2],1,2,0,0))

if __name__=="__main__":
    unittest.main(verbosity=2)
