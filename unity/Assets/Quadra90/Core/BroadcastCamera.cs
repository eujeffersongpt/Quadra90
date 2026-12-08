using System;
namespace Quadra90.Core
{
    public readonly struct Vec3
    {
        public readonly double X,Y,Z;
        public Vec3(double x,double y,double z){X=x;Y=y;Z=z;}
        public static Vec3 operator +(Vec3 a,Vec3 b)=>new Vec3(a.X+b.X,a.Y+b.Y,a.Z+b.Z);
        public static Vec3 operator -(Vec3 a,Vec3 b)=>new Vec3(a.X-b.X,a.Y-b.Y,a.Z-b.Z);
        public static Vec3 operator *(Vec3 a,double b)=>new Vec3(a.X*b,a.Y*b,a.Z*b);
        public double Dot(Vec3 b)=>X*b.X+Y*b.Y+Z*b.Z;
        public Vec3 Cross(Vec3 b)=>new Vec3(Y*b.Z-Z*b.Y,Z*b.X-X*b.Z,X*b.Y-Y*b.X);
    }
    public sealed class BroadcastCamera
    {
        public const double Elevation=.51, Fov=42, MinDistance=26, MaxDistance=38, MaxYaw=.2792526803;
        public double Yaw{get;private set;}
        public double Distance{get;private set;}=MinDistance;
        public Vec3 Follow{get;private set;}=new Vec3(0,.5,0);
        public Vec2 Anticipation{get;private set;}
        public Vec3 Position=>Follow+Eye(Yaw)*Distance;
        public bool PlayerOffscreen{get;private set;}
        private bool initialized;
        public static double TargetYaw(double x)=>-MaxYaw*PlayMath.Clamp(x/48,-1,1);
        public static Vec3 Eye(double yaw)=>new Vec3(Math.Sin(yaw)*Math.Cos(Elevation),Math.Sin(Elevation),Math.Cos(yaw)*Math.Cos(Elevation));
        public static Vec3 Right(double yaw)=>new Vec3(Math.Cos(yaw),0,-Math.Sin(yaw));
        public static Vec2 ScreenDirection(Vec2 direction,double yaw)=>direction.Rotate(-yaw);
        private static double FitPoint(Vec3 focal,Vec3 p,double yaw,double aspect)
        {
            Vec3 eye=Eye(yaw),right=Right(yaw),up=eye.Cross(right),d=p-focal;
            double extent=Math.Tan(Fov*.5*Math.PI/180);
            double h=Math.Abs(d.Dot(right))/(extent*Math.Max(1,aspect)*.74);
            double v=Math.Abs(d.Dot(up))/(extent*.72);
            return d.Dot(eye)+Math.Max(h,v)+1.2;
        }
        public static double RotatedDistance(Vec3 focal,Vec2 user,Vec2 ball,double height,double yaw,double aspect,double preferred=MinDistance)
        {
            return Math.Max(preferred,Math.Max(FitPoint(focal,new Vec3(user.X,.1,user.Y),yaw,aspect),Math.Max(FitPoint(focal,new Vec3(user.X,2.1,user.Y),yaw,aspect),FitPoint(focal,new Vec3(ball.X,Math.Max(.13,height),ball.Y),yaw,aspect))));
        }
        public Vec2 Project(Vec3 point,double aspect)
        {
            Vec3 d=point-Follow,eye=Eye(Yaw),right=Right(Yaw),up=eye.Cross(right);
            double depth=Distance-d.Dot(eye),extent=Math.Tan(Fov*.5*Math.PI/180);
            if(depth<=0)return new Vec2(double.PositiveInfinity,double.PositiveInfinity);
            return new Vec2(d.Dot(right)/(depth*extent*Math.Max(1,aspect)), -d.Dot(up)/(depth*extent));
        }
        public void Update(Vec2 user,BallState ball,MatchPhase phase,double dt,double aspect,bool immediate=false)
        {
            immediate|=!initialized||dt<=0;
            initialized=true;
            double distance=(user-ball.Position).Length;
            double w=.72+(.53-.72)*PlayMath.Clamp((distance-12)/35,0,1);
            Vec2 midpoint=user+(ball.Position-user)*w;
            midpoint+=(ball.Position-midpoint)*PlayMath.Smooth(12,28,distance);
            Vec2 ahead=(ball.Velocity*.24).Limit(4)+new Vec2(PlayMath.Clamp(ball.Position.X/52.5,-1,1)*3,0);
            Anticipation+=(ahead-Anticipation)*(immediate?1:1-Math.Exp(-dt*3.2));
            midpoint+=Anticipation;
            Vec3 focal=new Vec3(PlayMath.Clamp(midpoint.X,-51,51),.5,PlayMath.Clamp(midpoint.Y,-30,30));
            double targetYaw=TargetYaw(focal.X);
            Yaw+=(targetYaw-Yaw)*(immediate?1:1-Math.Exp(-dt*2.5));
            Follow=Follow+(focal-Follow)*(immediate?1:1-Math.Exp(-dt*5));
            double preferred=phase==MatchPhase.Restart?29:phase==MatchPhase.Goal?28:MinDistance;
            double aim=RotatedDistance(focal,user,ball.Position,ball.Height,targetYaw,aspect,preferred);
            double safe=RotatedDistance(Follow,user,ball.Position,ball.Height,Yaw,aspect,preferred);
            double ballFit=RotatedDistance(Follow,ball.Position,ball.Position,ball.Height,Yaw,aspect,preferred);
            if(ballFit>MaxDistance)
            {
                Follow=new Vec3(ball.Position.X,Math.Max(.5,ball.Height),ball.Position.Y);
                ballFit=RotatedDistance(Follow,ball.Position,ball.Position,ball.Height,Yaw,aspect,preferred);
                safe=RotatedDistance(Follow,user,ball.Position,ball.Height,Yaw,aspect,preferred);
            }
            double eased=Distance+(Math.Min(aim,MaxDistance)-Distance)*(immediate?1:1-Math.Exp(-dt*3.2));
            Distance=PlayMath.Clamp(Math.Max(ballFit,Math.Max(Math.Min(safe,MaxDistance),eased)),preferred,MaxDistance);
            Vec2 projected=Project(new Vec3(user.X,1,user.Y),aspect);
            PlayerOffscreen=Math.Abs(projected.X)>1||Math.Abs(projected.Y)>1;
        }
    }
}
