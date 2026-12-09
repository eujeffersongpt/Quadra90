using System;
namespace Quadra90.Core
{
    public enum OpponentDifficulty { Relaxed, Standard, Challenging }
    public enum ChallengeResult { Rejected, Missed, Won, Foul }
    public enum MatchPhase { Playing, Goal, Restart, Finished, HalfTime }
    public enum RestartKind { Kickoff, ThrowIn, Corner, GoalKick, IndirectFreeKick, DirectFreeKick, Penalty }
    public sealed class Athlete
    {
        public readonly int Id, Team;
        public readonly bool Keeper;
        public int AttackSign{get;internal set;}
        public Vec2 Position, Velocity, Facing, Home;
        public double Stamina=1, Ready;
        public double SlideUntil;
        public MotionCue Motion;
        public Athlete(int id, Vec2 home)
        {Id=id;Team=id/11;Keeper=id%11==0;Home=Position=home;AttackSign=Team==0?1:-1;Facing=new Vec2(AttackSign,0);}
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
        public readonly SoundFeed Sounds=new SoundFeed();
        private void Sound(SoundKind kind,double strength=.5)=>Sounds.Emit(kind,new Vec3(Ball.Position.X,Ball.Height,Ball.Position.Y),strength);
        public BallState Ball;
        public int Owner{get;private set;}=-1;
        public int LastTouch{get;private set;}=-1;
        public int User{get;private set;}=10;
        public bool Hands{get;private set;}
        public long TickNumber{get;private set;}
        public long ActiveTicks{get;private set;}
        public long HalfTicks{get;}
        public int Half{get;private set;}=1;
        public double MatchSeconds=>Math.Min(5400,ActiveTicks*2700.0/HalfTicks);
        public int AttackSign(int team)=>(team==0?1:-1)*(Half==1?1:-1);
        public double Time=>TickNumber*Flight.Step;
        public MatchPhase Phase{get;private set;}=MatchPhase.Playing;
        public RestartKind Restart{get;private set;}
        public int RestartTeam{get;private set;}
        public Vec2 RestartSpot{get;private set;}
        private double nextTouch,lockedUntil,phaseUntil,possessedAt;
        private int locked=-1;
        private uint offsideMask;
        private int directRestartTaker=-1;
        public int RestartTaker{get;private set;}=-1;
        public bool RestartReady=>Phase==MatchPhase.Restart&&Time>=phaseUntil;
        private int restrictedTaker=-1;
        private RestartKind restrictedKind;
        private int restrictedTeam=-1;
        private long motionSequence;
        // Conservative back-pass model: deliberate foot release or direct throw
        // by a teammate blocks automatic handling until controlled possession.
        private int handsBlockedTeam=-1;
        private int handlingLockKeeper=-1;
        public bool CanHandle(int id,Vec2 contact)=>id>=0&&id<22&&Players[id].Keeper&&Players[id].Team!=handsBlockedTeam&&id!=handlingLockKeeper&&Rules.InOwnPenaltyArea(Players[id].Team,contact,Players[id].AttackSign);
        private void Emit(Athlete athlete,MotionKind kind,double duration,double windup=0)
        {
            athlete.Motion=new MotionCue(++motionSequence,kind,Math.Max(0,Time-windup),Time,Time+duration,new Vec3(Ball.Position.X,Ball.Height,Ball.Position.Y));
        }
        public bool IsOffsideCandidate(int id)=>id>=0&&id<22&&(offsideMask&(1u<<id))!=0;
        public OpponentDifficulty Difficulty{get;private set;}
        public static OpponentDifficulty ReadDifficulty(int value)=>value==0?OpponentDifficulty.Relaxed:value==2?OpponentDifficulty.Challenging:OpponentDifficulty.Standard;
        private double OpponentDecisionScale=>Difficulty==OpponentDifficulty.Relaxed?1.65:Difficulty==OpponentDifficulty.Challenging?.65:1;
        public Match(double halfSeconds=180,OpponentDifficulty difficulty=OpponentDifficulty.Standard)
        {
            if(double.IsNaN(halfSeconds)||double.IsInfinity(halfSeconds)||halfSeconds<1||halfSeconds>3600)throw new ArgumentOutOfRangeException(nameof(halfSeconds));
            if(difficulty!=OpponentDifficulty.Relaxed&&difficulty!=OpponentDifficulty.Standard&&difficulty!=OpponentDifficulty.Challenging)
                throw new ArgumentOutOfRangeException(nameof(difficulty));
            Difficulty=difficulty;
            HalfTicks=(long)Math.Round(halfSeconds/Flight.Step);Reset();
        }
        public bool TryStartRematch(OpponentDifficulty difficulty)
        {
            if(Phase!=MatchPhase.Finished||ReadDifficulty((int)difficulty)!=difficulty)return false;
            long sequence=motionSequence;
            Difficulty=difficulty;
            Reset();
            motionSequence=sequence; // Presentation must not confuse a new shot with an old cue.
            return true;
        }
        public void Reset()
        {
            Sounds.Reset();
            Vec2[] formation={new Vec2(-48,0),new Vec2(-32,-23),new Vec2(-34,-8),new Vec2(-34,8),new Vec2(-32,23),new Vec2(-13,-20),new Vec2(-16,0),new Vec2(-13,20),new Vec2(4,-19),new Vec2(4,19),new Vec2(-.6,0)};
            for(int id=0;id<22;id++){Vec2 p=formation[id%11]*(id<11?1:-1);Players[id]=new Athlete(id,p);}
            Score[0]=Score[1]=0;Fouls[0]=Fouls[1]=0;TickNumber=0;ActiveTicks=0;Half=1;motionSequence=0;Phase=MatchPhase.Playing;User=10;locked=-1;lockedUntil=0;offsideMask=0;directRestartTaker=-1;RestartTaker=-1;restrictedTaker=-1;restrictedTeam=-1;handlingLockKeeper=-1;Buffer.Clear();Possess(10);
        }
        public static Vec2 ClampField(Vec2 p)=>new Vec2(PlayMath.Clamp(p.X,-HalfLength+.3,HalfLength-.3),PlayMath.Clamp(p.Y,-HalfWidth+.3,HalfWidth-.3));
        public void Possess(int id,bool hands=false)
        {
            if(id<0||id>=22||hands&&!Players[id].Keeper)throw new ArgumentException("Invalid possession");
            if(hands&&id==handlingLockKeeper)throw new InvalidOperationException("Keeper cannot rehandle before another player touches");
            if(id!=handlingLockKeeper)handlingLockKeeper=-1;
            if(Players[id].Keeper&&Players[id].Team==handsBlockedTeam&&!hands)handlingLockKeeper=id;
            Owner=id;LastTouch=id;Hands=hands;nextTouch=Time;possessedAt=Time;offsideMask=0;handsBlockedTeam=-1;
            if(directRestartTaker!=id)directRestartTaker=-1;
            if(restrictedTaker!=id){restrictedTaker=-1;restrictedTeam=-1;}
            Athlete p=Players[id];
            Ball=new BallState(p.Position+p.Facing*.48,new Vec2(),hands?.95:Flight.Radius,0,0);
        }
        public void Launch(int id,Vec2 velocity,double lift,double spin=0,bool deliberate=true,bool blocksHandling=true)
        {
            if(id<0||id>=22||Owner!=id)throw new InvalidOperationException("Launch requires possession");
            offsideMask=deliberate&&id!=directRestartTaker?Rules.OffsideSnapshot(Players,id,Ball.Position):0;
            if(Hands&&Players[id].Keeper)handlingLockKeeper=id;
            handsBlockedTeam=deliberate&&blocksHandling?Players[id].Team:-1;
            directRestartTaker=-1;
            Owner=-1;Hands=false;LastTouch=id;locked=id;lockedUntil=Time+.18;
            Ball.Velocity=velocity;Ball.Vertical=lift;Ball.Spin=spin;
            if(deliberate)Sound(Players[id].Motion.Kind==MotionKind.Throw&&Players[id].Motion.Contact==Time?SoundKind.Throw:SoundKind.Kick,velocity.Length/30);
        }
        public bool Stage(string action,Vec2 direction,double power)
        {
            if(Phase==MatchPhase.Restart)return RestartTeam==0&&RestartTaker==User&&TakeRestart(action,direction,power);
            return Buffer.Stage(action,User,Owner,(Players[User].Position-Ball.Position).Length,
                Owner<0&&PredictReception(User),Phase==MatchPhase.Playing,Time,direction,PlayMath.Clamp(power,0,1));
        }
        public bool PredictReception(int id)
        {
            if(id<0||id>=22||Owner>=0||Phase!=MatchPhase.Playing||IsOffsideCandidate(id))return false;
            var p=Players[id];
            var sample=Ball;
            // Bounded prediction, only to permit a buffered first-time command.
            // Actual reception still depends on the regular contact/rules path.
            for(int i=1;i<=36;i++)
            {
                sample=Flight.Advance(sample);
                if(Math.Abs(sample.Position.X)>HalfLength+Flight.Radius||Math.Abs(sample.Position.Y)>HalfWidth+Flight.Radius)return false;
                if(sample.Height>.91)continue;
                double t=i*Flight.Step;
                double arrival=PlayMath.Arrival(p.Position,p.Velocity,sample.Position,1,p.Stamina,Math.Max(p.Ready,p.SlideUntil),Time);
                if(arrival<=t+.12)return true;
            }
            return false;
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
            Emit(defender,slide?MotionKind.Slide:MotionKind.Tackle,slide?.76:.45);
            double behind=carrier.Facing.Dot((defender.Position-carrier.Position).Normalized);
            bool dangerous=behind<(slide?-.45:-.64)&&offset.Length<(slide?1.65:1.4)&&(slide||defender.Velocity.Length>3.4);
            if(dangerous)
            {
                Fouls[defender.Team]++;Sound(SoundKind.Tackle,.8);
                bool penalty=Rules.InOwnPenaltyArea(defender.Team,carrier.Position,defender.AttackSign);
                Vec2 spot=penalty?new Vec2(-defender.AttackSign*41.5,0):ClampField(carrier.Position);
                BeginRestart(penalty?RestartKind.Penalty:RestartKind.DirectFreeKick,carrier.Team,spot);
                return ChallengeResult.Foul;
            }
            if((Ball.Position-defender.Position).Length>(slide?1.52:1.24))return ChallengeResult.Missed;
            // Dislodge the ball; a tackle is not a guaranteed change of possession.
            Owner=-1;Hands=false;LastTouch=id;locked=id;lockedUntil=Time+.18;
            offsideMask=0;directRestartTaker=-1;handsBlockedTeam=-1;handlingLockKeeper=-1;Buffer.Clear();
            carrier.Ready=Math.Max(carrier.Ready,Time+.20);
            Vec2 direction=(Ball.Position-defender.Position).Normalized;
            if(direction.Length<.001)direction=defender.Facing;
            Sound(SoundKind.Tackle,slide?.8:.5);
            Ball.Velocity=direction*(slide?5.2:3.8);Ball.Height=Flight.Radius;Ball.Vertical=0;Ball.Spin=0;
            return ChallengeResult.Won;
        }
        // Internal acquisition after an actual interception or reception.
        // Do not transfer control merely because a pass has been attempted.
        private void AcquireFromPlay(int id,bool hands=false)
        {
            Possess(id,hands);
            if(id<11&&id!=User){User=id;Buffer.Clear();}
            else if(id>=11)Buffer.Clear();
        }
        public int SuggestedSwitch()
        {
            if(Phase!=MatchPhase.Playing)return -1;
            if(Owner>=0&&Owner<11)return Owner==User?-1:Owner;
            Vec2 target=Ball.Position;
            if(Owner<0)
            {
                var predicted=Ball;
                for(int i=0;i<21;i++)predicted=Flight.Advance(predicted);
                target=ClampField(predicted.Position);
            }
            int best=-1;double cost=double.PositiveInfinity;
            for(int i=1;i<11;i++)
            {
                if(i==User||IsOffsideCandidate(i))continue;
                var p=Players[i];
                double c=PlayMath.Arrival(p.Position,p.Velocity,target,1,p.Stamina,Math.Max(p.Ready,p.SlideUntil),Time);
                if(c<cost){cost=c;best=i;}
            }
            return best;
        }
        public bool Switch(int id)
        {
            if(id<0||id>=11||id==User||Phase!=MatchPhase.Playing)return false;
            if(Owner>=0&&Owner<11&&id!=Owner)return false;
            User=id;Buffer.Clear();return true;
        }
        public void Tick(Vec2 input,bool sprint=false)
        {
            if(Phase==MatchPhase.Finished)return;
            TickNumber++;
            if(Phase==MatchPhase.HalfTime)
            {
                if(Time>=phaseUntil)BeginRestart(RestartKind.Kickoff,1,new Vec2());
                return;
            }
            // Compressed active-play clock for the diagnostic mode; no stoppage
            // time/penalty extension yet. Resolve goals in the preceding tick.
            if(ActiveTicks>=HalfTicks*Half)
            {
                if(Half==1)BeginHalfTime();else FinishMatch();
                return;
            }
            if(Phase!=MatchPhase.Playing)
            {
                if(Time<phaseUntil)return;
                if(Phase==MatchPhase.Goal){BeginRestart(RestartKind.Kickoff,RestartTeam,new Vec2());return;}
                if(Phase==MatchPhase.Restart){if(RestartTeam==1||Time>=phaseUntil+3.0)AutoRestart();return;}
                return;
            }
            ActiveTicks++;
            var action=Buffer.Advance(Time,User,Owner,true,false);
            if(action==KickPhase.Release && Owner==User)
            {
                Strike(User,Buffer.Action,Buffer.Aim,Buffer.Power,Buffer.FirstTouch?.06:Buffer.Action=="shoot"?.12:.075,assist:true);
                Buffer.Acknowledge(true);
            }
            // This runs every simulation step. Keep the two pressers in locals
            // rather than allocating an array or scanning the team in possession.
            int attackingTeam=Owner>=0?Players[Owner].Team:-1;
            int pressHome=attackingTeam==0?-1:Closest(0);
            int pressAway=attackingTeam==1?-1:Closest(1);
            int cover=-1;
            Vec2 coverTarget=new Vec2();
            if(Owner>=0&&!Hands)
            {
                int defending=1-Players[Owner].Team;
                coverTarget=ClampField(Ball.Position-new Vec2(AttackSign(defending)*5,PlayMath.Clamp(Ball.Position.Y*.2,-3,3)));
                cover=DefensiveCover(defending,defending==0?pressHome:pressAway,coverTarget);
            }
            for(int i=0;i<22;i++)
            {
                Athlete p=Players[i];
                Vec2 desired;
                if(i==User)desired=input.Limit(1);
                else
                {
                    Vec2 target;
                    if(p.Keeper)target=KeeperSetPoint(p.AttackSign,Ball.Position,Owner>=0&&Players[Owner].Team!=p.Team);
                    else if(i==Owner)target=ClampField(p.Position+new Vec2(p.AttackSign*10,0));
                    else if(i==(p.Team==0?pressHome:pressAway))target=Ball.Position;
                    else if(i==cover)target=coverTarget;
                    else target=ClampField(p.Home+(Ball.Position-p.Home)*.13);
                    Vec2 d=target-p.Position;desired=d.Length>.25?d.Normalized:new Vec2();
                }
                bool sprinting=i==User&&sprint&&!p.Keeper&&Time>=p.SlideUntil&&desired.Length>.5;
                double top=Time<p.SlideUntil?0:p.Keeper?4.2:i==User&&sprint?7.7:5.6;
                Vec2 targetVelocity=desired*(top*(.72+.28*p.Stamina));
                Vec2 dv=targetVelocity-p.Velocity;
                double response=desired.Length<.01?17.5:13.0*(.75+.25*p.Stamina);
                if(i==User&&i==Owner&&!p.Keeper&&Time>=p.SlideUntil&&p.Velocity.LengthSquared>1.44)
                {
                    // Respond to a deliberate cut without increasing top speed or
                    // changing an ordinary run, gentle steering, or opponent AI.
                    double dot=desired.Normalized.Dot(p.Velocity.Normalized);
                    double cut=(1-PlayMath.Smooth(-.25,.70,dot))*PlayMath.Smooth(.25,.95,desired.Length);
                    response+=18.0*cut*(.75+.25*p.Stamina);
                }
                p.Velocity+=dv.Limit(response*Flight.Step);
                Vec2 nextPosition=p.Position+p.Velocity*Flight.Step;
                p.Position=ClampField(nextPosition);
                // Remove speed into a field boundary without braking along it.
                // Otherwise backing away first pays off velocity that never moved the player.
                p.Velocity=new Vec2(
                    nextPosition.X!=p.Position.X?0:p.Velocity.X,
                    nextPosition.Y!=p.Position.Y?0:p.Velocity.Y);
                if(p.Velocity.Length>.12)p.Facing=p.Velocity.Normalized;
                // Charge sprint only while it can produce actual running.
                // Holding the button at a boundary or during a slide is not a sprint.
                bool movedForward=p.Velocity.Dot(desired)>.5;
                p.Stamina=PlayMath.Clamp(p.Stamina+(sprinting&&movedForward?-.055:.022)*Flight.Step,0,1);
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
                if(Owner>=11&&!Hands&&Time>=p.Ready&&PassPlanner.ShotRange(p.Team,p.Position,p.AttackSign))
                {Strike(Owner,"shoot",new Vec2(p.AttackSign*HalfLength,0)-Ball.Position,.65);p.Ready=Time+.8;}
                else if(Owner>=11&&Hands&&Time>=p.Ready)
                {
                    var outlet=PassPlanner.Select(Players,p.Id,Ball.Position,p.Facing,17.6,false,false);
                    Strike(p.Id,outlet.Valid?"pass":"loft",outlet.Valid?outlet.Target-Ball.Position:new Vec2(p.AttackSign,0),.8);p.Ready=Time+.8;
                }
                else if(Owner>=11&&!Hands&&Time>=p.Ready&&Time-possessedAt>.24*OpponentDecisionScale)
                {
                    var outlet=PassPlanner.Select(Players,p.Id,Ball.Position,p.Facing,17.6,false,false);
                    if(outlet.Valid&&(outlet.Target.X-p.Position.X)*p.AttackSign>3&&outlet.Clearance>1.1)
                    {Strike(p.Id,"pass",outlet.Target-Ball.Position,.8);p.Ready=Time+.8;}
                    else p.Ready=Time+.25*OpponentDecisionScale;
                }
                else if(Owner>=0&&!Hands)
                {
                    // Conservative standing interception only; foul rules pending.
                    int opponent=Closest(1-p.Team);
                    if(opponent>=0&&opponent!=User&&Time>=Players[opponent].Ready&&(Players[opponent].Position-Ball.Position).Length<.35)
                    {Players[opponent].Ready=Time+.5;AcquireFromPlay(opponent);Buffer.Clear();}
                }
            }
            else
            {
                BallState before=Ball;Ball=Flight.Advance(Ball);
                int best=-1;double first=double.PositiveInfinity;
                for(int i=0;i<22;i++)
                {
                    Athlete p=Players[i];if(Time<p.Ready||i==locked&&Time<lockedUntil)continue;
                    double t=Flight.Contact(before.Position,Ball.Position,before.Height,Ball.Height,p.Position,.56,.91);
                    if(p.Keeper&&p.Team!=handsBlockedTeam&&i!=handlingLockKeeper)
                    {
                        double hand=Flight.Contact(before.Position,Ball.Position,before.Height,Ball.Height,p.Position,1.0,2.3);
                        if(!double.IsPositiveInfinity(hand)&&CanHandle(i,before.Position+(Ball.Position-before.Position)*hand))t=Math.Min(t,hand);
                    }
                    if(t<first){first=t;best=i;}
                }
                double boundary=Rules.FirstExit(before.Position,Ball.Position);
                FrameHit woodwork=GoalFrame.Sweep(before,Ball);
                if(woodwork.Valid&&woodwork.Fraction<=first&&woodwork.Fraction<=boundary)
                {
                    Ball=GoalFrame.Rebound(before,Ball,woodwork);
                    Sound(SoundKind.Post,before.Velocity.Length/30);
                    // Preserve last touch and restart restrictions. Resolve the
                    // next segment on the next fixed step, not a goal this tick.
                    return;
                }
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
                    if(best==restrictedTaker){BeginRestart(RestartKind.IndirectFreeKick,1-p.Team,ClampField(Ball.Position));return;}
                    restrictedTaker=-1;restrictedTeam=-1;
                    if(IsOffsideCandidate(best)){BeginRestart(RestartKind.IndirectFreeKick,1-p.Team,ClampField(Ball.Position));return;}
                    bool handle=CanHandle(best,Ball.Position);
                    if(handle)
                    {
                        KeeperResult r=ActionMath.KeeperContact(Ball.Velocity,p.Velocity,Ball.Height,Math.Abs(Ball.Position.Y-p.Position.Y));
                        p.Ready=Time+r.Duration;
                        Sound(SoundKind.Save,r.Speed/25);
                        Emit(p,r.Kind=="dive"?MotionKind.Dive:r.Kind=="collect"?MotionKind.Collect:MotionKind.Save,r.Duration);
                        if(r.Parry){if(best!=handlingLockKeeper)handlingLockKeeper=-1;LastTouch=best;locked=best;lockedUntil=p.Ready;Ball.Velocity=new Vec2(p.AttackSign,Math.Sign(Ball.Velocity.Y)*.35).Normalized*Math.Max(5,Ball.Velocity.Length*.48);Ball.Vertical=1.2;}
                        else AcquireFromPlay(best,true);
                    }
                    else {Vec2 incoming=Ball.Velocity;AcquireFromPlay(best);Ball.Velocity=PlayMath.FirstTouch(incoming,p.Velocity,p.Facing,0);}
                }
            }
            CheckLines();
        }
        // Close the angle on a central attacker with control of the ball.
        // Keep the keeper goal-side, and avoid rushing out for wide or loose balls.
        internal static Vec2 KeeperSetPoint(int attackSign,Vec2 ball,bool opponentInControl)
        {
            double goal=-attackSign*HalfLength;
            double depth=(ball.X-goal)*attackSign;
            double forward=HalfLength-48;
            double lateral=PlayMath.Clamp(ball.Y*.18,-3,3);
            if(opponentInControl&&depth>0&&depth<24&&Math.Abs(ball.Y)<16)
            {
                double central=1-Math.Abs(ball.Y)/16;
                double pressure=PlayMath.Clamp((24-depth)/10,0,1);
                double limit=Math.Max(.7,depth-1.2);
                forward=Math.Min(forward+3.2*central*pressure,limit);
            }
            return new Vec2(goal+attackSign*forward,lateral);
        }
        // One second defender screens the lane, without dragging the full line out of shape.
        internal int DefensiveCover(int team,int presser,Vec2 target)
        {
            int best=-1;
            double cost=double.PositiveInfinity;
            for(int i=team*11+1;i<team*11+11;i++)
            {
                if(i==presser||i==User)continue;
                Athlete p=Players[i];
                double ready=Math.Max(p.Ready,p.SlideUntil);
                if(ready-Time>.25||(p.Position-target).Length>13)continue;
                double arrival=PlayMath.Arrival(p.Position,p.Velocity,target,1,p.Stamina,ready,Time);
                if(arrival<cost){cost=arrival;best=i;}
            }
            return best;
        }
        private int Closest(int team)
        {
            int best=-1;double cost=double.PositiveInfinity;
            for(int i=team*11+1;i<team*11+11;i++)
            {Athlete p=Players[i];double c=PlayMath.Arrival(p.Position,p.Velocity,Ball.Position,1,p.Stamina,p.Ready,Time);if(c<cost){cost=c;best=i;}}
            return best;
        }
        private void Strike(int id,string action,Vec2 aim,double power,double windup=0,bool assist=false)
        {
            Athlete p=Players[id];Vec2 d=aim.Length>.01?aim.Normalized:p.Facing;
            bool shot=action=="shoot";
            if(shot)d=d.Rotate(ActionMath.StrikeError(p.Facing,d,p.Stamina));
            double speed=shot?16+14*power:8+12*power;
            if(assist&&(action=="pass"||action=="through"))
            {
                var plan=PassPlanner.Select(Players,id,Ball.Position,d,speed,action=="through",true);
                if(plan.Valid)d=(plan.Target-Ball.Position).Normalized;
            }
            // A short distribution from the keeper's hands is a throw, not a ground kick.
            // Keep punts and all foot-controlled passes on their existing path.
            if(Hands&&(action=="pass"||action=="through"))
            {
                Emit(p,MotionKind.Throw,.42,windup);
                Launch(id,d*speed,1.8+1.3*power,blocksHandling:false);
                return;
            }
            double lift=shot?PlayMath.ShotLift(Math.Max(1,Math.Abs(p.AttackSign*HalfLength-Ball.Position.X)),speed,.28+1.57*power):action=="loft"?4.5+2*power:0;
            Emit(p,shot?MotionKind.Shoot:action=="loft"?MotionKind.Loft:action=="through"?MotionKind.Through:MotionKind.Pass,shot?.48:.30,windup);
            Launch(id,d*speed,lift,blocksHandling:!Hands);
        }
        private void ClearPeriodState()
        {
            Owner=-1;LastTouch=-1;Hands=false;Buffer.Clear();offsideMask=0;directRestartTaker=-1;
            restrictedTaker=-1;restrictedTeam=-1;handsBlockedTeam=-1;handlingLockKeeper=-1;locked=-1;lockedUntil=0;RestartTaker=-1;
            foreach(var p in Players){p.Velocity=new Vec2();p.Ready=Time;p.SlideUntil=0;p.Motion=default;}
        }
        private void BeginHalfTime()
        {
            Sound(SoundKind.Whistle);ClearPeriodState();Half=2;Phase=MatchPhase.HalfTime;phaseUntil=Time+2;
            foreach(var p in Players)
            {
                p.AttackSign=AttackSign(p.Team);p.Home=p.Home*-1;p.Position=p.Home;p.Facing=new Vec2(p.AttackSign,0);
                p.Stamina=Math.Min(1,p.Stamina+.18);
            }
            Ball=new BallState(new Vec2(),new Vec2(),Flight.Radius,0,0);
        }
        private void FinishMatch()
        {
            Sound(SoundKind.Whistle);ClearPeriodState();Phase=MatchPhase.Finished;Ball.Velocity=new Vec2();Ball.Vertical=0;Ball.Spin=0;
        }
        private void BeginRestart(RestartKind kind,int team,Vec2 spot)
        {
            Sound(SoundKind.Whistle,.55);
            Phase=MatchPhase.Restart;Restart=kind;RestartTeam=team;RestartSpot=spot;phaseUntil=Time+.8;Owner=-1;Hands=false;offsideMask=0;directRestartTaker=-1;restrictedTaker=-1;restrictedTeam=-1;handsBlockedTeam=-1;handlingLockKeeper=-1;Buffer.Clear();
            Ball=new BallState(spot,new Vec2(),Flight.Radius,0,0);
            if(kind==RestartKind.Kickoff)foreach(Athlete p in Players){p.Position=p.Home;p.Velocity=new Vec2();p.Facing=new Vec2(p.AttackSign,0);}
            RestartTaker=kind==RestartKind.Kickoff||kind==RestartKind.Penalty?team*11+10:kind==RestartKind.GoalKick?team*11:Closest(team);
            double side=AttackSign(team);
            Vec2 facing=new Vec2(side,0);
            if(kind==RestartKind.ThrowIn)facing=new Vec2(0,-Math.Sign(spot.Y));
            else if(kind==RestartKind.Corner)facing=new Vec2(-side,-Math.Sign(spot.Y)).Normalized;
            Athlete taker=Players[RestartTaker];
            taker.Facing=facing;taker.Position=ClampField(spot-facing*.48);taker.Velocity=new Vec2();
            if(team==0)User=RestartTaker;
            // Deterministic prototype placement, not full encroachment enforcement.
            double clearance=kind==RestartKind.ThrowIn?2:9.15;
            foreach(Athlete p in Players)
            {
                if(p.Id==RestartTaker)continue;
                p.Velocity=new Vec2();
                if(kind==RestartKind.Penalty)
                {
                    if(p.Keeper&&p.Team!=team){p.Position=new Vec2(side*(HalfLength-.15),0);p.Facing=new Vec2(-side,0);continue;}
                    if((p.Position-spot).Length<9.2||p.Position.X*side>spot.X*side)
                        p.Position=ClampField(new Vec2(side*30,((p.Id%11)-5)*2.5));
                }
                else if(p.Team!=team)
                {
                    Vec2 d=p.Position-spot;
                    if(d.Length<clearance)
                    {
                        if(d.Length<.01)d=new Vec2(-side,0);
                        p.Position=ClampField(spot+d.Normalized*(clearance+.2));
                    }
                }
            }
        }
        public bool TakeRestart(string action,Vec2 aim,double power)
        {
            if(!RestartReady||RestartTaker<0||!Rules.RestartActionAllowed(Restart,action))return false;
            int id=RestartTaker;
            Athlete p=Players[id];
            double side=p.AttackSign;
            Vec2 d=aim.Length>.01?aim.Normalized:p.Facing;
            if(Restart==RestartKind.ThrowIn&&d.Y*Math.Sign(RestartSpot.Y)>=-.05)return false;
            if(Restart==RestartKind.Penalty&&d.X*side<=0)return false;
            RestartKind kind=Restart;
            Phase=MatchPhase.Playing;
            Possess(id);
            Ball.Position=RestartSpot;Ball.Height=kind==RestartKind.ThrowIn?1.65:Flight.Radius;
            if(kind==RestartKind.ThrowIn||kind==RestartKind.GoalKick||kind==RestartKind.Corner)directRestartTaker=id;
            power=PlayMath.Clamp(power,0,1);
            if(kind==RestartKind.ThrowIn){Emit(p,MotionKind.Throw,.55);Launch(id,d*(7+7*power),2.0+1.5*power);}
            else Strike(id,action,d,power);
            restrictedTaker=id;restrictedKind=kind;restrictedTeam=p.Team;
            RestartTaker=-1;
            return true;
        }
        private void AutoRestart()
        {
            double side=AttackSign(RestartTeam);
            Vec2 d=Restart==RestartKind.ThrowIn?new Vec2(0,-Math.Sign(RestartSpot.Y)):Restart==RestartKind.Corner?new Vec2(-side*.35,-Math.Sign(RestartSpot.Y)):new Vec2(side,0);
            if(Restart==RestartKind.Kickoff)d=new Vec2(-side,.25);
            string action=Restart==RestartKind.Penalty?"shoot":Restart==RestartKind.Corner||Restart==RestartKind.GoalKick?"loft":"pass";
            TakeRestart(action,d,.55);
        }
        private void CheckLines(bool force=false)
        {
            if(Math.Abs(Ball.Position.X)>HalfLength+Flight.Radius||(force&&Math.Abs(Ball.Position.X)>=HalfLength+Flight.Radius-1e-8))
            {
                int attack=Ball.Position.X*AttackSign(0)>0?0:1;
                if(Math.Abs(Ball.Position.Y)<GoalHalfWidth-Flight.Radius&&Ball.Height<GoalHeight-Flight.Radius)
                {
                    if(restrictedTaker>=0)
                    {
                        bool ownGoal=restrictedTeam!=attack;
                        bool indirect=restrictedKind==RestartKind.IndirectFreeKick||restrictedKind==RestartKind.ThrowIn;
                        if(ownGoal||indirect)
                        {
                            double side=Ball.Position.X>0?1:-1;
                            BeginRestart(ownGoal?RestartKind.Corner:RestartKind.GoalKick,ownGoal?attack:1-attack,new Vec2(side*(ownGoal?HalfLength-.3:47),ownGoal?(Ball.Position.Y>=0?1:-1)*(HalfWidth-.3):0));
                            return;
                        }
                    }
                    Sound(SoundKind.Goal,1);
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
