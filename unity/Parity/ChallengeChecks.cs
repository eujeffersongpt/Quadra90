using System;
using Quadra90.Core;
static class ChallengeChecks
{
    static int cases;
    static void Check(bool ok,string label){cases++;if(!ok)throw new Exception("CHALLENGE "+label);}
    static Match Setup(int team,double x,bool behind)
    {
        var m=new Match();
        int carrier=(1-team)*11+6,defender=team*11+6;
        double side=team==0?-1:1;
        var c=m.Players[carrier];var d=m.Players[defender];
        c.Position=new Vec2(x,0);c.Facing=new Vec2(side,0);
        d.Position=c.Position+new Vec2(behind?-side*.9:side*.9,0);
        d.Facing=(c.Position-d.Position).Normalized;
        m.Possess(carrier);
        return m;
    }
    public static void Run()
    {
        cases=0;
        for(int team=0;team<2;team++)
        {
            int id=team*11+6;
            var clean=Setup(team,0,false);
            Check(clean.Tackle(id)==ChallengeResult.Won,"standing dislodges");
            Check(clean.Owner==-1&&clean.LastTouch==id&&clean.Ball.Velocity.Length>3,"free ball");
            Check(clean.Players[id].Ready>.4,"standing recovery");
            var slide=Setup(team,0,false);
            Check(slide.Tackle(id,true)==ChallengeResult.Won&&slide.Players[id].SlideUntil>.7,"slide recovery");
            var far=Setup(team,0,false);far.Players[id].Position=new Vec2(0,4);
            Check(far.Tackle(id,true)==ChallengeResult.Rejected&&far.Owner>=0,"no remote steal");
            var foul=Setup(team,0,true);
            Check(foul.Tackle(id,true)==ChallengeResult.Foul,"dangerous rear slide");
            Check(foul.Restart==RestartKind.DirectFreeKick&&foul.RestartTeam==1-team&&foul.Fouls[team]==1,"free kick");
            var penalty=Setup(team,team==0?-40:40,true);
            Check(penalty.Tackle(id,true)==ChallengeResult.Foul&&penalty.Restart==RestartKind.Penalty,"own box penalty");
            Check(Math.Abs(Math.Abs(penalty.RestartSpot.X)-41.5)<1e-9,"penalty spot");
            var ready=Setup(team,0,false);ready.Players[id].Ready=1;
            Check(ready.Tackle(id)==ChallengeResult.Rejected,"recovery blocks tackle");
        }
        Console.WriteLine($"CHALLENGE_U03C_PASS cases={cases}");
    }
}
