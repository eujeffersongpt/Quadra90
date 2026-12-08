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
        Console.WriteLine($"KEEPER_RELEASE_U03I_PASS cases={cases}");
    }
}
