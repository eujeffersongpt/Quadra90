using System;
using Quadra90.Core;
static class RulesChecks
{
    static int cases;
    static void Check(bool ok,string label){cases++;if(!ok)throw new Exception("RULES "+label);}
    public static void Run()
    {
        cases=0;
        for(int team=0;team<2;team++)
        {
            var m=new Match();
            int start=team*11,opponent=(1-team)*11;
            double side=team==0?1:-1;
            for(int i=0;i<22;i++)m.Players[i].Position=new Vec2(-10*side,i%11);
            m.Players[opponent].Position=new Vec2(48*side,0);
            m.Players[opponent+1].Position=new Vec2(30*side,0);
            m.Players[start+6].Position=new Vec2(20*side,0);
            m.Players[start+7].Position=new Vec2(31*side,0);
            m.Players[start+8].Position=new Vec2(30*side,0);
            m.Players[start+9].Position=new Vec2(-1*side,0);
            var mask=Rules.OffsideSnapshot(m.Players,start+6,new Vec2(20*side,0));
            Check((mask&(1u<<(start+7)))!=0,"beyond second defender");
            Check((mask&(1u<<(start+8)))==0,"level onside");
            Check((mask&(1u<<(start+9)))==0,"own half");
            Check(Rules.OffsideSnapshot(m.Players,start+6,new Vec2(32*side,0))==0,"behind ball");
            m.Possess(start+6);
            m.Launch(start+6,new Vec2(12*side,0),0);
            Check(m.IsOffsideCandidate(start+7),"actual launch snapshot");
            m.Possess(opponent+1);
            Check(!m.IsOffsideCandidate(start+7),"controlled defensive possession resets");
            Check(Rules.InOwnPenaltyArea(team,new Vec2(-40*side,0)),"own box");
            Check(!Rules.InOwnPenaltyArea(team,new Vec2(40*side,0)),"opponent box");
            Check(!Rules.InOwnPenaltyArea(team,new Vec2(-40*side,21)),"outside box width");
        }
        Check(double.IsPositiveInfinity(Rules.FirstExit(new Vec2(51,0),new Vec2(52.55,0))),"partial ball not out");
        Check(Math.Abs(Rules.FirstExit(new Vec2(52,0),new Vec2(54,0))-.305)<1e-9,"whole-ball crossing fraction");
        Check(Math.Abs(Rules.FirstExit(new Vec2(0,33),new Vec2(0,35))-.555)<1e-9,"touchline crossing fraction");
        var game=new Match();
        for(int i=0;i<22;i++)game.Players[i].Position=new Vec2(-15,i<11?-25:25);
        game.Players[10].Position=new Vec2(18,0);game.Players[10].Facing=new Vec2(1,0);
        game.Players[8].Position=new Vec2(32,0);
        game.Players[11].Position=new Vec2(48,10);
        game.Players[12].Position=new Vec2(25,12);
        game.Possess(10);game.Launch(10,new Vec2(25,0),0);
        Check(game.IsOffsideCandidate(8),"flag at actual kick");
        // Controlled test: place flagged attacker at the first eligible swept contact.
        game.Players[8].Position=game.Ball.Position+new Vec2(.65,0);
        game.Tick(new Vec2());
        Check(game.Phase==MatchPhase.Restart&&game.Restart==RestartKind.IndirectFreeKick&&game.RestartTeam==1,"flagged reception stops play");
        Console.WriteLine($"RULES_U03B_PASS cases={cases}");
    }
}
