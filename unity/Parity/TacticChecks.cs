using System;
using Quadra90.Core;
static class TacticChecks
{
    static int cases;
    static void Check(bool ok,string label){cases++;if(!ok)throw new Exception("TACTICS "+label);}
    public static void Run()
    {
        cases=0;
        for(int team=0;team<2;team++)
        {
            var m=new Match();double side=team==0?1:-1;int id=team*11+6,other=(1-team)*11;
            foreach(var p in m.Players){p.Position=new Vec2(-30*side,p.Team==team?-30:30);p.Velocity=new Vec2();}
            var carrier=m.Players[id];carrier.Position=new Vec2();carrier.Facing=new Vec2(side,0);
            var open=m.Players[team*11+7];open.Position=new Vec2(10*side,4);
            var blocked=m.Players[team*11+8];blocked.Position=new Vec2(13*side,-2);
            var off=m.Players[team*11+9];off.Position=new Vec2(48*side,0);
            m.Players[other].Position=new Vec2(50*side,0);
            m.Players[other+1].Position=new Vec2(35*side,20);
            m.Players[other+2].Position=new Vec2(6*side,-.9);
            var plan=PassPlanner.Select(m.Players,id,new Vec2(),new Vec2(side,0),17.6,false,true);
            Check(plan.Valid&&plan.Receiver==open.Id,"open lane preferred");
            Check(PassPlanner.LaneClearance(m.Players,team,new Vec2(),open.Position,17.6)>PassPlanner.LaneClearance(m.Players,team,new Vec2(),blocked.Position,17.6),"lane ranking");
            Check(!PassPlanner.Select(m.Players,id,new Vec2(),new Vec2(0,-1),17.6,false,true).Valid,"direction respected");
            Check(PassPlanner.ShotRange(team,new Vec2(35*side,0))&&!PassPlanner.ShotRange(team,new Vec2(-35*side,0)),"correct goal direction");
            Check(!PassPlanner.ShotRange(team,new Vec2(35*side,25)),"wide shot excluded");
        }
        var ai=new Match();
        foreach(var p in ai.Players)p.Position=new Vec2(p.Team==0?-35:30,p.Team==0?27:-29);
        var c=ai.Players[17];c.Position=new Vec2(20,0);c.Facing=new Vec2(-1,0);
        ai.Players[18].Position=new Vec2(5,3);
        ai.Possess(17);
        for(int i=0;i<40&&c.Motion.Kind==MotionKind.None;i++)ai.Tick(new Vec2());
        Check(c.Motion.Kind==MotionKind.Pass,"AI chooses pass outside shooting range");
        Console.WriteLine($"TACTICS_U03E_PASS cases={cases}");
    }
}
