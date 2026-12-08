using System;
using Quadra90.Core;
static class StadiumChecks
{
    public static void Run()
    {
        var a=new StadiumLayout();var b=new StadiumLayout();
        if(a.Rows.Count!=48||a.Seats.Count!=b.Seats.Count||a.Seats.Count<2500)throw new Exception("stadium population");
        int[,] sectionSeats=new int[2,3],sectionColors=new int[2,3];
        for(int i=0;i<a.Seats.Count;i++)
        {
            var s=a.Seats[i];var p=s.Position;
            if(p.X!=b.Seats[i].Position.X||p.Z!=b.Seats[i].Position.Z||s.Rank!=b.Seats[i].Rank||s.Palette!=b.Seats[i].Palette)throw new Exception("stadium determinism");
            if(Math.Abs(p.X)<57&&Math.Abs(p.Z)<39)throw new Exception("spectator on pitch");
            if(s.Palette<0||s.Palette>=5||s.Rank<0||s.Rank>=100||p.Y<0)throw new Exception("invalid seat");
            if(Math.Abs(p.X)>57&&Math.Abs(p.Z)<15)
            {
                int section=p.X<0?0:1;
                for(int tier=0;tier<3;tier++)if(StadiumLayout.Visible(s,tier))
                {
                    sectionSeats[section,tier]++;
                    if(s.Palette==section)sectionColors[section,tier]++;
                }
            }
        }
        for(int section=0;section<2;section++)
            for(int tier=0;tier<3;tier++)
                if(sectionSeats[section,tier]<50||sectionColors[section,tier]<sectionSeats[section,tier]*.60)
                    throw new Exception("supporter colors lost in quality tier "+tier);
        int lo=a.Population(0),mid=a.Population(1),hi=a.Population(2);
        if(!(lo<mid&&mid<hi&&hi==a.Seats.Count&&lo>hi*.30&&lo<hi*.46))throw new Exception("population tiers");
        Console.WriteLine($"STADIUM_U07A_PASS rows={a.Rows.Count} spectators_low={lo} spectators_mid={mid} spectators_high={hi}");
    }
}
