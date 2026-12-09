using System;
using Quadra90.Core;
static class FirstTouchChecks
{
    static int cases;
    static void Check(bool ok,string why){cases++;if(!ok)throw new Exception("FIRST TOUCH "+why);}
    static Match Incoming()
    {
        var m=new Match();
        foreach(var p in m.Players){p.Position=new Vec2(-25,p.Team==0?25:-25);p.Velocity=new Vec2();}
        m.Players[10].Position=new Vec2(0,0);m.Players[10].Facing=new Vec2(1,0);
        m.Players[7].Position=new Vec2(-10,0);m.Players[7].Facing=new Vec2(1,0);
        m.Possess(7);m.Launch(7,new Vec2(24,0),0);
        return m;
    }
    static Match IsolatedCarrier()
    {
        var m=new Match();
        foreach(var p in m.Players)
        {
            p.Position=new Vec2(-25,p.Team==0?24:-24);p.Home=p.Position;
            p.Velocity=new Vec2();p.Ready=99;
        }
        var player=m.Players[m.User];
        player.Position=new Vec2(0,0);player.Facing=new Vec2(1,0);
        player.Velocity=new Vec2(5.6,0);
        m.Possess(player.Id);
        return m;
    }
    static void CheckCutAndShot()
    {
        var m=IsolatedCarrier();
        var p=m.Players[m.User];
        double maxGap=0;
        for(int i=0;i<8;i++)
        {
            m.Tick(new Vec2(0,1));
            maxGap=Math.Max(maxGap,(p.Position-m.Ball.Position).Length);
        }
        Check(p.Velocity.X<4.0&&p.Velocity.Y>1.8,"eight ticks into a deliberate right-angle cut");
        Check(m.Owner==m.User&&maxGap<.90,"keep possession and a close ball during the cut");
        Check(p.Velocity.Length<=5.6,"cut does not increase top speed");
        int stopTicks=0;
        while(p.Velocity.Length>.10&&stopTicks<30)
        {
            m.Tick(new Vec2());
            stopTicks++;
        }
        Check(stopTicks<30&&m.Owner==m.User,"brake from the cut while retaining possession");
        Check(m.Stage("shoot",new Vec2(1,0),.70),"accept charged shot after braking");
        for(int i=0;i<25&&p.Motion.Kind!=MotionKind.Shoot;i++)m.Tick(new Vec2());
        Check(p.Motion.Kind==MotionKind.Shoot&&p.Motion.Contact>0&&!m.Buffer.Pending,"release exactly one confirmed shot after the cut");
        var straight=IsolatedCarrier();
        straight.Tick(new Vec2(1,0));
        Check(Math.Abs(straight.Players[straight.User].Velocity.X-5.6)<.0001,"aligned movement unaffected");
    }
    static int ShootFromTouch(double hold,double initialTime)
    {
        var m=IsolatedCarrier();
        var p=m.Players[m.User];
        var controls=new TouchControls();
        controls.SetContext(TouchControls.ForMatch(m));
        controls.Down(1,controls.Center(1),initialTime);
        var command=controls.Up(1,controls.Center(1),initialTime+hold,false);
        Check(command.Action==MobileAction.Shoot,"touch released on the shot button");
        Check(m.Stage("shoot",command.Aim,command.Power),"touch shot accepted");
        int ticks=0;
        double started=-1;
        while(p.Motion.Kind!=MotionKind.Shoot&&ticks<15)
        {
            m.Tick(new Vec2(1,0));
            ticks++;
            if(ticks==1)started=m.Buffer.WindupStartedAt;
        }
        Check(p.Motion.Kind==MotionKind.Shoot&&m.Owner!=m.User&&!m.Buffer.Pending,"touch shot releases once");
        Check(Math.Abs(p.Motion.Started-started)<1e-9&&Math.Abs(p.Motion.Contact-m.Time)<1e-9,"animation cue records actual windup and contact");
        long sequence=p.Motion.Sequence;
        for(int i=0;i<15;i++)m.Tick(new Vec2());
        Check(p.Motion.Sequence==sequence,"no duplicate shot after release");
        return ticks;
    }
    static void CheckTapLatency()
    {
        int tap=ShootFromTouch(.04,0), charged=ShootFromTouch(.50,0);
        Check(tap==6&&charged==9,"tap reaches contact three simulation ticks earlier");
        Console.WriteLine($"TOUCH_SHOT_CONTACT tap_ticks={tap} charged_ticks={charged} tick_hz=60");
    }
    public static void Run()
    {
        cases=0;
        CheckCutAndShot();
        CheckTapLatency();
        var m=Incoming();
        Check((m.Players[m.User].Position-m.Ball.Position).Length>7.5,"distant incoming pass");
        Check(m.PredictReception(10),"predict imminent reception");
        Check(m.Stage("shoot",new Vec2(1,0),.7)&&m.Buffer.FirstTouch,"buffer distant incoming ball");
        Check(m.Players[10].Motion.Kind==MotionKind.None,"no fictitious contact");
        for(int i=0;i<39&&m.Players[10].Motion.Kind==MotionKind.None;i++)m.Tick(new Vec2());
        Check(m.Players[10].Motion.Kind==MotionKind.Shoot&&m.Players[10].Motion.Contact>0,"actual first-time release");
        Check(!m.Buffer.Pending,"release consumes buffer");
        var away=Incoming();away.Ball.Velocity=new Vec2(-24,0);
        Check(!away.PredictReception(10)&&!away.Stage("shoot",new Vec2(1,0),.7),"distant receding ball rejected");
        var b=new KickBuffer();
        Check(b.Stage("shoot",10,10,0,false,true,0,new Vec2(1,0),.7),"owned shot");
        Check(b.Advance(.01,10,10,true,false)==KickPhase.Windup,"regular windup");
        Check(b.Advance(.02,10,-1,true,false)==KickPhase.Cancelled&&!b.Pending,"loose ball cancels regular windup");
        Check(b.Advance(.2,10,10,true,false)==KickPhase.Idle,"reception cannot revive old shot");
        Check(b.Stage("pass",10,-1,2,true,true,1,new Vec2(1,0),.5),"first touch stage");
        Check(b.Advance(1.01,10,-1,true,false)==KickPhase.Waiting,"wait for receipt");
        Check(b.Advance(1.1,10,10,true,false)==KickPhase.Windup,"receipt starts preparation");
        Check(b.Advance(1.12,10,-1,true,false)==KickPhase.Cancelled,"first-touch loss during windup cancels");
        foreach(double aspect in new[]{1.6,16.0/9,2.2})
        {
            var t=new TouchControls();t.Layout(aspect);t.SetContext(ControlContext.Loose);
            t.Down(1,t.Center(1),2);t.SetContext(ControlContext.Attack);
            Check(t.Held==MobileAction.Shoot&&t.ActionId==1,"same-athlete receipt preserves held shot");
            Check(t.Up(1,t.Center(1),2.7,false).Action==MobileAction.Shoot,"release after receipt");
            t.SetContext(ControlContext.Loose);t.Down(2,t.Center(1),3);
            t.SetContext(ControlContext.Defend);
            Check(t.Up(2,t.Center(1),3.7,false).Action==MobileAction.None,"opponent receipt cancels shot");
        }
        Console.WriteLine($"FIRST_TOUCH_U06D_PASS cases={cases}");
    }
}
