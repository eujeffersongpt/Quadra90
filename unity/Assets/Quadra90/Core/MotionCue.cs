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
        public static double KickPhase(double now,double contact,double length,double marker=.16,double windup=.12)
        {
            marker=PlayMath.Clamp(marker,0,length);
            return now<contact?marker*PlayMath.Clamp(1-(contact-now)/Math.Max(.001,windup),0,1):PlayMath.Clamp(marker+now-contact,0,length);
        }
        // Separate entry/exit thresholds so tiny speed jitter cannot restart a gait every frame.
        public static int LocomotionClip(double speed,int current)
        {
            if(double.IsNaN(speed)||speed<0)speed=0;
            int clip=current>=0&&current<=3?current:0;
            while(clip<3&&speed>=(clip==0?.31:clip==1?2.25:5.42))clip++;
            while(clip>0&&speed<(clip==1?.18:clip==2?1.95:4.96))clip--;
            return clip;
        }
        public static double TransferGaitPhase(double time,double previousLength,double newLength)
        {
            if(time<0||previousLength<=0||newLength<=0)return 0;
            return time%previousLength/previousLength*newLength;
        }
        public static int ShotClip(int id,long sequence)=>5+(int)((id+sequence)%4);
    }
}
