using System;
namespace Quadra90.Core
{
    // Point-based approximations: no limb geometry, interference or deliberate
    // defender-play distinctions beyond controlled possession yet.
    public static class Rules
    {
        public static bool RestartActionAllowed(RestartKind kind,string action)
        {
            if(kind==RestartKind.Penalty)return action=="shoot";
            if(kind==RestartKind.ThrowIn)return action=="pass"||action=="loft";
            return action=="pass"||action=="through"||action=="loft"||action=="shoot";
        }
        public static bool InOwnPenaltyArea(int team,Vec2 ball,int attackSign=0)
        {
            double side=attackSign==0?(team==0?-1:1):-attackSign;
            return ball.X*side>=36.0&&ball.X*side<=Match.HalfLength+Flight.Radius&&Math.Abs(ball.Y)<=20.16;
        }
        public static uint OffsideSnapshot(Athlete[] players,int passer,Vec2 ball)
        {
            int team=players[passer].Team;
            double side=players[passer].AttackSign;
            double first=double.NegativeInfinity,second=double.NegativeInfinity;
            foreach(Athlete p in players)
            {
                if(p.Team==team)continue;
                double x=p.Position.X*side;
                if(x>first){second=first;first=x;}
                else if(x>second)second=x;
            }
            double line=Math.Max(0,Math.Max(second,ball.X*side));
            uint mask=0;
            foreach(Athlete p in players)
                if(p.Team==team&&p.Id!=passer&&p.Position.X*side>line+.02)mask|=1u<<p.Id;
            return mask;
        }
        public static double FirstExit(Vec2 a,Vec2 b)
        {
            double tx=Cross(a.X,b.X,Match.HalfLength+Flight.Radius);
            double ty=Cross(a.Y,b.Y,Match.HalfWidth+Flight.Radius);
            return Math.Min(tx,ty);
        }
        private static double Cross(double a,double b,double limit)
        {
            if(Math.Abs(a)>limit)return 0;
            if(Math.Abs(b)<=limit)return double.PositiveInfinity;
            return PlayMath.Clamp(((b>0?limit:-limit)-a)/(b-a),0,1);
        }
    }
}
