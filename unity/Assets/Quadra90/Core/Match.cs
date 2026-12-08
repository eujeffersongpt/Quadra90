using System;
namespace Quadra90.Core
{
    public enum ChallengeResult { Rejected, Missed, Won, Foul }
    public enum MatchPhase { Playing, Goal, Restart, Finished }
    public enum RestartKind { Kickoff, ThrowIn, Corner, GoalKick, IndirectFreeKick, DirectFreeKick, Penalty }
    public sealed class Athlete
    {
        public readonly int Id, Team;
        public readonly bool Keeper;
        public Vec2 Position, Velocity, Facing, Home;
        public double Stamina=1, Ready;
        public double SlideUntil;
        public Athlete(int id, Vec2 home)
        {Id=id;Team=id/11;Keeper=id%11==0;Home=Position=home;Facing=new Vec2(Team==0?1:-1,0);}
    }
    // Initial independent 11v11 simulation. Presentation never owns the ball.
    // Not a complete port of match_model.gd: advanced offside involvement, fouls and aerial actions remain open.
    public sealed class Match
    {
        public const double HalfLength=52.5, HalfWidth=34, GoalHalfWidth=3.66, GoalHeight=2.44;
        public readonly Athlete[] Players=new Athlete[22];
        public readonly int[] Score=new int[2];
        public readonly int[] Fouls=new int[2];
        public readonly KickBuffer Buffer=new KickBuffer();
        public BallState Ball;
        public int Owner{get;private set;}=-1;
        public int LastTouch{get;private set;}=-1;
        public int User{get;private set;}=10;
        public bool Hands{get;private set;}
        public long TickNumber{get;private set;}
        public double Time=>TickNumber*Flight.Step;
        public MatchPhase Phase{get;private set;}=MatchPhase.Playing;
        public RestartKind Restart{get;private set;}
        public int RestartTeam{get;private set;}
        public Vec2 RestartSpot{get;private set;}
        private double nextTouch,lockedUntil,phaseUntil;
        private int locked=-1;
        private uint offsideMask;
        private int directRestartTaker=-1;
        public bool IsOffsideCandidate(int id)=>id>=0&&id<22&&(offsideMask&(1u<<id))!=0;
        public Match(){Reset();}
        public void Reset()
        {
            Vec2[] formation={new Vec2(-48,0),new Vec2(-32,-23),new Vec2(-34,-8),new Vec2(-34,8),new Vec2(-32,23),new Vec2(-13,-20),new Vec2(-16,0),new Vec2(-13,20),new Vec2(4,-19),new Vec2(4,19),new Vec2(-.6,0)};
            for(int id=0;id<22;id++){Vec2 p=formation[id%11]*(id<11?1:-1);Players[id]=new Athlete(id,p);}
            Score[0]=Score[1]=0;Fouls[0]=Fouls[1]=0;TickNumber=0;Phase=MatchPhase.Playing;User=10;locked=-1;lockedUntil=0;offsideMask=0;directRestartTaker=-1;Buffer.Clear();Possess(10);
        }
        public static Vec2 ClampField(Vec2 p)=>new Vec2(PlayMath.Clamp(p.X,-HalfLength+.3,HalfLength-.3),PlayMath.Clamp(p.Y,-HalfWidth+.3,HalfWidth-.3));
        public void Possess(int id,bool hands=false)
        {
            if(id<0||id>=22||hands&&!Players[id].Keeper)throw new ArgumentException("Invalid possession");
            Owner=id;LastTouch=id;Hands=hands;nextTouch=Time;offsideMask=0;
            if(directRestartTaker!=id)directRestartTaker=-1;
            Athlete p=Players[id];
            Ball=new BallState(p.Position+p.Facing*.48,new Vec2(),hands?.95:Flight.Radius,0,0);
        }
        public void Launch(int id,Vec2 velocity,double lift,double spin=0,bool deliberate=true)
        {
            if(id<0||id>=22||Owner!=id)throw new InvalidOperationException("Launch requires possession");
            offsideMask=deliberate&&id!=directRestartTaker?Rules.OffsideSnapshot(Players,id,Ball.Position):0;
            directRestartTaker=-1;
            Owner=-1;Hands=false;LastTouch=id;locked=id;lockedUntil=Time+.18;
            Ball.Velocity=velocity;Ball.Vertical=lift;Ball.Spin=spin;
        }
        public bool Stage(string action,Vec2 direction,double power)
        {
            return Buffer.Stage(action,User,Owner,(Players[User].Position-Ball.Position).Length,false,Phase==MatchPhase.Playing,Time,direction,PlayMath.Clamp(power,0,1));
        }
        public ChallengeResult Tackle(int id,bool slide=false)
        {
            if(Phase!=MatchPhase.Playing||id<0||id>=22||Owner<0||Hands||Players[id].Team==Players[Owner].Team)return ChallengeResult.Rejected;
            Athlete defender=Players[id],carrier=Players[Owner];
            if(Time<defender.Ready)return ChallengeResult.Rejected;
            Vec2 offset=carrier.Position-defender.Position;
            double reach=slide?1.95:1.65;
            if(offset.Length>reach||offset.Length<.001||defender.Facing.Dot(offset.Normalized)<.18)return ChallengeResult.Rejected;
            defender.Ready=Time+(slide?.76:.45);
            if(slide)defender.SlideUntil=defender.Ready;
            double behind=carrier.Facing.Dot((defender.Position-carrier.Position).Normalized);
            bool dangerous=behind<(slide?-.45:-.64)&&offset.Length<(slide?1.65:1.4)&&(slide||defender.Velocity.Length>3.4);
            if(dangerous)
            {
                Fouls[defender.Team]++;
                bool penalty=Rules.InOwnPenaltyArea(defender.Team,carrier.Position);
                Vec2 spot=penalty?new Vec2(defender.Team==0?-41.5:41.5,0):ClampField(carrier.Position);
                BeginRestart(penalty?RestartKind.Penalty:RestartKind.DirectFreeKick,carrier.Team,spot);
                return ChallengeResult.Foul;
            }
            if((Ball.Position-defender.Position).Length>(slide?1.52:1.24))return ChallengeResult.Missed;
            // Dislodge the ball; a tackle is not a guaranteed change of possession.
            Owner=-1;Hands=false;LastTouch=id;locked=id;lockedUntil=Time+.18;
            offsideMask=0;directRestartTaker=-1;Buffer.Clear();
            carrier.Ready=Math.Max(carrier.Ready,Time+.20);
            Vec2 direction=(Ball.Position-defender.Position).Normalized;
            if(direction.Length<.001)direction=defender.Facing;
            Ball.Velocity=direction*(slide?5.2:3.8);Ball.Height=Flight.Radius;Ball.Vertical=0;Ball.Spin=0;
            return ChallengeResult.Won;
        }
        public bool Switch(int id)
        {
            if(id<0||id>=11||id==User)return false;
            User=id;Buffer.Clear();return true;
        }
        public void Tick(Vec2 input,bool sprint=false)
        {
            TickNumber++;
            if(Phase!=MatchPhase.Playing)
            {
                if(Time<phaseUntil)return;
                if(Phase==MatchPhase.Goal){BeginRestart(RestartKind.Kickoff,RestartTeam,new Vec2());return;}
                if(Phase==MatchPhase.Restart){ExecuteRestart();return;}
                return;
            }
            var action=Buffer.Advance(Time,User,Owner,true,false);
            if(action==KickPhase.Release && Owner==User)
            {
                Strike(User,Buffer.Action,Buffer.Aim,Buffer.Power);
                Buffer.Acknowledge(true);
            }
            int[] press={Closest(0),Closest(1)};
            for(int i=0;i<22;i++)
            {
                Athlete p=Players[i];
                Vec2 desired;
                if(i==User)desired=input.Limit(1);
                else
                {
                    Vec2 target;
                    if(p.Keeper)target=new Vec2(p.Team==0?-48:48,PlayMath.Clamp(Ball.Position.Y*.18,-3,3));
                    else if(i==Owner)target=ClampField(p.Position+new Vec2(p.Team==0?10:-10,0));
                    else if(i==press[p.Team]&&(Owner<0||Players[Owner].Team!=p.Team))target=Ball.Position;
                    else target=ClampField(p.Home+(Ball.Position-p.Home)*.13);
                    Vec2 d=target-p.Position;desired=d.Length>.25?d.Normalized:new Vec2();
                }
                double top=Time<p.SlideUntil?0:p.Keeper?4.2:i==User&&sprint?7.7:5.6;
                Vec2 targetVelocity=desired*(top*(.72+.28*p.Stamina));
                Vec2 dv=targetVelocity-p.Velocity;
                p.Velocity+=dv.Limit((desired.Length<.01?17.5:13.0*(.75+.25*p.Stamina))*Flight.Step);
                if(p.Velocity.Length>.12)p.Facing=p.Velocity.Normalized;
                p.Position=ClampField(p.Position+p.Velocity*Flight.Step);
                p.Stamina=PlayMath.Clamp(p.Stamina+(i==User&&sprint&&desired.Length>.5?-.055:.022)*Flight.Step,0,1);
            }
            if(Owner>=0)
            {
                Athlete p=Players[Owner];Vec2 anchor=p.Position+p.Facing*.48;
                if(Hands){Ball.Position=anchor;Ball.Height=.95;Ball.Velocity=new Vec2();}
                else if((Ball.Position-p.Position).Length>1.5){Launch(Owner,Ball.Velocity,0,deliberate:false);}
                else
                {
                    if(Time>=nextTouch||(Ball.Position-anchor).Length>.47)
                    {Ball.Velocity=(p.Velocity+(anchor-Ball.Position)*5.5).Limit(10.5);nextTouch=Time+(.25-.12*PlayMath.Clamp(p.Velocity.Length/7.7,0,1));}
                    Ball.Velocity=Ball.Velocity.Brake(2.2*Flight.Step);Ball.Position+=Ball.Velocity*Flight.Step;Ball.Height=Flight.Radius;
                }
                if(Owner>=11&&!Hands&&Time>=p.Ready&&Math.Abs(p.Position.X)>30)
                {Strike(Owner,"shoot",new Vec2(-HalfLength,0)-Ball.Position,.65);p.Ready=Time+.8;}
                else if(Owner>=11&&Hands&&Time>=p.Ready){Strike(Owner,"pass",new Vec2(-1,0),.65);p.Ready=Time+.8;}
                else if(Owner>=0&&!Hands)
                {
                    // Conservative standing interception only; foul rules pending.
                    int opponent=Closest(1-p.Team);
                    if(opponent>=0&&opponent!=User&&Time>=Players[opponent].Ready&&(Players[opponent].Position-Ball.Position).Length<.35)
                    {Players[opponent].Ready=Time+.5;Possess(opponent);Buffer.Clear();}
                }
            }
            else
            {
                BallState before=Ball;Ball=Flight.Advance(Ball);
                int best=-1;double first=double.PositiveInfinity;
                for(int i=0;i<22;i++)
                {
                    Athlete p=Players[i];if(Time<p.Ready||i==locked&&Time<lockedUntil)continue;
                    bool canHandle=p.Keeper&&Rules.InOwnPenaltyArea(p.Team,Ball.Position);
                    double t=Flight.Contact(before.Position,Ball.Position,before.Height,Ball.Height,p.Position,canHandle?1.0:.56,canHandle?2.3:.91);
                    if(t<first){first=t;best=i;}
                }
                double boundary=Rules.FirstExit(before.Position,Ball.Position);
                if(boundary<=first&&!double.IsPositiveInfinity(boundary))
                {
                    // Resolve the first whole-ball crossing before any later player contact.
                    Ball.Position=before.Position+(Ball.Position-before.Position)*boundary;
                    Ball.Height=before.Height+(Ball.Height-before.Height)*boundary;
                    CheckLines(force:true);
                    return;
                }
                if(best>=0)
                {
                    Ball.Position=before.Position+(Ball.Position-before.Position)*first;
                    Ball.Height=before.Height+(Ball.Height-before.Height)*first;
                    Athlete p=Players[best];
                    if(IsOffsideCandidate(best)){BeginRestart(RestartKind.IndirectFreeKick,1-p.Team,ClampField(Ball.Position));return;}
                    bool handle=p.Keeper&&Rules.InOwnPenaltyArea(p.Team,Ball.Position);
                    if(handle)
                    {
                        KeeperResult r=ActionMath.KeeperContact(Ball.Velocity,p.Velocity,Ball.Height,Math.Abs(Ball.Position.Y-p.Position.Y));
                        p.Ready=Time+r.Duration;
                        if(r.Parry){LastTouch=best;locked=best;lockedUntil=p.Ready;Ball.Velocity=new Vec2(p.Team==0?1:-1,Math.Sign(Ball.Velocity.Y)*.35).Normalized*Math.Max(5,Ball.Velocity.Length*.48);Ball.Vertical=1.2;}
                        else Possess(best,true);
                    }
                    else {Vec2 incoming=Ball.Velocity;Possess(best);Ball.Velocity=PlayMath.FirstTouch(incoming,p.Velocity,p.Facing,0);}
                }
            }
            CheckLines();
        }
        private int Closest(int team)
        {
            int best=-1;double cost=double.PositiveInfinity;
            for(int i=team*11+1;i<team*11+11;i++)
            {Athlete p=Players[i];double c=PlayMath.Arrival(p.Position,p.Velocity,Ball.Position,1,p.Stamina,p.Ready,Time);if(c<cost){cost=c;best=i;}}
            return best;
        }
        private void Strike(int id,string action,Vec2 aim,double power)
        {
            Athlete p=Players[id];Vec2 d=aim.Length>.01?aim.Normalized:p.Facing;
            bool shot=action=="shoot";
            if(shot)d=d.Rotate(ActionMath.StrikeError(p.Facing,d,p.Stamina));
            double speed=shot?16+14*power:8+12*power;
            double lift=shot?PlayMath.ShotLift(Math.Max(1,Math.Abs((p.Team==0?HalfLength:-HalfLength)-Ball.Position.X)),speed,.28+1.57*power):action=="loft"?4.5+2*power:0;
            Launch(id,d*speed,lift);
        }
        private void BeginRestart(RestartKind kind,int team,Vec2 spot)
        {
            Phase=MatchPhase.Restart;Restart=kind;RestartTeam=team;RestartSpot=spot;phaseUntil=Time+.8;Owner=-1;Hands=false;offsideMask=0;directRestartTaker=-1;Buffer.Clear();
            Ball=new BallState(spot,new Vec2(),Flight.Radius,0,0);
        }
        private void ExecuteRestart()
        {
            int id=RestartKind.Kickoff==Restart?RestartTeam*11+10:Closest(RestartTeam);
            if(Restart==RestartKind.Kickoff)foreach(Athlete p in Players){p.Position=p.Home;p.Velocity=new Vec2();}
            Players[id].Position=ClampField(RestartSpot-Players[id].Facing*.48);Players[id].Velocity=new Vec2();
            Phase=MatchPhase.Playing;Possess(id);
            if(Restart==RestartKind.ThrowIn||Restart==RestartKind.GoalKick||Restart==RestartKind.Corner)directRestartTaker=id;
        }
        private void CheckLines(bool force=false)
        {
            if(Math.Abs(Ball.Position.X)>HalfLength+Flight.Radius||(force&&Math.Abs(Ball.Position.X)>=HalfLength+Flight.Radius-1e-8))
            {
                int attack=Ball.Position.X>0?0:1;
                if(Math.Abs(Ball.Position.Y)<GoalHalfWidth-Flight.Radius&&Ball.Height<GoalHeight-Flight.Radius)
                {
                    Score[attack]++;RestartTeam=1-attack;Phase=MatchPhase.Goal;phaseUntil=Time+1.2;Owner=-1;Hands=false;Buffer.Clear();Ball.Velocity=new Vec2();Ball.Vertical=0;return;
                }
                int lastTeam=LastTouch<0?attack:Players[LastTouch].Team;
                bool corner=lastTeam!=attack;
                BeginRestart(corner?RestartKind.Corner:RestartKind.GoalKick,corner?attack:1-attack,new Vec2(Math.Sign(Ball.Position.X)*(corner?HalfLength-.3:47),corner?Math.Sign(Ball.Position.Y)*(HalfWidth-.3):0));
            }
            else if(Math.Abs(Ball.Position.Y)>HalfWidth+Flight.Radius||(force&&Math.Abs(Ball.Position.Y)>=HalfWidth+Flight.Radius-1e-8))
                BeginRestart(RestartKind.ThrowIn,LastTouch<0?0:1-Players[LastTouch].Team,new Vec2(PlayMath.Clamp(Ball.Position.X,-52,52),Math.Sign(Ball.Position.Y)*(HalfWidth-.3)));
        }
    }
}
