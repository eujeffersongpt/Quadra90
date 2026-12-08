using System;
using Quadra90.Core;
static class FootChecks
{
    static int cases;
    static void Check(bool ok,string reason){cases++;if(!ok)throw new Exception("FOOT "+reason);}
    public static void Run()
    {
        cases=0;
        int corrected=0;
        double before=0,after=0,maxLengthError=0;
        for(int i=0;i<22;i++)
        {
            double angle=i*Math.PI*2/22;
            var hip=new Vec3(0,.91,0);
            var knee=new Vec3(.035,.49,-.10);
            var ankle=new Vec3(.06,.10,.02);
            var toe=new Vec3(.06,.06,-.10);
            var ball=new Vec3(toe.X+.16*Math.Cos(angle),.11,toe.Z+.16*Math.Sin(angle));
            var r=FootContact.Solve(hip,knee,ankle,toe,ball,1);
            Check(r.Applied&&r.After<r.Before,"correct near target "+i);
            double e1=Math.Abs(FootContact.Length(r.Knee-hip)-FootContact.Length(knee-hip));
            double e2=Math.Abs(FootContact.Length(r.Ankle-r.Knee)-FootContact.Length(ankle-knee));
            maxLengthError=Math.Max(maxLengthError,Math.Max(e1,e2));
            Check(e1<1e-9&&e2<1e-9,"preserve leg lengths");
            Check(FootContact.Length((r.Toe-r.Ankle)-(toe-ankle))<1e-9,"preserve foot offset");
            before+=r.Before;after+=r.After;corrected++;
        }
        var h=new Vec3(0,.91,0);var k=new Vec3(0,.5,-.1);var a=new Vec3(0,.1,0);var t=new Vec3(0,.06,-.12);
        var remote=FootContact.Solve(h,k,a,t,new Vec3(4,.11,0),1);
        Check(remote.After<=remote.Before&&FootContact.Length(remote.Ankle-a)<=.41,"unreachable bounded");
        Check(!FootContact.Solve(h,k,a,t,new Vec3(0,.11,0),0).Applied,"zero weight");
        Check(!FootContact.Solve(h,h,a,t,new Vec3(0,.11,0),1).Applied,"degenerate limb");
        Check(!FootContact.Solve(h,k,a,t,new Vec3(double.NaN,.11,0),1).Applied,"invalid input");
        Check(after<before*.25,"aggregate contact improvement");
        Console.WriteLine($"FOOT_U05D_PASS cases={cases} corrected={corrected} sum_before_m={before:R} sum_after_m={after:R} max_length_error_m={maxLengthError:R}");
    }
}
