using System;
using Quadra90.Core;
static class TouchChecks
{
    static int cases;
    static void Check(bool ok,string label){cases++;if(!ok)throw new Exception("TOUCH "+label);}
    public static void Run()
    {
        cases=0;
        foreach(double aspect in new[]{1.6,16.0/9,2.2})
        {
            var t=new TouchControls();t.Layout(aspect);t.SetContext(ControlContext.Attack);
            t.Down(1,new Vec2(.2,.2),0);t.Move(1,new Vec2(.31,.2));
            Check(t.StickId==1&&t.Direction.X>.99,"stick");
            t.Down(2,t.Center(1),.1);Check(t.Held==MobileAction.Shoot,"concurrent shot");
            var command=t.Up(2,t.Center(1),.8,false);
            Check(command.Action==MobileAction.Shoot&&command.Power>.99&&command.Aim.X>.99,"charged shot");
            Check(t.StickId==1&&t.Direction.X>.99,"stick survives");
            t.Down(3,t.Center(0),1);t.SetContext(ControlContext.Defend);
            Check(t.Up(3,t.Center(0),1.2,false).Action==MobileAction.None,"context change cancels");
            t.Down(4,t.Center(0),2);Check(t.Up(4,t.Center(0),2.1,false).Action==MobileAction.Tackle,"defense command");
            t.Down(5,t.Center(3),3);Check(t.Sprint,"held sprint");
            t.Move(5,new Vec2(.5,.8));Check(!t.Sprint,"sprint cancellation");
            t.Down(6,t.Center(1),4);Check(t.Up(6,t.Center(1),4.2,true).Action==MobileAction.None,"OS cancel");
            t.Down(7,t.Center(1),5);Check(t.Up(7,new Vec2(.5,.9),5.5,false).Action==MobileAction.None,"outside release");
            t.SetContext(ControlContext.Penalty);
            t.Down(8,t.Center(0),6);Check(t.Held==MobileAction.None,"penalty context");
            t.Down(8,t.Center(1),6);Check(t.Held==MobileAction.Shoot,"penalty shot");
            t.SetContext(ControlContext.Disabled);Check(t.StickId==-1&&t.ActionId==-1&&t.Direction.Length==0,"pause clear");
        }
        Console.WriteLine($"TOUCH_U06A_PASS cases={cases} aspects=3");
    }
}
