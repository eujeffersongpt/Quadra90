using System;
using System.Text.Json;
using Quadra90.Core;
static class CameraChecks
{
    static double N(JsonElement j,int i)=>j[i].GetDouble();
    public static void Run(JsonElement oracle)
    {
        int cases=0,frames=0,offscreen=0;
        double error=0;
        foreach(var c in oracle.EnumerateArray())
        {
            var a=c.GetProperty("inputs");
            double aspect=N(a,0),yaw=N(a,1),ux=N(a,2),bx=N(a,3),h=N(a,4);
            var focal=new Vec3((ux+bx)*.5,.5,1.5);
            double fit=BroadcastCamera.RotatedDistance(focal,new Vec2(ux,-12),new Vec2(bx,15),h,yaw,aspect);
            var dir=BroadcastCamera.ScreenDirection(new Vec2(.6,-.8),yaw);
            var expected=c.GetProperty("direction");
            error=Math.Max(error,Math.Abs(fit-c.GetProperty("fit").GetDouble()));
            error=Math.Max(error,(dir-new Vec2(N(expected,0),N(expected,1))).Length);
            error=Math.Max(error,Math.Abs(BroadcastCamera.TargetYaw(focal.X)-c.GetProperty("yaw").GetDouble()));
            cases++;
        }
        foreach(double aspect in new[]{1.6,16.0/9,2.2})
        {
            var cam=new BroadcastCamera();
            for(int i=0;i<720;i++)
            {
                var user=new Vec2(51*Math.Sin(i*.071),30*Math.Cos(i*.043));
                var ball=new BallState(new Vec2(51*Math.Sin(i*.047+2),30*Math.Cos(i*.051)),new Vec2(20*Math.Cos(i*.047+2),-12*Math.Sin(i*.051)),.13+4*Math.Abs(Math.Sin(i*.03)),0,0);
                cam.Update(user,ball,MatchPhase.Playing,Flight.Step,aspect);
                var projected=cam.Project(new Vec3(ball.Position.X,ball.Height,ball.Position.Y),aspect);
                if(Math.Abs(projected.X)>1||Math.Abs(projected.Y)>1||cam.Distance>38.00001||cam.Distance<25.99999)
                    throw new Exception("Camera ball framing gate");
                if(cam.PlayerOffscreen)offscreen++;
                frames++;
            }
        }
        if(cases!=225||frames!=2160||error>.0002||offscreen==0)throw new Exception("Camera parity gate");
        Console.WriteLine($"CAMERA_U04A_PASS static_cases={cases} frames={frames} max_static_error={error:R} offscreen_indications={offscreen}");
    }
}
