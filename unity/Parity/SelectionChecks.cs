using System;
using Quadra90.Core;
static class SelectionChecks
{
    static int cases;
    static void Check(bool ok,string why){cases++;if(!ok)throw new Exception("SELECTION "+why);}
    static Match Set(int receiver)
    {
        var m=new Match();
        foreach(var p in m.Players){p.Position=new Vec2(-20,p.Team==0?25:-25);p.Velocity=new Vec2();}
        m.Players[10].Position=new Vec2(-2,0);m.Players[10].Facing=new Vec2(1,0);
        m.Players[receiver].Position=new Vec2(1,0);
        m.Players[11].Position=new Vec2(48,0);
        m.Players[12].Position=new Vec2(35,12);
        m.Possess(10);
        return m;
    }
    public static void Run()
    {
        cases=0;
        var m=Set(7);
        Check(m.SuggestedSwitch()==-1&&!m.Switch(7),"no switch away from carrier");
        m.Launch(10,new Vec2(14,0),0);
        Check(m.User==10,"launch does not transfer control");
        for(int i=0;i<30&&m.Owner<0;i++)m.Tick(new Vec2());
        Check(m.Owner==7&&m.User==7,"actual teammate reception transfers control");
        Check(TouchControls.ForMatch(m)==ControlContext.Attack,"receiver can attack");
        Check(m.Stage("pass",new Vec2(1,0),.5),"receiver can stage action");
        var opp=Set(17);
        opp.Launch(10,new Vec2(14,0),0);
        for(int i=0;i<30&&opp.Owner<0;i++)opp.Tick(new Vec2());
        Check(opp.Owner==17&&opp.User==10&&TouchControls.ForMatch(opp)==ControlContext.Defend,"opposition reception retains user");
        var manual=new Match();
        manual.Possess(6);
        Check(TouchControls.ForMatch(manual)==ControlContext.Loose&&manual.SuggestedSwitch()==6&&manual.Switch(6),"teammate ownership recoverable");
        var defend=new Match();
        foreach(var p in defend.Players)p.Position=new Vec2(-20,p.Team==0?25:-25);
        defend.Players[17].Position=new Vec2(0,0);defend.Players[17].Facing=new Vec2(1,0);defend.Possess(17);
        defend.Players[6].Position=new Vec2(1,0);defend.Players[6].Ready=5;
        defend.Players[7].Position=new Vec2(2,0);
        Check(defend.SuggestedSwitch()==7,"available athlete rather than closest recovering player");
        Check(defend.Switch(7),"manual switch in defense");
        var t=new TouchControls();t.SetContext(ControlContext.Attack);
        t.Down(1,t.Center(3),0);t.Down(2,t.Center(1),0);
        t.CancelAction();
        Check(t.Sprint&&t.Held==MobileAction.None&&t.Up(2,t.Center(1),.5,false).Action==MobileAction.None,"cancel stale action preserve sprint");
        foreach(int side in new[]{-1,1})
        {
            var edge=new Match();
            var runner=edge.Players[edge.User];
            runner.Position=Match.ClampField(new Vec2(0,side*Match.HalfWidth));
            runner.Velocity=new Vec2(3,side*5);
            var touchline=runner.Position.Y;
            edge.Tick(new Vec2(1,side),true);
            Check(runner.Position.Y==touchline&&runner.Velocity.Y==0,"touchline cancels outward speed");
            Check(runner.Position.X>0&&runner.Velocity.X>2,"touchline preserves tangential movement");
            edge.Tick(new Vec2(0,-side));
            Check((runner.Position.Y-touchline)*side<0,"can turn inward on the next frame");

            var goalLine=new Match();
            runner=goalLine.Players[goalLine.User];
            runner.Position=Match.ClampField(new Vec2(side*Match.HalfLength,12));
            runner.Velocity=new Vec2(side*5,3);
            var boundary=runner.Position.X;
            goalLine.Tick(new Vec2(side,1),true);
            Check(runner.Position.X==boundary&&runner.Velocity.X==0,"goal line cancels outward speed");
            Check(runner.Position.Y>12&&runner.Velocity.Y>2,"goal line preserves tangential movement");
            goalLine.Tick(new Vec2(-side,0));
            Check((runner.Position.X-boundary)*side<0,"can turn away from the goal line immediately");
        }
        var sprinting=new Match();
        var sprinter=sprinting.Players[sprinting.User];
        for(int i=0;i<30;i++)sprinting.Tick(new Vec2(1,0),true);
        Check(sprinter.Stamina<.99,"running with sprint costs stamina");
        var blocked=new Match();
        var blockedRunner=blocked.Players[blocked.User];
        blockedRunner.Position=Match.ClampField(new Vec2(0,Match.HalfWidth));
        for(int i=0;i<30;i++)blocked.Tick(new Vec2(0,1),true);
        Check(blockedRunner.Stamina==1,"pushing against the boundary is not a sprint");
        var sliding=new Match();
        var slider=sliding.Players[sliding.User];slider.SlideUntil=2;
        for(int i=0;i<30;i++)sliding.Tick(new Vec2(1,0),true);
        Check(slider.Stamina==1,"held sprint during slide recovery does not drain stamina");
        Console.WriteLine($"SELECTION_U06C_PASS cases={cases}");
    }
}
