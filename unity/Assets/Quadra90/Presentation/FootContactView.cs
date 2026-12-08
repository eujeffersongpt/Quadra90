using Quadra90.Core;
using UnityEngine;

namespace Quadra90.Presentation
{
    // Experimental rig binding; the actual imported bone transforms and
    // skinned shoe surface must be visually verified before enabling.
    public sealed class FootContactView
    {
        private Transform hip,knee,ankle,toe;
        public bool Bound=>hip!=null&&knee!=null&&ankle!=null&&toe!=null;
        public float LastBefore{get;private set;}=-1;
        public float LastAfter{get;private set;}=-1;
        public bool Bind(Transform root)
        {
            hip=knee=ankle=toe=null;
            foreach(var b in root.GetComponentsInChildren<Transform>(true))
            {
                if(b.name=="upperleg01.R")hip=b;
                else if(b.name=="lowerleg01.R")knee=b;
                else if(b.name=="foot.R")ankle=b;
                else if(b.name=="toe1-1.R")toe=b;
            }
            return Bound&&knee.IsChildOf(hip)&&ankle.IsChildOf(knee)&&toe.IsChildOf(ankle);
        }
        private static Vec3 V(Vector3 p)=>new Vec3(p.x,p.y,p.z);
        private static Vector3 V(Vec3 p)=>new Vector3((float)p.X,(float)p.Y,(float)p.Z);
        public bool Correct(Vector3 ball,double weight)
        {
            LastBefore=LastAfter=-1;
            if(!Bound)return false;
            var r=FootContact.Solve(V(hip.position),V(knee.position),V(ankle.position),V(toe.position),V(ball),weight);
            LastBefore=LastAfter=(float)r.Before;
            if(!r.Applied)return false;
            Quaternion h0=hip.localRotation,k0=knee.localRotation,a0=ankle.localRotation,foot=ankle.rotation;
            hip.rotation=Quaternion.FromToRotation(knee.position-hip.position,V(r.Knee)-hip.position)*hip.rotation;
            knee.rotation=Quaternion.FromToRotation(ankle.position-knee.position,V(r.Ankle)-knee.position)*knee.rotation;
            ankle.rotation=foot;
            float residual=(float)FootContact.Error(V(toe.position),V(ball),Flight.Radius);
            if(!float.IsNaN(residual)&&!float.IsInfinity(residual)&&residual+.0001f<LastBefore){LastAfter=residual;return true;}
            hip.localRotation=h0;knee.localRotation=k0;ankle.localRotation=a0;
            return false;
        }
    }
}
