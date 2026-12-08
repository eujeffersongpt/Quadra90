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
            t.SetContext(ControlContext.Disabled);Check(t.StickId==-1&&t.ActionId==-1&&t.SprintId==-1&&t.Direction.Length==0,"pause clear");
            t.SetContext(ControlContext.Attack);
            t.Down(11,new Vec2(.2,.2),10);t.Move(11,new Vec2(.31,.2));
            t.Down(12,t.Center(3),10.1);t.Down(13,t.Center(1),10.2);
            Check(t.StickId==11&&t.SprintId==12&&t.ActionId==13&&t.Sprint,"three independent fingers");
            Check(t.Up(13,t.Center(1),10.9,false).Action==MobileAction.Shoot&&t.Sprint&&t.Direction.X>.99,"shoot without interrupting sprint");
            t.Down(14,t.Center(0),11);
            Check(t.Up(12,t.Center(3),11.1,false).Action==MobileAction.None&&!t.Sprint&&t.Held==MobileAction.Pass,"release sprint preserves action");
            t.Down(15,t.Center(3),11.2);t.SetContext(ControlContext.Defend);
            Check(t.Sprint&&t.ActionId==-1&&t.Up(14,t.Center(0),11.4,false).Action==MobileAction.None,"possession change retains sprint only");
            t.Down(16,t.Center(0),12);
            Check(t.Up(16,t.Center(0),12.1,false).Action==MobileAction.Tackle&&t.Sprint,"tackle while sprinting");
            t.SetContext(ControlContext.Restart);
            Check(!t.Sprint&&t.ActionId==-1,"restart cancels sprint");
            t.SetContext(ControlContext.Attack);t.Down(17,t.Center(3),13);t.Down(18,t.Center(1),13);
            t.Clear();Check(t.SprintId==-1&&t.StickId==-1&&t.ActionId==-1,"all three cleared");
            t.Down(21,t.Center(1),14);t.Down(22,t.Center(3),14.1);
            Check(t.Sprint&&t.Held==MobileAction.Shoot,"sprint starts during shot charge");
            t.Up(22,t.Center(3),14.3,true);
            Check(!t.Sprint&&t.Held==MobileAction.Shoot,"OS sprint cancellation independent");
        }
        Console.WriteLine($"TOUCH_U06A_PASS cases={cases} aspects=3");
    }
}
