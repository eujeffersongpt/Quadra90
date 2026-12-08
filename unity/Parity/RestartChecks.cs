using System;
using Quadra90.Core;
static class RestartChecks
{
    static int cases;
    static void Check(bool ok,string label){cases++;if(!ok)throw new Exception("RESTART "+label);}
    static Match Foul(bool penalty)
    {
        var m=new Match();
        var carrier=m.Players[6];var defender=m.Players[17];
        carrier.Position=new Vec2(penalty?40:0,0);carrier.Facing=new Vec2(1,0);
        defender.Position=carrier.Position-new Vec2(.9,0);defender.Facing=new Vec2(1,0);
        m.Possess(6);
        Check(m.Tackle(17,true)==ChallengeResult.Foul,"foul generated");
        return m;
    }
    static void Ready(Match m)
    {
        for(int i=0;i<60&&!m.RestartReady;i++)m.Tick(new Vec2());
        Check(m.RestartReady&&m.Owner==-1&&m.Phase==MatchPhase.Restart,"stationary ball awaiting command");
    }
    public static void Run()
    {
        cases=0;
        var penalty=Foul(true);
        Check(penalty.Restart==RestartKind.Penalty&&penalty.RestartTeam==0,"penalty awarded");
        Check(!penalty.TakeRestart("shoot",new Vec2(1,0),.7),"early penalty refused");
        Ready(penalty);
        Check(!penalty.Stage("pass",new Vec2(1,0),.7),"penalty pass refused in prototype");
        Check(!penalty.Stage("shoot",new Vec2(-1,0),.7),"backward penalty refused");
        Check(penalty.Stage("shoot",new Vec2(1,0),.7),"penalty command");
        Check(penalty.Phase==MatchPhase.Playing&&penalty.Owner==-1&&penalty.Ball.Velocity.X>20&&Math.Abs(penalty.Ball.Position.X-41.5)<1e-9,"actual shot from spot");
        var free=Foul(false);Ready(free);
        Check(free.Stage("loft",new Vec2(1,.2),.5),"free kick");
        Check(free.Owner==-1&&free.Ball.Vertical>0,"free kick flight");
        var line=new Match();line.Players[16].Position=new Vec2(0,33);line.Players[16].Facing=new Vec2(0,1);line.Possess(16);line.Launch(16,new Vec2(0,25),0);
        for(int i=0;i<10;i++)line.Tick(new Vec2());
        Check(line.Restart==RestartKind.ThrowIn&&line.RestartTeam==0,"throw in awarded");
        Ready(line);
        Check(!line.Stage("shoot",new Vec2(0,-1),.5),"throw shot refused");
        Check(!line.Stage("pass",new Vec2(0,1),.5),"outward throw refused");
        Check(line.Stage("pass",new Vec2(0,-1),.5),"throw command");
        Check(line.Owner==-1&&line.Ball.Height>1.5&&line.Ball.Velocity.Y<0,"airborne inward throw");
        var auto=Foul(false);
        for(int i=0;i<240;i++)auto.Tick(new Vec2());
        Check(auto.Phase==MatchPhase.Playing,"automatic fallback prevents stuck restart");
        Check(Rules.RestartActionAllowed(RestartKind.Corner,"loft")&&!Rules.RestartActionAllowed(RestartKind.ThrowIn,"shoot"),"action context");
        Console.WriteLine($"RESTART_U03D_PASS cases={cases}");
    }
}
