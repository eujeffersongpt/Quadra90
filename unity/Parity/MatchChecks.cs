using System;
using Quadra90.Core;
static class MatchChecks
{
    static void Check(bool ok,string label){if(!ok)throw new Exception(label);}
    static bool Finite(Vec2 a)=>double.IsFinite(a.X)&&double.IsFinite(a.Y);
    public static void Run()
    {
        int ticks=0,accepted=0,playing=0,restarts=0;
        for(int session=0;session<4;session++)
        {
            var m=new Match();
            Check(m.Players.Length==22&&m.Owner==10&&m.Players[0].Keeper&&m.Players[11].Keeper,"roster");
            for(int i=0;i<5400;i++)
            {
                double angle=(i/90+session)*Math.PI/4;
                var direction=new Vec2(Math.Cos(angle),Math.Sin(angle));
                if(i%19==0&&m.Owner==m.User&&m.Stage(new[]{"pass","through","shoot","loft"}[(i/19+session)%4],direction,.65))accepted++;
                if(i%120==0&&m.Owner>=0&&m.Owner<11&&m.Owner!=m.User)m.Switch(m.Owner);
                if(i%31==0&&m.Owner>=11)m.Tackle(m.User,i%93==0);
                m.Tick(direction,i%240<120);
                if(m.Phase==MatchPhase.Playing)playing++;else restarts++;
                Check(Finite(m.Ball.Position)&&Finite(m.Ball.Velocity)&&double.IsFinite(m.Ball.Height)&&m.Ball.Height>=Flight.Radius-.0001,"ball finite");
                Check(m.Owner>=-1&&m.Owner<22,"owner valid");
                Check(!m.Hands||m.Owner>=0&&m.Players[m.Owner].Keeper,"handling");
                foreach(var p in m.Players)Check(Finite(p.Position)&&Finite(p.Velocity)&&p.Stamina>=0&&p.Stamina<=1,"player invariant");
                ticks++;
            }
        }
        var goal=new Match();goal.Players[10].Position=new Vec2(51,0);goal.Players[10].Facing=new Vec2(1,0);goal.Possess(10);goal.Launch(10,new Vec2(30,0),0);
        foreach(var p in goal.Players)if(p.Id!=10)p.Position=new Vec2(0,20);
        for(int i=0;i<8;i++)goal.Tick(new Vec2());
        Check(goal.Score[0]==1&&goal.Phase==MatchPhase.Goal,"goal crossing");
        var line=new Match();line.Players[10].Position=new Vec2(0,33);line.Players[10].Facing=new Vec2(0,1);line.Possess(10);line.Launch(10,new Vec2(0,25),0);
        for(int i=0;i<10;i++)line.Tick(new Vec2());
        Check(line.Phase==MatchPhase.Restart&&line.Restart==RestartKind.ThrowIn&&line.RestartTeam==1,"throw in");
        Check(ticks==21600&&accepted>4&&playing>1000,"stress coverage");
        RulesChecks.Run();
        ChallengeChecks.Run();
        RestartChecks.Run();
        Console.WriteLine($"MATCH_U03_PASS ticks={ticks} accepted={accepted} active={playing} stoppage={restarts}");
    }
}
