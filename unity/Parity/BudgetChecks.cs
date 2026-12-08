using System;
using Quadra90.Core;
static class BudgetChecks
{
    static int cases;
    static void Check(bool ok,string why){cases++;if(!ok)throw new Exception("BUDGET "+why);}
    public static void Run()
    {
        cases=0;
        Check(RenderBudget.Lod(0,.01,2,false)==2,"distant");
        Check(RenderBudget.Lod(2,.4,2,false)==0,"close");
        Check(RenderBudget.Lod(0,.12,2,false)==0,"near hysteresis");
        Check(RenderBudget.Lod(1,.12,2,false)==1,"near hysteresis from medium");
        Check(RenderBudget.Lod(2,.01,2,true)==0,"selected high");
        Check(RenderBudget.Lod(2,.01,0,true)==1,"selected low");
        Check(RenderBudget.ProjectedHeight(20,42)>RenderBudget.ProjectedHeight(40,42),"projected size");
        var q=new QualityGovernor();q.Set(2,true);
        for(int i=0;i<180;i++)q.Sample(1.0/30);
        Check(q.Tier==0,"downshift on sustained load");
        q.Set(0,true);
        for(int i=0;i<360;i++)q.Sample(1.0/60);
        Check(q.Tier==0,"no premature upgrade");
        for(int i=0;i<180;i++)q.Sample(1.0/60);
        Check(q.Tier==1,"upgrade after sustained recovery");
        q.Set(2,false);
        for(int i=0;i<300;i++)q.Sample(1.0/20);
        Check(q.Tier==2,"manual override");
        q.Set(1,true);q.Sample(10);
        Check(q.Tier==1,"resume stall ignored");
        Console.WriteLine($"BUDGET_U08A_PASS cases={cases}");
    }
}
