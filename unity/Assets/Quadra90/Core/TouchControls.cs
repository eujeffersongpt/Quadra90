using System;
namespace Quadra90.Core
{
    public enum ControlContext { Attack, Loose, Defend, Restart, Penalty, Throw, Disabled }
    public enum MobileAction { None, Pass, Through, Loft, Shoot, Tackle, Slide, Switch, Sprint }
    public readonly struct MobileCommand
    {
        public readonly MobileAction Action;
        public readonly Vec2 Aim;
        public readonly double Power;
        public MobileCommand(MobileAction action,Vec2 aim,double power){Action=action;Aim=aim;Power=power;}
    }
    // Coordinates are in units of safe-area height; y increases upwards.
    public sealed class TouchControls
    {
        public const double StickRadius=.11, ButtonRadius=.061;
        public int StickId{get;private set;}=-1;
        public int ActionId{get;private set;}=-1;
        public int SprintId{get;private set;}=-1;
        public Vec2 Origin{get;private set;}
        public Vec2 Direction{get;private set;}
        public MobileAction Held{get;private set;}
        public double Aspect{get;private set;}=16.0/9;
        public ControlContext Context{get;private set;}=ControlContext.Disabled;
        public bool Sprint=>SprintId>=0;
        private double started;
        public double Charge(double now)=>Held==MobileAction.None?0:PlayMath.Clamp((now-started)/.7,0,1);
        public static ControlContext ForMatch(Match m)
        {
            if(m.Phase==MatchPhase.Restart)
            {
                if(m.RestartTeam!=0||!m.RestartReady)return ControlContext.Disabled;
                if(m.Restart==RestartKind.Penalty)return ControlContext.Penalty;
                if(m.Restart==RestartKind.ThrowIn)return ControlContext.Throw;
                return ControlContext.Restart;
            }
            if(m.Phase!=MatchPhase.Playing)return ControlContext.Disabled;
            return m.Owner==m.User?ControlContext.Attack:m.Owner<11?ControlContext.Loose:ControlContext.Defend;
        }
        public static MobileAction ActionAt(ControlContext context,int slot)
        {
            switch(context)
            {
                case ControlContext.Attack:
                case ControlContext.Loose:
                    return slot==0?MobileAction.Pass:slot==1?MobileAction.Shoot:slot==2?MobileAction.Through:slot==3?MobileAction.Sprint:MobileAction.Switch;
                case ControlContext.Defend:
                    return slot==0?MobileAction.Tackle:slot==1?MobileAction.Slide:slot==3?MobileAction.Sprint:slot==4?MobileAction.Switch:MobileAction.None;
                case ControlContext.Restart:
                    return slot==0?MobileAction.Pass:slot==1?MobileAction.Shoot:slot==2?MobileAction.Loft:MobileAction.None;
                case ControlContext.Penalty:return slot==1?MobileAction.Shoot:MobileAction.None;
                case ControlContext.Throw:return slot==0?MobileAction.Pass:slot==2?MobileAction.Loft:MobileAction.None;
                default:return MobileAction.None;
            }
        }
        public Vec2 Center(int slot)
        {
            switch(slot){case 0:return new Vec2(Aspect-.25,.18);case 1:return new Vec2(Aspect-.095,.18);case 2:return new Vec2(Aspect-.17,.33);case 3:return new Vec2(Aspect-.405,.105);default:return new Vec2(Aspect-.095,.47);}
        }
        public void Layout(double aspect)
        {
            double a=Math.Max(1.3,aspect);
            if(Math.Abs(a-Aspect)>.0001){Clear();Aspect=a;}
        }
        public void SetContext(ControlContext context)
        {
            if(context==Context)return;
            // Attack and loose-ball use identical buttons. A held action may
            // survive reception by the same controlled athlete; a change of
            // athlete is cancelled independently by the presentation adapter.
            bool receiving=Context==ControlContext.Loose&&context==ControlContext.Attack;
            Context=context;
            if(!receiving)ClearAction();
            if(ActionAt(context,3)!=MobileAction.Sprint)SprintId=-1;
            if(context==ControlContext.Disabled)Clear();
        }
        public void Down(int id,Vec2 at,double now)
        {
            if(Context==ControlContext.Disabled||id<0||id==StickId||id==ActionId||id==SprintId)return;
            if(StickId<0&&at.X<.43&&at.Y<.55)
            {StickId=id;Origin=at;Direction=new Vec2();return;}
            if(ActionAt(Context,3)==MobileAction.Sprint&&(at-Center(3)).Length<=ButtonRadius)
            {if(SprintId<0)SprintId=id;return;}
            if(ActionId>=0)return;
            for(int i=0;i<5;i++)
            {
                var action=ActionAt(Context,i);
                if(action!=MobileAction.None&&action!=MobileAction.Sprint&&(at-Center(i)).Length<=ButtonRadius)
                {ActionId=id;Held=action;started=now;return;}
            }
        }
        public void Move(int id,Vec2 at)
        {
            if(id==StickId)
            {
                var delta=at-Origin;double length=delta.Length;
                Direction=length<.018?new Vec2():delta.Normalized*PlayMath.Clamp((length-.018)/(StickRadius-.018),0,1);
            }
            if(id==SprintId&&(at-Center(3)).Length>ButtonRadius+.025)SprintId=-1;
        }
        private bool InHeld(Vec2 at,double margin)
        {
            for(int i=0;i<5;i++)if(ActionAt(Context,i)==Held&&(at-Center(i)).Length<=ButtonRadius+margin)return true;
            return false;
        }
        public MobileCommand Up(int id,Vec2 at,double now,bool cancelled)
        {
            if(id==StickId){StickId=-1;Direction=new Vec2();return default;}
            if(id==SprintId){SprintId=-1;return default;}
            if(id!=ActionId)return default;
            var action=Held;double power=.25+.75*Charge(now);Vec2 aim=Direction;
            bool valid=!cancelled&&action!=MobileAction.Sprint&&InHeld(at,.025);
            ClearAction();return valid?new MobileCommand(action,aim,power):default;
        }
        public void CancelAction()=>ClearAction();
        private void ClearAction(){ActionId=-1;Held=MobileAction.None;started=0;}
        public void Clear(){StickId=-1;SprintId=-1;Origin=new Vec2();Direction=new Vec2();ClearAction();}
    }
}
