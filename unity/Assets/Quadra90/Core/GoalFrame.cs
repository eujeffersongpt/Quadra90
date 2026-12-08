using System;
namespace Quadra90.Core
{
    public readonly struct FrameHit
    {
        public readonly double Fraction;
        public readonly Vec3 Normal,AxisPoint;
        public readonly int Member;
        public FrameHit(double t,Vec3 n,Vec3 point,int member){Fraction=t;Normal=n;AxisPoint=point;Member=member;}
        public bool Valid=>Member>=0;
    }
    // Capsule approximation of the two posts and crossbar at each goal.
    // The ball center is swept against the combined radii.
    public static class GoalFrame
    {
        public const double TubeRadius=.06, Restitution=.72;
        public const double ContactRadius=TubeRadius+Flight.Radius;
        private static double Length(Vec3 v)=>Math.Sqrt(v.Dot(v));
        private static Vec3 Point(BallState s)=>new Vec3(s.Position.X,s.Height,s.Position.Y);
        private static double Root(Vec3 q,Vec3 d)
        {
            double aa=d.Dot(d),bb=q.Dot(d),cc=q.Dot(q)-ContactRadius*ContactRadius;
            if(aa<1e-14||bb>=0)return double.PositiveInfinity;
            if(cc<=0)return 0;
            double disc=bb*bb-aa*cc;
            if(disc<0)return double.PositiveInfinity;
            double t=(-bb-Math.Sqrt(disc))/aa;
            return t>=0&&t<=1?t:double.PositiveInfinity;
        }
        private static void Candidate(Vec3 start,Vec3 delta,Vec3 a,Vec3 axis,double len,double t,int member,ref FrameHit best)
        {
            if(t>=best.Fraction||double.IsInfinity(t)||double.IsNaN(t))return;
            Vec3 p=start+delta*t;
            Vec3 center=a+axis*PlayMath.Clamp((p-a).Dot(axis),0,len);
            Vec3 n=p-center;double l=Length(n);
            if(l<1e-8)return;
            n=n*(1/l);
            if(delta.Dot(n)>=-1e-9)return;
            best=new FrameHit(t,n,center,member);
        }
        private static void Capsule(Vec3 start,Vec3 delta,Vec3 a,Vec3 b,int member,ref FrameHit best)
        {
            double len=Length(b-a);Vec3 axis=(b-a)*(1/len),q=start-a;
            Vec3 qperp=q-axis*q.Dot(axis),dperp=delta-axis*delta.Dot(axis);
            double t=Root(qperp,dperp);
            if(!double.IsInfinity(t))
            {
                double along=(q+delta*t).Dot(axis);
                if(along>=0&&along<=len)Candidate(start,delta,a,axis,len,t,member,ref best);
            }
            Candidate(start,delta,a,axis,len,Root(start-a,delta),member,ref best);
            Candidate(start,delta,a,axis,len,Root(start-b,delta),member,ref best);
        }
        public static FrameHit Sweep(BallState before,BallState after)
        {
            var best=new FrameHit(double.PositiveInfinity,default,default,-1);
            Vec3 a=Point(before),d=Point(after)-a;
            if(Math.Max(Math.Abs(before.Position.X),Math.Abs(after.Position.X))<Match.HalfLength-ContactRadius)return best;
            for(int side=-1;side<=1;side+=2)
            {
                double x=side*Match.HalfLength;
                for(int post=-1;post<=1;post+=2)
                {
                    double z=post*Match.GoalHalfWidth;
                    Capsule(a,d,new Vec3(x,0,z),new Vec3(x,Match.GoalHeight,z),post<0?0:1,ref best);
                }
                Capsule(a,d,new Vec3(x,Match.GoalHeight,-Match.GoalHalfWidth),new Vec3(x,Match.GoalHeight,Match.GoalHalfWidth),2,ref best);
            }
            return best;
        }
        public static BallState Rebound(BallState before,BallState after,FrameHit hit)
        {
            if(!hit.Valid)return after;
            Vec3 p=hit.AxisPoint+hit.Normal*(ContactRadius+.001);
            Vec3 v=new Vec3(after.Velocity.X,after.Vertical,after.Velocity.Y);
            double approach=v.Dot(hit.Normal);
            if(approach<0)v=v-hit.Normal*((1+Restitution)*approach);
            after.Position=new Vec2(p.X,p.Z);after.Height=Math.Max(Flight.Radius,p.Y);
            after.Velocity=new Vec2(v.X,v.Z);after.Vertical=after.Height<=Flight.Radius&&v.Y<0?0:v.Y;after.Spin*=.65;
            return after;
        }
    }
}
