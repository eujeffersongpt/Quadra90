using System;
using Quadra90.Core;
static class StadiumChecks
{
    public static void Run()
    {
        var a=new StadiumLayout();var b=new StadiumLayout();
        if(a.Rows.Count!=48||a.Seats.Count!=b.Seats.Count||a.Seats.Count<2500)throw new Exception("stadium population");
        for(int i=0;i<a.Seats.Count;i++)
        {
            var s=a.Seats[i];var p=s.Position;
            if(p.X!=b.Seats[i].Position.X||p.Z!=b.Seats[i].Position.Z||s.Rank!=b.Seats[i].Rank)throw new Exception("stadium determinism");
            if(Math.Abs(p.X)<57&&Math.Abs(p.Z)<39)throw new Exception("spectator on pitch");
            if(s.Palette<0||s.Palette>=5||s.Rank<0||s.Rank>=100||p.Y<0)throw new Exception("invalid seat");
        }
        int lo=a.Population(0),mid=a.Population(1),hi=a.Population(2);
        if(!(lo<mid&&mid<hi&&hi==a.Seats.Count&&lo>hi*.30&&lo<hi*.46))throw new Exception("population tiers");
        Console.WriteLine($"STADIUM_U07A_PASS rows={a.Rows.Count} spectators_low={lo} spectators_mid={mid} spectators_high={hi}");
    }
}
