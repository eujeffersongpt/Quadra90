using System;
using Quadra90.Core;
static class PeriodChecks
{
    static int cases;
    static void Check(bool ok,string why){cases++;if(!ok)throw new Exception("PERIOD "+why);}
    static Match ReachSecondHalf()
    {
        var m=new Match(3);
        m.Score[0]=2;m.Score[1]=1;
        for(int i=0;i<3000&&m.Phase!=MatchPhase.HalfTime;i++)m.Tick(new Vec2());
        Check(m.Phase==MatchPhase.HalfTime&&m.Half==2&&m.ActiveTicks==180,"half reached");
        Check(m.Score[0]==2&&m.Score[1]==1&&m.MatchSeconds==2700,"score and 45-minute display preserved");
        Check(m.Players[0].Home.X==48&&m.Players[11].Home.X==-48&&m.Players[0].AttackSign==-1&&m.Players[11].AttackSign==1,"ends switched");
        Check(m.CanHandle(0,new Vec2(40,0))&&!m.CanHandle(0,new Vec2(-40,0)),"own box mirrored");
        Check(!m.Stage("shoot",new Vec2(1,0),.5)&&!m.Switch(6),"interval commands rejected");
        long active=m.ActiveTicks;
        for(int i=0;i<200&&m.Phase==MatchPhase.HalfTime;i++)m.Tick(new Vec2());
        Check(m.Restart==RestartKind.Kickoff&&m.RestartTeam==1&&m.ActiveTicks==active,"second half kickoff");
        for(int i=0;i<120&&m.Phase!=MatchPhase.Playing;i++)m.Tick(new Vec2());
        Check(m.Phase==MatchPhase.Playing&&m.ActiveTicks==active,"restart does not run match clock");
        return m;
    }
    public static void Run()
    {
        cases=0;
        var m=ReachSecondHalf();
        for(int i=0;i<3000&&m.Phase!=MatchPhase.Finished;i++)m.Tick(new Vec2());
        Check(m.Phase==MatchPhase.Finished&&m.ActiveTicks==360&&m.MatchSeconds==5400,"90-minute final");
        long ticks=m.TickNumber;var ball=m.Ball.Position;
        for(int i=0;i<120;i++)m.Tick(new Vec2(1,0),true);
        Check(m.TickNumber==ticks&&(m.Ball.Position-ball).Length==0&&m.Owner==-1,"final is frozen");
        Check(TouchControls.ForMatch(m)==ControlContext.Disabled&&!m.Stage("pass",new Vec2(1,0),.5),"final disables input");
        Check(!m.TryStartRematch((OpponentDifficulty)99)&&m.Phase==MatchPhase.Finished,"invalid setting cannot discard result");
        int soundGeneration=m.Sounds.Generation;
        Check(m.TryStartRematch(OpponentDifficulty.Challenging),"valid difficulty starts a rematch after full time");
        Check(m.Phase==MatchPhase.Playing&&m.Difficulty==OpponentDifficulty.Challenging&&m.Sounds.Generation>soundGeneration,"new match applies difficulty and resets sound feed");
        Check(m.Half==1&&m.ActiveTicks==0&&m.Score[0]==0&&m.Players[0].Home.X==-48,"rematch restores original ends");
        Check(!m.TryStartRematch(OpponentDifficulty.Relaxed)&&m.Difficulty==OpponentDifficulty.Challenging,"difficulty cannot change in an active match");
        Check(Match.ReadDifficulty(-1)==OpponentDifficulty.Standard&&Match.ReadDifficulty(99)==OpponentDifficulty.Standard,"invalid stored preference falls back to standard");
        for(int team=0;team<2;team++)
        {
            var g=ReachSecondHalf();int id=team*11+10;double side=g.AttackSign(team);
            foreach(var p in g.Players){p.Position=new Vec2(0,p.Team==0?25:-25);p.Velocity=new Vec2();}
            g.Players[id].Position=new Vec2(side*51,0);g.Players[id].Facing=new Vec2(side,0);
            g.Possess(id);g.Launch(id,new Vec2(side*30,0),0);
            int score=g.Score[team];
            for(int i=0;i<8;i++)g.Tick(new Vec2());
            Check(g.Score[team]==score+1&&g.Phase==MatchPhase.Goal,"mirrored goal credits correct team");
            Check(PassPlanner.ShotRange(team,new Vec2(side*35,0),(int)side),"mirrored shot range");
            var f=ReachSecondHalf();int carrier=team*11+6,defender=(1-team)*11+6;
            f.Players[carrier].Position=new Vec2(side*40,0);f.Players[carrier].Facing=new Vec2(side,0);
            f.Players[defender].Position=new Vec2(side*39.1,0);f.Players[defender].Facing=new Vec2(side,0);f.Possess(carrier);
            Check(f.Tackle(defender,true)==ChallengeResult.Foul&&f.Restart==RestartKind.Penalty&&Math.Abs(f.RestartSpot.X-side*41.5)<1e-9,"mirrored penalty");
            var o=ReachSecondHalf();foreach(var p in o.Players)p.Position=new Vec2(-10*side,p.Id);
            o.Players[(1-team)*11].Position=new Vec2(48*side,0);o.Players[(1-team)*11+1].Position=new Vec2(30*side,0);
            o.Players[carrier].Position=new Vec2(20*side,0);o.Players[team*11+7].Position=new Vec2(31*side,0);
            Check((Rules.OffsideSnapshot(o.Players,carrier,new Vec2(20*side,0))&(1u<<(team*11+7)))!=0,"mirrored offside");
        }
        Console.WriteLine($"PERIOD_U03G_PASS cases={cases}");
    }
}
