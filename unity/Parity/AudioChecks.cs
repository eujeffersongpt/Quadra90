using System;
using Quadra90.Core;
static class AudioChecks
{
    static int cases;
    static void Check(bool ok,string label){cases++;if(!ok)throw new Exception("AUDIO "+label);}
    public static void Run()
    {
        cases=0;
        foreach(SoundKind kind in Enum.GetValues(typeof(SoundKind)))
        {
            float[] a=SoundWave.Generate(kind),b=SoundWave.Generate(kind);
            double energy=0,peak=0;bool same=a.Length==b.Length;
            for(int i=0;i<a.Length;i++)
            {
                same&=a[i]==b[i]&&!float.IsNaN(a[i])&&!float.IsInfinity(a[i]);
                energy+=a[i]*a[i];peak=Math.Max(peak,Math.Abs(a[i]));
            }
            Check(same,"deterministic PCM "+kind);
            Check(energy/a.Length>.00001&&peak<=.851,"audible energy, headroom "+kind);
            Check(Math.Abs(a[0]-a[a.Length-1])<.01,"endpoint continuity "+kind);
        }
        var feed=new SoundFeed();long cursor=0;
        for(int i=0;i<80;i++)feed.Emit(SoundKind.Kick,new Vec3(i,0,0),.6);
        int count=0;long previous=16;
        while(feed.Read(ref cursor,out var e)){Check(e.Sequence==++previous,"ordered bounded feed");count++;}
        Check(count==64&&cursor==80,"bounded history");
        int generation=feed.Generation;feed.Reset();
        Check(feed.Generation==generation+1&&feed.Latest==0,"reset generation");
        var m=new Match();
        Check(m.Stage("shoot",new Vec2(1,0),.6)&&m.Sounds.Latest==0,"intent is silent");
        for(int i=0;i<20&&m.Sounds.Latest==0;i++)m.Tick(new Vec2());
        cursor=0;Check(m.Sounds.Read(ref cursor,out var kick)&&kick.Kind==SoundKind.Kick,"actual kick event");
        var cancel=new Match();cancel.Stage("shoot",new Vec2(1,0),.6);cancel.Tick(new Vec2());
        cancel.Possess(16);cancel.Tick(new Vec2());
        Check(cancel.Sounds.Latest==0,"cancelled windup silent");
        var post=new Match();
        foreach(var p in post.Players)p.Position=new Vec2(0,20);
        post.Possess(10);post.Ball=new BallState(new Vec2(52.05,3.66),new Vec2(60,0),.11,0,0);post.Launch(10,new Vec2(60,0),0);post.Tick(new Vec2());
        cursor=0;Check(post.Sounds.Read(ref cursor,out var k)&&k.Kind==SoundKind.Kick&&post.Sounds.Read(ref cursor,out var frame)&&frame.Kind==SoundKind.Post,"ordered kick and post");
        var goal=new Match();
        foreach(var p in goal.Players)p.Position=new Vec2(0,20);
        goal.Possess(10);goal.Ball=new BallState(new Vec2(52.05,0),new Vec2(60,0),.11,0,0);goal.Launch(10,new Vec2(60,0),0);goal.Tick(new Vec2());
        cursor=0;Check(goal.Sounds.Read(ref cursor,out _)&&goal.Sounds.Read(ref cursor,out var g)&&g.Kind==SoundKind.Goal,"actual goal sound");
        for(int i=0;i<100;i++)goal.Tick(new Vec2());
        Check(goal.Sounds.Read(ref cursor,out var whistle)&&whistle.Kind==SoundKind.Whistle,"restart whistle");
        Console.WriteLine($"AUDIO_U07B_PASS cases={cases} clips=8");
    }
}
