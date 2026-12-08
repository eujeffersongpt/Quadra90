using System;
namespace Quadra90.Core
{
    // Engine-independent horizontal coordinates in metres. Y here maps to Unity Z.
    public readonly struct Vec2
    {
        public readonly double X, Y;
        public Vec2(double x,double y){X=x;Y=y;}
        public double LengthSquared=>X*X+Y*Y;
        public double Length=>Math.Sqrt(LengthSquared);
        public Vec2 Normalized=>Length>1e-12?this/Length:new Vec2(0,0);
        public static Vec2 operator +(Vec2 a,Vec2 b)=>new Vec2(a.X+b.X,a.Y+b.Y);
        public static Vec2 operator -(Vec2 a,Vec2 b)=>new Vec2(a.X-b.X,a.Y-b.Y);
        public static Vec2 operator *(Vec2 a,double b)=>new Vec2(a.X*b,a.Y*b);
        public static Vec2 operator /(Vec2 a,double b)=>new Vec2(a.X/b,a.Y/b);
        public double Dot(Vec2 b)=>X*b.X+Y*b.Y;
        public double Cross(Vec2 b)=>X*b.Y-Y*b.X;
        public Vec2 Rotate(double a)=>new Vec2(X*Math.Cos(a)-Y*Math.Sin(a),X*Math.Sin(a)+Y*Math.Cos(a));
        public Vec2 Limit(double max)=>Length>max?Normalized*max:this;
        public Vec2 Brake(double delta)=>Length<=delta?new Vec2(0,0):this-Normalized*delta;
    }
    public struct BallState
    {
        public Vec2 Position,Velocity;
        public double Height,Vertical,Spin;
        public BallState(Vec2 p,Vec2 v,double h,double vy,double spin)
        {Position=p;Velocity=v;Height=h;Vertical=vy;Spin=spin;}
    }
    public static class Flight
    {
        public const double Radius=.11, Step=1.0/60.0;
        public static BallState Advance(BallState s,double dt=Step)
        {
            if(dt<=0 || dt>.1)throw new ArgumentOutOfRangeException(nameof(dt));
            if(s.Height>Radius+.01 || s.Vertical>.04)
            {
                s.Vertical-=9.81*dt;
                s.Height+=s.Vertical*dt;
                s.Velocity=s.Velocity.Rotate(s.Spin*dt)*Math.Exp(-.22*dt);
                s.Spin*=Math.Exp(-.18*dt);
                if(s.Height<Radius)
                {
                    s.Height=Radius;
                    s.Vertical=Math.Abs(s.Vertical)>1.18?-s.Vertical*.48:0;
                    s.Velocity*=.79;
                    s.Spin*=.72;
                }
            }
            else
            {
                s.Velocity=s.Velocity.Rotate(s.Spin*.08*dt).Brake(3.5*dt);
                s.Spin*=Math.Exp(-2*dt);
            }
            s.Position+=s.Velocity*dt;
            return s;
        }
        public static double Contact(Vec2 a,Vec2 b,double h0,double h1,Vec2 center,double reach,double maxHeight)
        {
            Vec2 q=a-center,d=b-a;
            double aa=d.LengthSquared,lo=0,hi=1;
            if(aa<1e-8){if(q.LengthSquared>reach*reach)return double.PositiveInfinity;}
            else
            {
                double bb=q.Dot(d),cc=q.LengthSquared-reach*reach,disc=bb*bb-aa*cc;
                if(disc<0)return double.PositiveInfinity;
                double rt=Math.Sqrt(disc);
                lo=Math.Max(lo,(-bb-rt)/aa);hi=Math.Min(hi,(-bb+rt)/aa);
            }
            double dh=h1-h0;
            if(Math.Abs(dh)<1e-6){if(h0>maxHeight)return double.PositiveInfinity;}
            else if(dh>0)hi=Math.Min(hi,(maxHeight-h0)/dh);
            else lo=Math.Max(lo,(maxHeight-h0)/dh);
            return lo<=hi && lo<=1 && hi>=0?lo:double.PositiveInfinity;
        }
    }
    public static class PlayMath
    {
        public static double Clamp(double v,double lo,double hi)=>Math.Max(lo,Math.Min(hi,v));
        public static double Smooth(double lo,double hi,double v){double t=Clamp((v-lo)/(hi-lo),0,1);return t*t*(3-2*t);}
        public static double Arrival(Vec2 position,Vec2 velocity,Vec2 target,double pace,double stamina,double ready,double now,double nominal=6)
        {
            Vec2 offset=target-position;
            double d=Math.Max(0,offset.Length-.42);
            double top=nominal*pace*(.72+.28*stamina),accel=10.4*(.75+.25*stamina);
            double initial=Clamp(velocity.Dot(offset.Normalized),0,top),ramp=(top-initial)/accel;
            double rampDistance=initial*ramp+.5*accel*ramp*ramp;
            double travel=d<=rampDistance?(Math.Sqrt(initial*initial+2*accel*d)-initial)/accel:ramp+(d-rampDistance)/Math.Max(top,.1);
            double reversal=d>.42?Clamp(-velocity.Dot(offset.Normalized)/Math.Max(accel,.1),0,.45):0;
            return Math.Max(0,ready-now)+travel+.12+reversal;
        }
        public static Vec2 FirstTouch(Vec2 incoming,Vec2 run,Vec2 face,double pressure)
        {
            double control=1-Clamp(pressure,0,1)*.45;
            Vec2 axis=run.Length>.6?run.Normalized:face.Normalized;
            return (run.Limit(5.5)*.64+incoming.Limit(16)*(.13+(.035-.13)*control)+axis*(Clamp((incoming.Length-5)*.07,0,.75)*control)).Limit(5.5);
        }
        public static double ShotLift(double distance,double speed,double height)
        {
            if(speed<=0)return 7.8;
            double decay=Math.Exp(-.22*Flight.Step),reach=speed*Flight.Step*decay/(1-decay);
            if(distance>=reach)return 7.8;
            double t=Math.Max(.10,Math.Log(1-Math.Max(0,distance)/reach)/Math.Log(decay)*Flight.Step);
            return Clamp((height-Flight.Radius+.5*9.81*t*(t+Flight.Step))/t,.25,7.8);
        }
    }
}
