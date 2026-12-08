using System;
namespace Quadra90.Core
{
    public readonly struct PassPlan
    {
        public readonly int Receiver;
        public readonly Vec2 Target;
        public readonly double Score,Clearance;
        public PassPlan(int receiver,Vec2 target,double score,double clearance){Receiver=receiver;Target=target;Score=score;Clearance=clearance;}
        public bool Valid=>Receiver>=0;
    }
    // Deterministic tactical baseline. Estimates passing lanes, not a promise
    // that an opponent will never intercept the actual physical ball.
    public static class PassPlanner
    {
        public static double LaneClearance(Athlete[] roster,int team,Vec2 from,Vec2 to,double speed)
        {
            Vec2 delta=to-from;
            double distance=delta.Length;
            if(distance<.01||speed<=0)return 0;
            double min=100;
            foreach(var p in roster)
            {
                if(p.Team==team)continue;
                double fraction=PlayMath.Clamp((p.Position-from).Dot(delta)/delta.LengthSquared,0,1);
                double time=distance*fraction/speed;
                Vec2 projected=p.Position+p.Velocity*Math.Min(.7,time);
                double clearance=(projected-(from+delta*fraction)).Length;
                clearance-=.55+Math.Min(1.8,time*1.4);
                min=Math.Min(min,clearance);
            }
            return min;
        }
        public static PassPlan Select(Athlete[] roster,int id,Vec2 from,Vec2 aim,double speed,bool through,bool directional)
        {
            var carrier=roster[id];
            double side=carrier.AttackSign;
            uint offside=Rules.OffsideSnapshot(roster,id,from);
            PassPlan best=new PassPlan(-1,from,double.NegativeInfinity,0);
            Vec2 axis=aim.Length>.01?aim.Normalized:carrier.Facing;
            foreach(var mate in roster)
            {
                if(mate.Id==id||mate.Team!=carrier.Team||mate.Keeper||(offside&(1u<<mate.Id))!=0)continue;
                double initial=(mate.Position-from).Length;
                if(initial<3||initial>30)continue;
                double lead=Math.Min(through?1.1:.6,initial/Math.Max(1,speed));
                Vec2 target=Match.ClampField(mate.Position+mate.Velocity*lead+(through?new Vec2(side*1.8,0):new Vec2()));
                Vec2 direction=target-from;double distance=direction.Length;
                if(distance<3||distance>32)continue;
                double alignment=axis.Dot(direction.Normalized);
                if(directional&&alignment<.82)continue;
                // A ground pass must retain usable speed at the receiver.
                if(!through&&speed*speed-7*distance<4)continue;
                double lane=LaneClearance(roster,carrier.Team,from,target,speed);
                double forward=direction.X*side;
                double score=PlayMath.Clamp(lane,-5,5)*2.4+forward*.13-distance*.045+(directional?alignment*6:0);
                if(lane<.15)continue;
                if(score>best.Score)best=new PassPlan(mate.Id,target,score,lane);
            }
            return best;
        }
        public static bool ShotRange(int team,Vec2 position,int attackSign=0)
        {
            double x=(attackSign==0?(team==0?1:-1):attackSign)*position.X;
            return x>=30&&Math.Abs(position.Y)<=21;
        }
    }
}
