using System;
namespace Quadra90.Core
{
    public enum SoundKind { Kick, Throw, Tackle, Save, Post, Whistle, Goal, Crowd }
    public readonly struct MatchSound
    {
        public readonly long Sequence;
        public readonly SoundKind Kind;
        public readonly Vec3 Point;
        public readonly double Strength;
        public MatchSound(long sequence,SoundKind kind,Vec3 point,double strength)
        {Sequence=sequence;Kind=kind;Point=point;Strength=PlayMath.Clamp(strength,0,1);}
    }
    // Bounded event history. Independent of animation and render frequency.
    public sealed class SoundFeed
    {
        public const int Capacity=64;
        private readonly MatchSound[] ring=new MatchSound[Capacity];
        public long Latest{get;private set;}
        public int Generation{get;private set;}
        public void Reset(){Latest=0;Generation++;}
        public void Emit(SoundKind kind,Vec3 point,double strength)
        {
            long sequence=++Latest;
            ring[(int)((sequence-1)%Capacity)]=new MatchSound(sequence,kind,point,strength);
        }
        public bool Read(ref long cursor,out MatchSound sound)
        {
            cursor=Math.Max(Math.Max(0,Latest-Capacity),Math.Min(cursor,Latest));
            if(cursor>=Latest){sound=default;return false;}
            cursor++;sound=ring[(int)((cursor-1)%Capacity)];return true;
        }
    }
    // Original procedural diagnostic audio: no external recordings, no
    // licensed music, no claims of broadcast-quality acoustics.
    public static class SoundWave
    {
        public const int Rate=22050;
        private static double Noise(ref uint seed)
        {
            unchecked{seed^=seed<<13;seed^=seed>>17;seed^=seed<<5;}
            return (seed/(double)uint.MaxValue)*2-1;
        }
        public static float[] Generate(SoundKind kind)
        {
            double duration=kind==SoundKind.Crowd?4:kind==SoundKind.Goal?1.2:kind==SoundKind.Whistle?.42:kind==SoundKind.Throw?.24:.20;
            int n=(int)(duration*Rate);var result=new float[n];
            uint seed=(uint)(9030+(int)kind*113);
            double low=0,slower=0;
            for(int i=0;i<n;i++)
            {
                double t=i/(double)Rate;
                double noise=Noise(ref seed);low=.91*low+.09*noise;slower=.992*slower+.008*noise;
                double v;
                switch(kind)
                {
                    case SoundKind.Kick:v=(.58*Math.Sin(2*Math.PI*(92*t-85*t*t))*Math.Exp(-31*t)+.34*noise*Math.Exp(-79*t));break;
                    case SoundKind.Throw:v=.46*low*Math.Exp(-15*t);break;
                    case SoundKind.Tackle:v=(.35*low+.19*noise)*Math.Exp(-13*t);break;
                    case SoundKind.Save:v=(.37*Math.Sin(2*Math.PI*63*t)+.26*low)*Math.Exp(-27*t);break;
                    case SoundKind.Post:v=.36*Math.Sin(2*Math.PI*690*t)*Math.Exp(-18*t)+.17*Math.Sin(2*Math.PI*1187*t)*Math.Exp(-24*t)+.12*noise*Math.Exp(-90*t);break;
                    case SoundKind.Whistle:v=(.44*Math.Sin(2*Math.PI*(2750*t+3*Math.Sin(2*Math.PI*7*t)))+.16*Math.Sin(2*Math.PI*3500*t))*(.86+.14*Math.Sin(2*Math.PI*18*t));break;
                    case SoundKind.Goal:v=(.51*low+.38*slower+.13*noise)*Math.Sin(Math.PI*t/duration)*(.8+.2*Math.Sin(2*Math.PI*4*t));break;
                    default:v=(.34*low+.55*slower+.04*noise)*(.84+.16*Math.Sin(2*Math.PI*.75*t));break;
                }
                if(kind!=SoundKind.Crowd)v*=Math.Min(1,Math.Min(t/.005,(duration-t)/.02));
                result[i]=(float)PlayMath.Clamp(v,-.85,.85);
            }
            if(kind==SoundKind.Crowd)
            {
                // Crossfade the last 100 ms towards the beginning; exact seam.
                int overlap=Rate/10;
                for(int i=0;i<overlap;i++)
                {
                    float w=i/(float)(overlap-1);
                    int j=n-overlap+i;
                    result[j]=result[j]*(1-w)+result[i]*w;
                }
                // End on the first sample without an amplitude discontinuity.
                float end=result[n-1],start=result[0];
                for(int i=0;i<overlap;i++)result[n-overlap+i]+=(start-end)*(i/(float)(overlap-1));
            }
            return result;
        }
    }
}
