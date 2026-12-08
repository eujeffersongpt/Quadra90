using System;
namespace Quadra90.Core
{
    public enum MotionKind { None, Shoot, Pass, Through, Loft, Throw, Tackle, Slide, Save, Dive, Collect }
    public readonly struct MotionCue
    {
        public readonly long Sequence;
        public readonly MotionKind Kind;
        public readonly double Started,Contact,Until;
        public readonly Vec3 Point;
        public MotionCue(long sequence,MotionKind kind,double started,double contact,double until,Vec3 point)
        {Sequence=sequence;Kind=kind;Started=started;Contact=contact;Until=until;Point=point;}
        public bool Active(double now)=>Kind!=MotionKind.None&&now>=Started&&now<Until;
    }
    // A pending animation is an intent, not proof of ball release.
    // Only a confirmed simulation event may trigger a follow-through.
    public static class MotionTiming
    {
        public static double KickPhase(double now,double contact,double length,double marker=.16)
        {
            marker=PlayMath.Clamp(marker,0,length);
            return now<contact?marker*PlayMath.Clamp(1-(contact-now)/.12,0,1):PlayMath.Clamp(marker+now-contact,0,length);
        }
        public static int ShotClip(int id,long sequence)=>5+(int)((id+sequence)%4);
    }
}
