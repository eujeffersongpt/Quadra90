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
        foreach(int team in new[]{0,1})
        {
            var shell=new Match();
            int first=team*11, presser=first+6, unavailable=first+7, cover=first+8;
            int carrier=(1-team)*11+6;
            double side=shell.AttackSign(team);
            Vec2 spot=Match.ClampField(new Vec2(-5*side,0));
            foreach(var actor in shell.Players){actor.Position=new Vec2(0,actor.Team==0?27:-27);actor.Velocity=new Vec2();}
            shell.Players[carrier].Position=new Vec2();shell.Possess(carrier);
            shell.Players[first].Position=spot;
            shell.Players[presser].Position=new Vec2(-side,0);
            shell.Players[unavailable].Position=spot;shell.Players[unavailable].SlideUntil=1;
            shell.Players[cover].Position=new Vec2(-5*side,4);
            Check(shell.DefensiveCover(team,presser,spot)==cover,"cover excludes keeper, presser and recovering athlete");
            double distance=(shell.Players[cover].Position-spot).Length;
            shell.Tick(new Vec2());
            Check((shell.Players[cover].Position-spot).Length<distance,"support defender moves into the lane during play");
            shell.Players[cover].Position=new Vec2(0,26);
            Check(shell.DefensiveCover(team,presser,spot)==-1,"no distant defender pulled out of shape");
        }
        long relaxed=FirstCpuPass(OpponentDifficulty.Relaxed), standard=FirstCpuPass(OpponentDifficulty.Standard), challenging=FirstCpuPass(OpponentDifficulty.Challenging);
        Check(challenging>0&&challenging<standard&&standard<relaxed,"opponent decisions are progressively quicker");
        var defaultMatch=new Match();
        Check(defaultMatch.Difficulty==OpponentDifficulty.Standard,"standard preserves the existing default");
        var configured=new Match(difficulty:OpponentDifficulty.Challenging);
        configured.Reset();
        Check(configured.Difficulty==OpponentDifficulty.Challenging,"match reset retains chosen difficulty");
        Console.WriteLine($"TACTICS_U03E_PASS cases={cases}");
    }
    static long FirstCpuPass(OpponentDifficulty difficulty)
    {
        var m=new Match(difficulty:difficulty);
        foreach(var p in m.Players)p.Position=new Vec2(p.Team==0?-35:30,p.Team==0?27:-29);
        var carrier=m.Players[17];carrier.Position=new Vec2(20,0);carrier.Facing=new Vec2(-1,0);
        m.Players[18].Position=new Vec2(5,3);
        m.Possess(17);
        for(int i=0;i<70&&carrier.Motion.Kind==MotionKind.None;i++)m.Tick(new Vec2());
        Check(carrier.Motion.Kind==MotionKind.Pass,"CPU still picks the open outlet: "+difficulty);
        return m.TickNumber;
    }
}
