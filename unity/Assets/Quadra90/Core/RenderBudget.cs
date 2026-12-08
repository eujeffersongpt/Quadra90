using System;
namespace Quadra90.Core
{
    public static class RenderBudget
    {
        // Screen-height fraction; hysteresis prevents repeated mesh swaps.
        public static int Lod(int previous,double height,int tier,bool controlled)
        {
            tier=Math.Max(0,Math.Min(2,tier));
            previous=Math.Max(0,Math.Min(2,previous));
            double near=tier==2?.125:tier==1?.17:.23;
            double far=tier==2?.055:tier==1?.08:.105;
            int result=previous;
            if(previous==0&&height<near*.86)result=height<far*.86?2:1;
            else if(previous==1){if(height>near*1.14)result=0;else if(height<far*.86)result=2;}
            else if(previous==2&&height>far*1.14)result=height>near*1.14?0:1;
            // The selected athlete is always at least medium detail.
            if(controlled)result=Math.Min(result,tier==2?0:1);
            return result;
        }
        public static double ProjectedHeight(double depth,double verticalFovDegrees)
        {
            if(depth<=.01)return 1;
            return 1.78/(2*depth*Math.Tan(verticalFovDegrees*Math.PI/360));
        }
    }
    public sealed class QualityGovernor
    {
        public int Tier{get;private set;}=1;
        public bool Automatic{get;private set;}=true;
        private double elapsed,sum,stable;
        private int samples, slowFrames;
        public void Set(int tier,bool automatic){Tier=Math.Max(0,Math.Min(2,tier));Automatic=automatic;ResetWindow();}
        public void ResetWindow(){elapsed=0;sum=0;samples=0;slowFrames=0;stable=0;}
        public bool Sample(double dt)
        {
            if(!Automatic||dt<=0||double.IsNaN(dt)||double.IsInfinity(dt))return false;
            // Ignore a background/resume stall; do not interpret as GPU budget.
            if(dt>.25){ResetWindow();return false;}
            elapsed+=dt;sum+=dt;samples++;
            if(dt>1.0/30)slowFrames++;
            if(elapsed<2)return false;
            double mean=sum/Math.Max(1,samples);
            double window=elapsed;
            // Repeated long frames can make controls feel uneven even at a good mean FPS.
            bool uneven=slowFrames*10>=samples;
            elapsed=0;sum=0;samples=0;slowFrames=0;
            if(mean>1.0/46||uneven){stable=0;if(Tier>0){Tier--;return true;}return false;}
            if(mean<1.0/57){stable+=window;if(stable>=8&&Tier<2){Tier++;stable=0;return true;}}
            else stable=0;
            return false;
        }
    }
}
