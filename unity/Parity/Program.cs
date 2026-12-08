using System;
using System.IO;
using System.Text.Json;
using Quadra90.Core;
static class Program
{
    static double N(JsonElement j,int i)=>j[i].GetDouble();
    static BallState State(JsonElement j)=>new BallState(new Vec2(N(j,0),N(j,1)),new Vec2(N(j,2),N(j,3)),N(j,4),N(j,5),N(j,6));
    static void Main(string[] args)
    {
        if(args.Length!=1)throw new ArgumentException("oracle file required");
        using var d=JsonDocument.Parse(File.ReadAllText(args[0]));
        double maxPosition=0,maxVelocity=0,maxScalar=0,maxContact=0,maxTactic=0;
        int ticks=0,contacts=0,tactics=0;
        foreach(var c in d.RootElement.GetProperty("cases").EnumerateArray())
        {
            var state=State(c.GetProperty("initial"));
            foreach(var sample in c.GetProperty("samples").EnumerateArray())
            {
                state=Flight.Advance(state);var expected=State(sample);
                maxPosition=Math.Max(maxPosition,(state.Position-expected.Position).Length);
                maxVelocity=Math.Max(maxVelocity,(state.Velocity-expected.Velocity).Length);
                maxScalar=Math.Max(maxScalar,Math.Max(Math.Abs(state.Height-expected.Height),Math.Max(Math.Abs(state.Vertical-expected.Vertical),Math.Abs(state.Spin-expected.Spin))));
                ticks++;
            }
        }
        foreach(var c in d.RootElement.GetProperty("contacts").EnumerateArray())
        {
            var a=c.GetProperty("inputs");double expected=c.GetProperty("expected").GetDouble();
            double actual=Flight.Contact(new Vec2(N(a,0),N(a,1)),new Vec2(N(a,2),N(a,3)),N(a,4),N(a,5),new Vec2(N(a,6),N(a,7)),N(a,8),N(a,9));
            if(double.IsPositiveInfinity(actual)!=(expected<0))throw new Exception("contact classification mismatch");
            if(expected>=0)maxContact=Math.Max(maxContact,Math.Abs(actual-expected));
            contacts++;
        }
        foreach(var c in d.RootElement.GetProperty("tactics").EnumerateArray())
        {
            var v=c.GetProperty("velocity");var run=c.GetProperty("run");var touch=c.GetProperty("touch");
            double arrival=PlayMath.Arrival(new Vec2(0,0),new Vec2(N(v,0),N(v,1)),new Vec2(8,1),1,.8,.2,c.GetProperty("now").GetDouble());
            var actual=PlayMath.FirstTouch(new Vec2(12,-2),new Vec2(N(run,0),N(run,1)),new Vec2(0,-1),c.GetProperty("pressure").GetDouble());
            double lift=PlayMath.ShotLift(15,tactics+10,1.2);
            maxTactic=Math.Max(maxTactic,Math.Max(Math.Abs(arrival-c.GetProperty("arrival").GetDouble()),Math.Max((actual-new Vec2(N(touch,0),N(touch,1))).Length,Math.Abs(lift-c.GetProperty("lift").GetDouble()))));
            tactics++;
        }
        Console.WriteLine($"PARITY_RESULT ticks={ticks} contacts={contacts} tactics={tactics} max_position_m={maxPosition:R} max_velocity_mps={maxVelocity:R} max_scalar={maxScalar:R} max_contact_fraction={maxContact:R} max_tactic={maxTactic:R}");
        if(ticks!=7200||contacts!=60||tactics!=20||maxPosition>.003||maxVelocity>.003||maxScalar>.003||maxContact>.0001||maxTactic>.0001)throw new Exception("Parity gate failed");
        Console.WriteLine("UNITY_CORE_PARITY_PASS");
    }
}
