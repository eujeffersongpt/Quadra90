using System;
namespace Quadra90.Core
{
    public readonly struct FootSolution
    {
        public readonly bool Applied;
        public readonly Vec3 Knee,Ankle,Toe;
        public readonly double Before,After;
        public FootSolution(bool applied,Vec3 knee,Vec3 ankle,Vec3 toe,double before,double after)
        {Applied=applied;Knee=knee;Ankle=ankle;Toe=toe;Before=before;After=after;}
    }
    // Two-segment analytical IK. World-space toe joint is a proxy, not
    // a measured surface point on a shoe. Never modifies ball physics.
    public static class FootContact
    {
        public static double Length(Vec3 v)=>Math.Sqrt(v.Dot(v));
        private static bool Finite(double v)=>!double.IsNaN(v)&&!double.IsInfinity(v);
        public static bool Finite(Vec3 v)=>Finite(v.X)&&Finite(v.Y)&&Finite(v.Z);
        public static double Error(Vec3 toe,Vec3 ball,double radius)=>Math.Abs(Length(toe-ball)-radius);
        public static FootSolution Solve(Vec3 hip,Vec3 knee,Vec3 ankle,Vec3 toe,Vec3 ball,double weight,double radius=Flight.Radius,double maxShift=.4)
        {
            double before=Error(toe,ball,radius);
            var unchanged=new FootSolution(false,knee,ankle,toe,before,before);
            if(!Finite(hip)||!Finite(knee)||!Finite(ankle)||!Finite(toe)||!Finite(ball)||!Finite(weight)||!Finite(radius)||!Finite(maxShift)||weight<=0||radius<=0||maxShift<=0||before<.015)return unchanged;
            Vec3 toward=toe-ball;
            double len=Length(toward);if(len<.001)return unchanged;
            Vec3 desired=ball+toward*(radius/len)-toe;
            double shift=Length(desired);if(shift>maxShift)desired=desired*(maxShift/shift);
            Vec3 target=ankle+desired*PlayMath.Clamp(weight,0,1);
            double l1=Length(knee-hip),l2=Length(ankle-knee),d=Length(target-hip);
            if(Math.Min(l1,l2)<.002||d<.001)return unchanged;
            Vec3 axis=(target-hip)*(1/d);
            d=PlayMath.Clamp(d,Math.Abs(l1-l2)+.001,l1+l2-.001);
            double along=(l1*l1-l2*l2+d*d)/(2*d);
            Vec3 bend=knee-hip-axis*(knee-hip).Dot(axis);
            if(Length(bend)<.003){Vec3 fallback=new Vec3(0,0,-1);bend=fallback-axis*fallback.Dot(axis);}
            if(Length(bend)<.003)return unchanged;
            Vec3 solvedKnee=hip+axis*along+bend*(Math.Sqrt(Math.Max(0,l1*l1-along*along))/Length(bend));
            Vec3 solvedAnkle=hip+axis*d;
            Vec3 solvedToe=toe+solvedAnkle-ankle;
            double after=Error(solvedToe,ball,radius);
            if(!Finite(after)||after+.0001>=before)return unchanged;
            return new FootSolution(true,solvedKnee,solvedAnkle,solvedToe,before,after);
        }
    }
}
