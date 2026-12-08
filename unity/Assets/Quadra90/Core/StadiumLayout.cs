using System;
using System.Collections.Generic;
namespace Quadra90.Core
{
    public readonly struct StandRow
    {
        public readonly int Side,Row;
        public readonly Vec3 Center,Size;
        public StandRow(int side,int row,Vec3 center,Vec3 size){Side=side;Row=row;Center=center;Size=size;}
    }
    public readonly struct Seat
    {
        public readonly Vec3 Position;
        public readonly int Palette,Rank;
        public Seat(Vec3 p,int palette,int rank){Position=p;Palette=palette;Rank=rank;}
    }
    // Original fictional bowl; keep goal runoff and touchline space clear.
    // Deterministic seating ranks ensure lower quality removes a distributed subset.
    public sealed class StadiumLayout
    {
        public readonly List<StandRow> Rows=new List<StandRow>();
        public readonly List<Seat> Seats=new List<Seat>();
        public const int RowCount=12;
        public StadiumLayout()
        {
            for(int side=0;side<4;side++)
            {
                bool end=side>=2;double sign=side%2==0?1:-1;
                int seats=end?76:104;double length=seats*.96;
                for(int row=0;row<RowCount;row++)
                {
                    double outward=(end?59.2:40.8)+row*.88;
                    double elevation=.28+row*.46;
                    Vec3 pos=end?new Vec3(sign*outward,elevation,0):new Vec3(0,elevation,sign*outward);
                    Vec3 size=end?new Vec3(.89,.58,length):new Vec3(length,.58,.89);
                    Rows.Add(new StandRow(side,row,pos,size));
                    for(int i=0;i<seats;i++)
                    {
                        if(i%19<2||i==seats-1)continue;
                        uint h=Hash((uint)(side*100000+row*1000+i));
                        if(h%100<9)continue;
                        double longitudinal=(i-(seats-1)*.5)*.96+(h%17-8.0)*.004;
                        double y=elevation+.31;
                        Vec3 at=end?new Vec3(sign*outward,y,longitudinal):new Vec3(longitudinal,y,sign*outward);
                        int palette=(int)((h>>8)%5);
                        // Put each side's main supporting section behind its goal.
                        // All attendance and quality ranks stay unchanged.
                        if(end&&Math.Abs(longitudinal)<17&&((h>>24)%100)<71)
                            palette=side==3?0:1;
                        Seats.Add(new Seat(at,palette,(int)((h>>16)%100)));
                    }
                }
            }
        }
        private static uint Hash(uint x)
        {
            unchecked{x^=x>>16;x*=0x7feb352d;x^=x>>15;x*=0x846ca68b;x^=x>>16;return x;}
        }
        public static bool Visible(Seat seat,int tier)=>seat.Rank<(tier<=0?38:tier==1?68:100);
        public int Population(int tier){int n=0;foreach(Seat s in Seats)if(Visible(s,tier))n++;return n;}
    }
}
