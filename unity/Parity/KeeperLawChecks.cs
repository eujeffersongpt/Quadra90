using System;
using Quadra90.Core;
static class KeeperLawChecks
{
    static int cases;
    static void Check(bool ok,string why){cases++;if(!ok)throw new Exception("KEEPER LAW "+why);}
    static Match Incoming(int team,bool teammate,bool deliberate,double height)
    {
        var m=new Match();double side=team==0?-1:1;
        foreach(var p in m.Players){p.Position=new Vec2(0,p.Team==0?25:-25);p.Velocity=new Vec2();}
        int keeper=team*11,passer=(teammate?team:1-team)*11+6;
        m.Players[keeper].Position=new Vec2(side*48,0);
        m.Players[passer].Position=new Vec2(side*42,0);m.Players[passer].Facing=new Vec2(side,0);
        m.Possess(passer);m.Ball.Position=new Vec2(side*47.45,0);m.Ball.Height=height;
        m.Launch(passer,new Vec2(side*6,0),0,deliberate:deliberate);
        return m;
    }
    public static void Run()
    {
        cases=0;
        for(int team=0;team<2;team++)
        {
            int k=team*11;double side=team==0?-1:1;
            var own=Incoming(team,true,true,Flight.Radius);
            Check(!own.CanHandle(k,own.Ball.Position),"teammate kick blocks hands");
            own.Tick(new Vec2());
            Check(own.Owner==k&&!own.Hands,"actual teammate reception by feet");
            var opp=Incoming(team,false,true,Flight.Radius);
            Check(opp.CanHandle(k,opp.Ball.Position),"opponent shot permits hands");
            opp.Tick(new Vec2());
            Check(opp.Owner==k&&opp.Hands,"actual opponent ball collected");
            var high=Incoming(team,true,true,1.6);
            high.Tick(new Vec2());
            Check(high.Owner!=k&&!high.Hands,"no extended aerial hand reach on backpass");
            var loose=Incoming(team,true,false,Flight.Radius);
            loose.Tick(new Vec2());
            Check(loose.Owner==k&&loose.Hands,"non-deliberate release permits collection");
            Check(!opp.CanHandle(k,new Vec2(-side*40,0)),"opposite box blocked");
            Check(!opp.CanHandle(k,new Vec2(side*35.99,0)),"outside box blocked");
            own.Possess((1-team)*11+6);
            own.Launch((1-team)*11+6,new Vec2(side*8,0),0);
            Check(own.CanHandle(k,new Vec2(side*48,0)),"opponent controlled play resets block");
        }
        Console.WriteLine($"KEEPER_LAW_U03F_PASS cases={cases}");
    }
}
