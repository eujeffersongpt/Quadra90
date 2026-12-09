using System;
namespace Quadra90.Core
{
    public readonly struct KeeperResult
    {
        public readonly string Kind;
        public readonly double Duration,Speed;
        public readonly bool Parry;
        public KeeperResult(string kind,double duration,bool parry,double speed){Kind=kind;Duration=duration;Parry=parry;Speed=speed;}
    }
    public static class ActionMath
    {
        public static KeeperResult KeeperContact(Vec2 velocity,Vec2 keeperVelocity,double height,double lateral)
        {
            double speed=(velocity-keeperVelocity).Length;
            double difficulty=Math.Max(PlayMath.Smooth(.45,.95,lateral),PlayMath.Smooth(1.15,1.55,height));
            double limit=14+(11.5-14)*difficulty;
            if(height>1.55)limit-=1+2*PlayMath.Smooth(1.55,2.47,height);
            bool parry=speed>limit;
            string kind=height<.48&&lateral<.85&&speed<9?"collect":lateral>.95&&speed>6?"dive":"save";
            double duration=kind=="dive"?.64:kind=="collect"?.36:.32;
            if(kind=="save"&&height>1.55)duration=.44;
            if(kind=="dive")duration+=.12*PlayMath.Smooth(.95,1.75,lateral);
            if(parry)duration=Math.Max(duration,.46);
            return new KeeperResult(kind,duration,parry,speed);
        }
        public static double StrikeError(Vec2 face,Vec2 direction,double stamina)
        {
            double align=PlayMath.Clamp(face.Dot(direction),-1,1);
            double error=PlayMath.Clamp((1-align)*.05+(1-PlayMath.Clamp(stamina,0,1))*.025,0,.15);
            double cross=face.Cross(direction);
            return Math.Abs(cross)<.0001&&align<-.5?error:error*Math.Sign(cross);
        }
    }
    public enum KickPhase{Idle,Waiting,Windup,Release,Cancelled}
    // The caller owns ball release, possession and rules. This buffer never
    // launches a ball itself, and a successful release is explicitly acknowledged.
    public sealed class KickBuffer
    {
        public int Athlete{get;private set;}=-1;
        public string Action{get;private set;}="";
        public double Deadline{get;private set;}=-1;
        public double ContactAt{get;private set;}=-1;
        public double WindupStartedAt{get;private set;}=-1;
        public bool FirstTouch{get;private set;}
        public Vec2 Aim{get;private set;}
        public double Power{get;private set;}
        public bool Pending=>Athlete>=0;
        public bool Stage(string action,int user,int owner,double distance,bool expectedReceiver,bool playing,double now,Vec2 aim,double power)
        {
            if(Pending||!playing||user<0||(action!="pass"&&action!="through"&&action!="loft"&&action!="shoot"))return false;
            if(owner>=0&&owner!=user)return false;
            if(owner<0&&distance>7.5&&!expectedReceiver)return false;
            Athlete=user;Action=action;FirstTouch=owner<0;Deadline=now+(FirstTouch?.65:.35);ContactAt=WindupStartedAt=-1;Aim=aim;Power=power;
            return true;
        }
        public KickPhase Advance(double now,int user,int owner,bool playing,bool aerial)
        {
            if(!Pending)return KickPhase.Idle;
            if(!playing||user!=Athlete||now>Deadline||(owner>=0&&owner!=Athlete)){Clear();return KickPhase.Cancelled;}
            // Once preparation begins, losing the ball invalidates this
            // contact. A later possession requires a fresh command.
            if(owner<0&&!aerial)
            {
                if(!FirstTouch||ContactAt>=0){Clear();return KickPhase.Cancelled;}
                return KickPhase.Waiting;
            }
            if(ContactAt<0)
            {
                // A tap uses a compact swing; a charged shot still plants before
                // contact. First-time finishes and non-shot actions are unchanged.
                double duration=FirstTouch?.06:Action=="shoot"?(.075+.045*PlayMath.Smooth(.36,.60,Power)):.075;
                WindupStartedAt=now;
                ContactAt=now+duration;
                return KickPhase.Windup;
            }
            return now+.00001<ContactAt?KickPhase.Windup:KickPhase.Release;
        }
        public void Acknowledge(bool accepted){if(accepted)Clear();}
        public void Clear(){Athlete=-1;Action="";ContactAt=WindupStartedAt=-1;Deadline=-1;FirstTouch=false;Aim=new Vec2();Power=0;}
    }
}
