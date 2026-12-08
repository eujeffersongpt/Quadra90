using System;
namespace Quadra90.Core
{
    // Real-time adapter: exactly one simulation step per 1/60 s.
    // Render rate is independent; cap catch-up after stalls rather than
    // accumulating unbounded CPU debt. No Unity types in this assembly.
    public sealed class MatchClock
    {
        private double accumulator;
        public double DroppedSeconds{get;private set;}
        public double Alpha=>PlayMath.Clamp(accumulator/Flight.Step,0,1);
        public int Advance(double elapsed,Action tick)
        {
            if(double.IsNaN(elapsed)||double.IsInfinity(elapsed)||elapsed<0)throw new ArgumentOutOfRangeException(nameof(elapsed));
            if(tick==null)throw new ArgumentNullException(nameof(tick));
            double accepted=Math.Min(elapsed,.25);
            DroppedSeconds+=elapsed-accepted;
            accumulator+=accepted;
            int count=0;
            while(accumulator+1e-12>=Flight.Step&&count<8)
            {
                tick();accumulator=Math.Max(0,accumulator-Flight.Step);count++;
            }
            if(accumulator>=Flight.Step)
            {
                double remainder=accumulator%Flight.Step;
                DroppedSeconds+=accumulator-remainder;
                accumulator=remainder;
            }
            return count;
        }
        public void Reset(){accumulator=0;DroppedSeconds=0;}
    }
    public sealed class MatchFrames
    {
        private readonly Vec2[] previous=new Vec2[22],current=new Vec2[22];
        private readonly Vec2[] previousFace=new Vec2[22],currentFace=new Vec2[22];
        private Vec3 previousBall,currentBall;
        public void Reset(Match m)
        {
            for(int i=0;i<22;i++){previous[i]=current[i]=m.Players[i].Position;previousFace[i]=currentFace[i]=m.Players[i].Facing;}
            previousBall=currentBall=BallPoint(m);
        }
        private static Vec3 BallPoint(Match m)=>new Vec3(m.Ball.Position.X,m.Ball.Height,m.Ball.Position.Y);
        public void Capture(Match m,bool discontinuity)
        {
            if(discontinuity){Reset(m);return;}
            for(int i=0;i<22;i++)
            {
                previous[i]=current[i];current[i]=m.Players[i].Position;
                previousFace[i]=currentFace[i];currentFace[i]=m.Players[i].Facing;
                // A restart or teleport must never interpolate through the pitch.
                if((current[i]-previous[i]).Length>1.5){previous[i]=current[i];previousFace[i]=currentFace[i];}
            }
            previousBall=currentBall;currentBall=BallPoint(m);
            if((new Vec2(currentBall.X-previousBall.X,currentBall.Z-previousBall.Z)).Length>2)previousBall=currentBall;
        }
        public Vec2 Position(int id,double alpha)=>previous[id]+(current[id]-previous[id])*PlayMath.Clamp(alpha,0,1);
        public Vec2 Facing(int id,double alpha)
        {
            double t=PlayMath.Clamp(alpha,0,1);
            Vec2 d=previousFace[id]+(currentFace[id]-previousFace[id])*t;
            return d.Length>.001?d.Normalized:(t<.5?previousFace[id]:currentFace[id]);
        }
        public Vec3 Ball(double alpha)=>previousBall+(currentBall-previousBall)*PlayMath.Clamp(alpha,0,1);
    }
}
