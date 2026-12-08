using System;
using Quadra90.Core;
static class KeeperReleaseChecks
{
    static int cases;
    static void Check(bool ok,string why){cases++;if(!ok)throw new Exception("KEEPER RELEASE "+why);}
    public static void Run()
    {
        cases=0;
        foreach(int team in new[]{0,1})
        {
            int k=team*11;
            double sign=team==0?-1:1;
            var m=new Match();
            foreach(var p in m.Players){p.Position=new Vec2(0,p.Team==0?30:-30);p.Velocity=new Vec2();}
            m.Players[k].Position=new Vec2(sign*48,0);
            m.Players[k].Facing=new Vec2(-sign,0);
            m.Possess(k,true);
            Check(m.Hands,"initial collection");
            m.Launch(k,new Vec2(-sign*10,0),0,blocksHandling:false);
            Check(!m.CanHandle(k,new Vec2(sign*48,0)),"release blocks own hands");
            for(int i=0;i<15;i++)m.Tick(new Vec2());
            Check(m.Owner<0,"no premature reception");
            m.Ball=new BallState(m.Players[k].Position+new Vec2(-sign*.4,0),new Vec2(),1.6,0,0);
            m.Tick(new Vec2());
            Check(m.Owner!=k&&!m.Hands,"high ball cannot be rehandled");
            m.Ball=new BallState(m.Players[k].Position+new Vec2(-sign*.1,0),new Vec2(),Flight.Radius,0,0);
            m.Tick(new Vec2());
            Check(m.Owner==k&&!m.Hands,"keeper may receive by foot");
            Check(!m.CanHandle(k,new Vec2(sign*48,0)),"foot reception retains restriction");
            m.Launch(k,new Vec2(-sign*6,0),0,deliberate:false);
            Check(!m.CanHandle(k,new Vec2(sign*48,0)),"second loose release retains restriction");
            m.Possess((1-team)*11+6);
            m.Launch((1-team)*11+6,new Vec2(sign*8,0),0);
            Check(m.CanHandle(k,new Vec2(sign*48,0)),"opponent touch restores eligibility");
            m.Reset();Check(m.CanHandle(k,new Vec2(sign*48,0)),"new match clears restriction");
        }
        foreach(string action in new[]{"pass","through"})
        {
            var distribution=new Match();
            foreach(var p in distribution.Players){p.Position=new Vec2(0,p.Team==0?25:-25);p.Velocity=new Vec2();}
            var keeper=distribution.Players[0];
            keeper.Position=new Vec2(-48,0);keeper.Facing=new Vec2(1,0);
            distribution.Possess(0,true);
            Check(distribution.Switch(0),"user can control keeper holding ball");
            Check(distribution.Stage(action,new Vec2(1,0),.6),"keeper can queue short distribution");
            for(int i=0;i<30&&distribution.Hands;i++)distribution.Tick(new Vec2());
            Check(keeper.Motion.Kind==MotionKind.Throw,"short distribution uses throw animation cue");
            Check(!distribution.Hands&&distribution.Owner<0&&distribution.LastTouch==0,"throw releases possession");
            Check(distribution.Ball.Velocity.X>0&&distribution.Ball.Vertical>0,"throw has forward flight and lift");
            long cursor=0;
            Check(distribution.Sounds.Read(ref cursor,out var cue)&&cue.Kind==SoundKind.Throw,"throw emits distribution audio cue");
            Check(!distribution.CanHandle(0,keeper.Position),"keeper cannot rehandle own distribution");
        }
        foreach(int attackSign in new[]{-1,1})
        {
            double goal=-attackSign*Match.HalfLength;
            Vec2 central=new Vec2(goal+attackSign*13,0);
            double baseline=(Match.KeeperSetPoint(attackSign,central,false).X-goal)*attackSign;
            Check(Math.Abs(baseline-4.5)<1e-9,"loose ball keeps the normal set position");
            var danger=Match.KeeperSetPoint(attackSign,central,true);
            Check((danger.X-goal)*attackSign>baseline+2.5&&danger.Y==0,"keeper closes a central opponent's angle");
            var wide=Match.KeeperSetPoint(attackSign,new Vec2(central.X,20),true);
            Check(Math.Abs((wide.X-goal)*attackSign-baseline)<1e-9&&wide.Y==3,"keeper does not rush a wide attack");
            var close=Match.KeeperSetPoint(attackSign,new Vec2(goal+attackSign*2.5,0),true);
            Check((close.X-goal)*attackSign<2.5&&(close.X-goal)*attackSign>0,"keeper stays between close attacker and goal");
        }
        Console.WriteLine($"KEEPER_RELEASE_U03I_PASS cases={cases}");
    }
}
