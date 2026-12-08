using Quadra90.Core;
using UnityEngine;

namespace Quadra90.Presentation
{
    // Unity uses a reflected Z axis to preserve Godot screen-right orientation.
    // This adapter is pending actual Unity editor compilation and rendering tests.
    [DisallowMultipleComponent]
    [RequireComponent(typeof(Camera))]
    public sealed class BroadcastCameraView : MonoBehaviour
    {
        private readonly BroadcastCamera model=new BroadcastCamera();
        private Camera target;
        private Match match;
        public bool PlayerOffscreen=>model.PlayerOffscreen;
        public static Vector3 World(Vec3 p)=>new Vector3((float)p.X,(float)p.Y,-(float)p.Z);
        public void Bind(Match source){match=source;target=GetComponent<Camera>();Render(0);}
        public Vec2 ControlDirection(Vector2 screen)=>BroadcastCamera.ScreenDirection(new Vec2(screen.x,-screen.y),model.Yaw);
        public void Render(float dt)
        {
            if(match==null)return;
            if(target==null)target=GetComponent<Camera>();
            model.Update(match.Players[match.User].Position,match.Ball,match.Phase,dt,target.aspect);
            target.orthographic=false;target.fieldOfView=(float)BroadcastCamera.Fov;
            transform.position=World(model.Position);
            transform.LookAt(World(model.Follow),Vector3.up);
        }
        private void LateUpdate()=>Render(Time.deltaTime);
    }
}
