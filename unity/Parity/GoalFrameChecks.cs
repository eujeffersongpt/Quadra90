using System;
using Quadra90.Core;
static class GoalFrameChecks
{
    static int cases;
    static void Check(bool ok,string label){cases++;if(!ok)throw new Exception("GOAL FRAME "+label);}
    static double Speed(BallState s)=>Math.Sqrt(s.Velocity.LengthSquared+s.Vertical*s.Vertical);
    public static void Run()
    {
        cases=0;
        foreach(int side in new[]{-1,1})
        {
            foreach(double z in new[]{-Match.GoalHalfWidth,Match.GoalHalfWidth})
            {
                var a=new BallState(new Vec2(side*52.05,z),new Vec2(side*60,0),.11,0,.3);
                var b=Flight.Advance(a);
                var hit=GoalFrame.Sweep(a,b);
                Check(hit.Valid&&hit.Member!=2&&hit.Fraction>0&&hit.Fraction<1,"high speed post swept");
                var r=GoalFrame.Rebound(a,b,hit);
                Check(r.Velocity.X*side<0&&Speed(r)<Speed(b),"post reflection loses energy");
                Check(Math.Abs(r.Position.X)<Match.HalfLength&&r.Height>=Flight.Radius,"post remains on field");
                Check(!GoalFrame.Sweep(r,Flight.Advance(r)).Valid,"outgoing ball no repeat impact");
                var m=new Match();
                int id=side>0?10:21;
                foreach(var athlete in m.Players){athlete.Position=new Vec2(0,20);athlete.Velocity=new Vec2();}
                m.Possess(id);m.Ball=a;m.Launch(id,a.Velocity,0,a.Spin);
                m.Tick(new Vec2());
                Check(m.Phase==MatchPhase.Playing&&m.Score[0]==0&&m.Score[1]==0&&m.LastTouch==id&&m.Ball.Velocity.X*side<0,"actual post not goal");
            }
            var high=new BallState(new Vec2(side*52.05,0),new Vec2(side*45,0),2.44,0,0);
            var next=Flight.Advance(high);var bar=GoalFrame.Sweep(high,next);
            Check(bar.Valid&&bar.Member==2,"crossbar swept");
            Check(GoalFrame.Rebound(high,next,bar).Velocity.X*side<0,"crossbar reflection");
            var clear=new BallState(new Vec2(side*52.05,0),new Vec2(side*45,0),1,0,0);
            Check(!GoalFrame.Sweep(clear,Flight.Advance(clear)).Valid,"clear goal mouth");
            clear.Height=3;
            Check(!GoalFrame.Sweep(clear,Flight.Advance(clear)).Valid,"above crossbar no hit");
            clear.Height=.11;clear.Position=new Vec2(side*52.05,4.1);
            Check(!GoalFrame.Sweep(clear,Flight.Advance(clear)).Valid,"outside post no hit");
        }
        Console.WriteLine($"GOAL_FRAME_U03H_PASS cases={cases}");
    }
}
