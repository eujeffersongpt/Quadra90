using System;
using Quadra90.Core;
static class MotionChecks
{
    static int cases;
    static void Check(bool ok,string why){cases++;if(!ok)throw new Exception("MOTION "+why);}
    public static void Run()
    {
        cases=0;
        var m=new Match();
        Check(m.Stage("shoot",new Vec2(1,0),.6),"stage shot");
        m.Tick(new Vec2());
        Check(m.Buffer.Pending&&m.Players[10].Motion.Kind==MotionKind.None,"intent not confirmed");
        for(int i=0;i<15&&m.Buffer.Pending;i++)m.Tick(new Vec2());
        var cue=m.Players[10].Motion;
        Check(cue.Kind==MotionKind.Shoot&&cue.Sequence>0,"confirmed shot event");
        Check(cue.Contact>=cue.Started&&cue.Until>cue.Contact&&Math.Abs(cue.Contact-m.Time)<1e-9,"event timeline");
        Console.WriteLine($"MOTION_CONTESTED_RELEASE athlete=10 last_touch={m.LastTouch} owner={m.Owner} contact={cue.Contact:R}");
        var clear=new Match();
        for(int i=0;i<22;i++)if(i!=10)clear.Players[i].Position=new Vec2(i<11?-25:25,i<11?-25:25);
        Check(clear.Stage("shoot",new Vec2(1,0),.6),"uncontested stage");
        for(int i=0;i<20&&clear.Buffer.Pending;i++)clear.Tick(new Vec2());
        Check(clear.Players[10].Motion.Kind==MotionKind.Shoot&&clear.LastTouch==10&&clear.Owner==-1,"uncontested actual release");
        Check(Math.Abs(cue.Point.Y-Flight.Radius)<1e-9,"actual release height");
        var cancel=new Match();
        cancel.Stage("shoot",new Vec2(1,0),.6);cancel.Tick(new Vec2());cancel.Possess(16);cancel.Tick(new Vec2());
        Check(!cancel.Buffer.Pending&&cancel.Players[10].Motion.Kind==MotionKind.None,"cancel no release");
        var ai=new Match();ai.Players[17].Position=new Vec2(-35,0);ai.Players[17].Facing=new Vec2(-1,0);ai.Possess(17);ai.Tick(new Vec2());
        Check(ai.Players[17].Motion.Kind==MotionKind.Shoot,"AI shot event");
        var p=new Match();p.Players[6].Position=new Vec2(40,0);p.Players[6].Facing=new Vec2(1,0);p.Players[17].Position=new Vec2(39.1,0);p.Players[17].Facing=new Vec2(1,0);p.Possess(6);
        Check(p.Tackle(17,true)==ChallengeResult.Foul&&p.Players[17].Motion.Kind==MotionKind.Slide,"slide cue");
        for(int i=0;i<60&&!p.RestartReady;i++)p.Tick(new Vec2());
        int id=p.RestartTaker;
        Check(p.TakeRestart("shoot",new Vec2(1,0),.6),"penalty launch");
        Check(p.Players[id].Motion.Kind==MotionKind.Shoot&&Math.Abs(p.Players[id].Motion.Point.X-41.5)<1e-9,"penalty cue from spot");
        Check(p.Players[id].Motion.Sequence>p.Players[17].Motion.Sequence,"monotonic sequence");
        Check(Math.Abs(MotionTiming.KickPhase(1,1,.78)-.16)<1e-9,"contact marker");
        Check(MotionTiming.KickPhase(.924,1,.78,windup:.075)==0,"quick shot begins at the start of the clip");
        Check(Math.Abs(MotionTiming.KickPhase(.9625,1,.78,windup:.075)-.08)<1e-9,"quick shot reaches midpoint halfway through windup");
        Check(MotionTiming.KickPhase(.8,1,.78)==0&&MotionTiming.KickPhase(2,1,.78)==.78,"phase bounds");
        for(int j=0;j<22;j++)for(int k=0;k<4;k++)Check(MotionTiming.ShotClip(j,k)>=5&&MotionTiming.ShotClip(j,k)<=8,"variant bounds");
        m.Reset();Check(m.Players[10].Motion.Kind==MotionKind.None,"reset clears cues");
        Check(MotionTiming.LocomotionClip(0,3)==0,"full stop exits sprint");
        Check(MotionTiming.LocomotionClip(0.24,0)==0&&MotionTiming.LocomotionClip(0.24,1)==1,"idle band retains prior state");
        Check(MotionTiming.LocomotionClip(2.1,1)==1&&MotionTiming.LocomotionClip(2.1,2)==2,"walk jog band retains prior state");
        Check(MotionTiming.LocomotionClip(5.2,2)==2&&MotionTiming.LocomotionClip(5.2,3)==3,"jog sprint band retains prior state");
        Check(MotionTiming.LocomotionClip(7,0)==3,"fast transition does not get stuck in intermediate clips");
        Check(MotionTiming.LocomotionClip(1.2,3)==1,"braking selects walk");
        int gait=2;for(int i=0;i<100;i++)gait=MotionTiming.LocomotionClip(i%2==0?5.15:5.25,gait);
        Check(gait==2,"repeated oscillation does not restart sprint");
        Check(Math.Abs(MotionTiming.TransferGaitPhase(1.25,1,.8)-.2)<1e-9,"gait phase maps between loop lengths");
        Check(MotionTiming.TransferGaitPhase(1,0,.8)==0,"invalid cycle falls back to first frame");
        Console.WriteLine($"MOTION_U05C_PASS cases={cases}");
    }
}
