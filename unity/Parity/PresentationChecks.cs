using System;
using Quadra90.Core;
static class PresentationChecks
{
    static void Check(bool ok,string label){if(!ok)throw new Exception("PRESENTATION "+label);}
    public static void Run()
    {
        Vec2 expected=new Vec2();
        int frames=0;
        foreach(int fps in new[]{30,60,90,120,144})
        {
            var m=new Match();var clock=new MatchClock();
            for(int i=0;i<fps*10;i++)
            {
                clock.Advance(1.0/fps,()=>m.Tick(new Vec2(1,.25),true));frames++;
            }
            Check(m.TickNumber==600&&clock.DroppedSeconds<1e-8,"deterministic ticks at "+fps);
            if(fps==30)expected=m.Players[10].Position;
            else Check((m.Players[10].Position-expected).Length<1e-9,"deterministic match at "+fps);
        }
        var stalled=new MatchClock();int ticks=0;
        Check(stalled.Advance(2,()=>ticks++)==8&&ticks==8&&stalled.DroppedSeconds>1.8&&stalled.Alpha<1,"bounded stall");
        stalled.Reset();
        Check(stalled.Advance(1.0/120,()=>ticks++)==0&&Math.Abs(stalled.Alpha-.5)<1e-9,"half frame");
        var model=new Match();var snap=new MatchFrames();snap.Reset(model);
        Vec2 p=model.Players[10].Position;
        model.Players[10].Position=p+new Vec2(.2,0);
        model.Ball.Position+=new Vec2(.2,.4);
        snap.Capture(model,false);
        Check((snap.Position(10,.5)-(p+new Vec2(.1,0))).Length<1e-9,"interpolation");
        model.Players[10].Position=new Vec2(40,20);
        snap.Capture(model,false);
        Check((snap.Position(10,0)-model.Players[10].Position).Length<1e-9,"teleport snap");
        snap.Capture(model,true);
        Check((snap.Position(10,0)-snap.Position(10,1)).Length<1e-9,"phase snap");
        Check(KitPalette.Index(0,false)==0&&KitPalette.Index(1,false)==1&&KitPalette.Index(0,true)==2&&KitPalette.Index(1,true)==3,"four distinct uniform assignments");
        Check(KitPalette.Zone("Jersey.001")==KitZone.Shirt&&KitPalette.Zone("shorts")==KitZone.Shorts&&KitPalette.Zone("socks")==KitZone.Socks,"imported kit zones recognized");
        Check(KitPalette.Zone("skin")==KitZone.Other&&KitPalette.Zone("boots")==KitZone.Other,"do not replace skin or boot material");
        for(int i=0;i<4;i++)
            for(int j=i+1;j<4;j++)
            {
                Vec3 a=KitPalette.Color(i,KitZone.Shirt),b=KitPalette.Color(j,KitZone.Shirt);
                double dx=a.X-b.X,dy=a.Y-b.Y,dz=a.Z-b.Z;
                Check(dx*dx+dy*dy+dz*dz>.20,"original kit RGB values separated");
            }
        var matchBudget=new Match();
        var stick=new Vec2(.8,.1);
        for(int i=0;i<180;i++)matchBudget.Tick(stick,true);
        long beforeAlloc=GC.GetAllocatedBytesForCurrentThread();
        for(int i=0;i<600;i++)matchBudget.Tick(stick,true);
        long tickAlloc=GC.GetAllocatedBytesForCurrentThread()-beforeAlloc;
        Check(tickAlloc<=128,"avoid recurring managed allocations during match ticks, bytes="+tickAlloc);
        Console.WriteLine("MATCH_TICK_GC_PASS ticks=600 bytes="+tickAlloc);
        Console.WriteLine($"PRESENTATION_U04B_PASS rates=5 frames={frames} simulation_ticks_per_run=600");
    }
}
