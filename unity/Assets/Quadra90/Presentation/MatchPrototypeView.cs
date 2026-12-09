using System;
using Quadra90.Core;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Quadra90.Presentation
{
    // Diagnostic scene only. Replace capsules with licensed skinned athletes
    // in U0.5; no physics colliders or rigid bodies control the match.
    [DisallowMultipleComponent]
    public sealed class MatchPrototypeView : MonoBehaviour
    {
        [SerializeField] private BroadcastCameraView broadcast;
        [SerializeField] private GameObject athletePrefab;
        [SerializeField] private GameObject[] athleteLods;
        private Mesh[][] lodMeshes;
        private readonly QualityGovernor governor=new QualityGovernor();
        private Camera renderCamera;
        private double lodClock;
        public bool HasAnatomicalAssets=>athletePrefab!=null&&athleteClips!=null&&athleteClips.Length==9;
        public bool HasLodImports=>athleteLods!=null&&athleteLods.Length==2&&athleteLods[0]!=null&&athleteLods[1]!=null;
        public void ConfigureLods(GameObject[] lods){athleteLods=lods;}
        [SerializeField] private Material standMaterial;
        [SerializeField] private Material[] crowdMaterials;
        private StadiumView stadium;
        private MatchAudioView audioView;
        public bool AudioReady=>audioView!=null&&audioView.Ready;
        public int AudioEventsPlayed=>audioView==null?0:audioView.Played;
        public void ConfigureStadium(Material concrete,Material[] crowd){standMaterial=concrete;crowdMaterials=crowd;}
        [SerializeField] private AnimationClip[] athleteClips;
        private readonly AthleteMotionView[] motion=new AthleteMotionView[22];
        public void ConfigureAthletes(GameObject prefab,AnimationClip[] clips){athletePrefab=prefab;athleteClips=clips;}
        [SerializeField] private Material grassA,grassB,line,home,away,keeperHome,keeperAway,ballMaterial,selection;
        [SerializeField] private Material[] kitShorts,kitSocks;
        public bool HasKitMaterials=>kitShorts!=null&&kitSocks!=null&&kitShorts.Length==4&&kitSocks.Length==4;
        public void ConfigureKits(Material[] shorts,Material[] socks){kitShorts=shorts;kitSocks=socks;}
        private const string DifficultyPreference="Q90.Offline.Difficulty";
        private Match match=new Match();
        public bool StartRematch(OpponentDifficulty difficulty)
        {
            if(!ready||Frozen||!match.TryStartRematch(difficulty))return false;
            ResetIntent();
            Render(1);broadcast.Bind(match);
            PlayerPrefs.SetInt(DifficultyPreference,(int)difficulty);
            PlayerPrefs.Save();
            return true;
        }
        private readonly MatchClock clock=new MatchClock();
        private readonly MatchFrames frames=new MatchFrames();
        private readonly Transform[] athletes=new Transform[22];
        private Transform ball,marker;
        private Mesh markerMesh;
        private Vec2 input;
        private bool sprint,paused,suspended,ready;
        private bool Frozen=>paused||suspended;
        private int pendingSwitch=-1;
        private string pendingAction="";
        private int pendingAthlete=-1;
        private Vec2 pendingAim;
        private double pendingPower;
        public Match Model=>match;
        public bool Ready=>ready;
        public void Configure(BroadcastCameraView cam,Material[] materials)
        {
            if(materials==null||materials.Length!=9)throw new ArgumentException("Nine shared materials required");
            broadcast=cam;grassA=materials[0];grassB=materials[1];line=materials[2];home=materials[3];away=materials[4];
            keeperHome=materials[5];keeperAway=materials[6];ballMaterial=materials[7];selection=materials[8];
        }
        private void Awake()
        {
            if(!(GraphicsSettings.currentRenderPipeline is UniversalRenderPipelineAsset))
            {Debug.LogError("Q90_URP_REQUIRED");enabled=false;return;}
            if(broadcast==null||grassA==null||grassB==null||line==null||home==null||away==null||keeperHome==null||keeperAway==null||ballMaterial==null||selection==null)
            {Debug.LogError("Q90_SCENE_UNCONFIGURED");enabled=false;return;}
            Application.targetFrameRate=60;
            match=new Match(difficulty:Match.ReadDifficulty(PlayerPrefs.GetInt(DifficultyPreference,(int)OpponentDifficulty.Standard)));
            renderCamera=broadcast.GetComponent<Camera>();
            if(HasLodImports)lodMeshes=SharedLodMeshes.Validate(athletePrefab,athleteLods);
            BuildPitch();
            audioView=gameObject.AddComponent<MatchAudioView>();audioView.Build();
            if(standMaterial!=null&&crowdMaterials!=null&&crowdMaterials.Length==5){stadium=gameObject.AddComponent<StadiumView>();stadium.Build(standMaterial,crowdMaterials);}
            for(int i=0;i<22;i++)
            {
                var p=match.Players[i];
                var root=new GameObject("Athlete_"+i.ToString("00")).transform;root.SetParent(transform,false);
                athletes[i]=root;
                Material kit=p.Keeper?(p.Team==0?keeperHome:keeperAway):(p.Team==0?home:away);
                if(athletePrefab!=null)
                {
                    int index=KitPalette.Index(p.Team,p.Keeper);
                    motion[i]=root.gameObject.AddComponent<AthleteMotionView>();
                    motion[i].Bind(athletePrefab,athleteClips,kit,lodMeshes,HasKitMaterials?kitShorts[index]:null,HasKitMaterials?kitSocks[index]:null);
                }
                else Primitive(PrimitiveType.Capsule,"Temporary_capsule",root,new Vector3(0,.89f,0),new Vector3(.45f,.89f,.45f),kit);
            }
            ball=Primitive(PrimitiveType.Sphere,"Ball",transform,Vector3.zero,Vector3.one*(float)(Flight.Radius*2),ballMaterial);
            marker=BuildControlMarker();
            frames.Reset(match);Render(1);broadcast.Bind(match);
            ApplyQuality();
            ready=true;
            Debug.Log("Q90_URP_PROTOTYPE_READY athletes=22");
        }
        private Transform BuildControlMarker()
        {
            // Open center: keep both boots and the ball visible at ground level.
            // One fixed mesh, no collider, no per-frame allocations.
            const int segments=32;
            const float outer=.55f,inner=.41f;
            var vertices=new Vector3[segments*2];
            var normals=new Vector3[vertices.Length];
            var triangles=new int[segments*6];
            for(int i=0;i<segments;i++)
            {
                float angle=i*(2*Mathf.PI/segments);
                var radial=new Vector3(Mathf.Cos(angle),0,Mathf.Sin(angle));
                int outerIndex=i*2,innerIndex=outerIndex+1,next=((i+1)%segments)*2,t=i*6;
                vertices[outerIndex]=radial*outer;vertices[innerIndex]=radial*inner;
                normals[outerIndex]=Vector3.up;normals[innerIndex]=Vector3.up;
                triangles[t]=outerIndex;triangles[t+1]=innerIndex;triangles[t+2]=next;
                triangles[t+3]=next;triangles[t+4]=innerIndex;triangles[t+5]=next+1;
            }
            markerMesh=new Mesh{name="Quadra 90 control ring",vertices=vertices,normals=normals,triangles=triangles};
            markerMesh.RecalculateBounds();
            markerMesh.UploadMeshData(true);
            var go=new GameObject("Controlled athlete",typeof(MeshFilter),typeof(MeshRenderer));
            go.transform.SetParent(transform,false);
            go.GetComponent<MeshFilter>().sharedMesh=markerMesh;
            var renderer=go.GetComponent<MeshRenderer>();
            renderer.sharedMaterial=selection;
            renderer.shadowCastingMode=ShadowCastingMode.Off;
            renderer.receiveShadows=false;
            return go.transform;
        }
        private void OnDestroy(){if(markerMesh!=null)Destroy(markerMesh);}
        private Transform Primitive(PrimitiveType kind,string label,Transform parent,Vector3 at,Vector3 scale,Material material)
        {
            GameObject go=GameObject.CreatePrimitive(kind);
            go.name=label;go.transform.SetParent(parent,false);go.transform.localPosition=at;go.transform.localScale=scale;
            // CreatePrimitive uses native collider types that IL2CPP can strip without concrete references.
            Collider collider=kind switch {
                PrimitiveType.Cube=>go.GetComponent<BoxCollider>(),
                PrimitiveType.Sphere=>go.GetComponent<SphereCollider>(),
                PrimitiveType.Capsule or PrimitiveType.Cylinder=>go.GetComponent<CapsuleCollider>(),
                _=>go.GetComponent<Collider>()
            };
            if(collider!=null){collider.enabled=false;Destroy(collider);}
            go.GetComponent<Renderer>().sharedMaterial=material;
            return go.transform;
        }
        private void Box(string name,Vector3 pos,Vector3 size,Material material)=>Primitive(PrimitiveType.Cube,name,transform,pos,size,material);
        private void BuildPitch()
        {
            for(int i=0;i<14;i++)Box("Turf stripe "+i,new Vector3(-48.75f+i*7.5f,-.06f,0),new Vector3(7.5f,.12f,68f),i%2==0?grassA:grassB);
            Box("Runoff",new Vector3(0,-.14f,0),new Vector3(116,.12f,78),grassA);
            void Mark(float x,float z,float w,float h)=>Box("Mark",new Vector3(x,.013f,z),new Vector3(w,.018f,h),line);
            Mark(0,34,105,.12f);Mark(0,-34,105,.12f);Mark(52.5f,0,.12f,68);Mark(-52.5f,0,.12f,68);Mark(0,0,.12f,68);
            for(int s=-1;s<=1;s+=2)
            {
                Mark(s*36,0,.12f,40.32f);Mark(s*44.25f,20.16f,16.5f,.12f);Mark(s*44.25f,-20.16f,16.5f,.12f);
                Mark(s*47,0,.12f,18.32f);Mark(s*49.75f,9.16f,5.5f,.12f);Mark(s*49.75f,-9.16f,5.5f,.12f);
                Mark(s*41.5f,0,.16f,.16f);
                Box("Goal post",new Vector3(s*52.5f,1.22f,3.66f),new Vector3(.12f,2.44f,.12f),line);
                Box("Goal post",new Vector3(s*52.5f,1.22f,-3.66f),new Vector3(.12f,2.44f,.12f),line);
                Box("Crossbar",new Vector3(s*52.5f,2.44f,0),new Vector3(.12f,.12f,7.32f),line);
            }
            Mark(0,0,.16f,.16f);
            for(int i=0;i<48;i++)
            {
                float a=i*Mathf.PI*2/48;
                var seg=Primitive(PrimitiveType.Cube,"Centre circle",transform,new Vector3(9.15f*Mathf.Cos(a),.013f,9.15f*Mathf.Sin(a)),new Vector3(.12f,.018f,1.21f),line);
                seg.localRotation=Quaternion.Euler(0,-a*Mathf.Rad2Deg,0);
            }
        }
        // Input layer supplies screen vectors in Unity convention (up positive).
        public void SetIntent(Vector2 screen,bool running){if(ready&&!Frozen){input=broadcast.ControlDirection(Vector2.ClampMagnitude(screen,1));sprint=running;}}
        public bool QueueAction(string action,Vector2 screen,double power)
        {
            if(!ready||Frozen||pendingAction.Length!=0)return false;
            if(action!="pass"&&action!="through"&&action!="loft"&&action!="shoot"&&action!="tackle"&&action!="slide")return false;
            pendingAction=action;pendingAthlete=match.User;pendingAim=broadcast.ControlDirection(Vector2.ClampMagnitude(screen,1));pendingPower=PlayMath.Clamp(power,0,1);return true;
        }
        public void QueueSwitch(int id){if(ready&&!Frozen&&id>=0&&id<11)pendingSwitch=id;}
        private void ResetIntent(){if(audioView!=null)audioView.Sync(match,true);input=new Vec2();sprint=false;pendingAction="";pendingSwitch=-1;match.Buffer.Clear();clock.Reset();frames.Reset(match);governor.ResetWindow();}
        public void Pause(bool value){paused=value;ResetIntent();}
        private void OnApplicationPause(bool value){suspended=value;ResetIntent();}
        private void Update()
        {
            if(!ready||Frozen)return;
            clock.Advance(Time.unscaledDeltaTime,Step);
            Render(clock.Alpha);
            if(audioView!=null)audioView.Sync(match,false);
            UpdateBudget(Time.unscaledDeltaTime);
            for(int i=0;i<22;i++)if(motion[i]!=null)motion[i].Sync(match.Players[i],match,Time.unscaledDeltaTime);
        }
        private void ApplyQuality()
        {
            if(stadium!=null)stadium.SetQuality(governor.Tier);
            Debug.Log("Q90_QUALITY_TIER "+governor.Tier);
        }
        private void UpdateBudget(float dt)
        {
            if(governor.Sample(dt))ApplyQuality();
            lodClock+=dt;if(lodClock<.12||renderCamera==null)return;lodClock=0;
            for(int i=0;i<22;i++)
            {
                if(motion[i]==null||!motion[i].HasSharedLod)continue;
                float depth=renderCamera.WorldToViewportPoint(athletes[i].position+Vector3.up*.89f).z;
                double size=depth>0?RenderBudget.ProjectedHeight(depth,renderCamera.fieldOfView):0;
                motion[i].SetLod(RenderBudget.Lod(motion[i].Lod,size,governor.Tier,i==match.User));
            }
        }
        private void Step()
        {
            if(pendingSwitch>=0){match.Switch(pendingSwitch);pendingSwitch=-1;}
            if(pendingAction.Length!=0)
            {
                if(pendingAthlete==match.User)
                {
                    if(pendingAction=="tackle"||pendingAction=="slide")match.Tackle(match.User,pendingAction=="slide");
                    else match.Stage(pendingAction,pendingAim,pendingPower);
                }
                pendingAction="";
            }
            MatchPhase before=match.Phase;
            match.Tick(input,sprint);
            frames.Capture(match,before!=match.Phase);
        }
        private static Vector3 Ground(Vec2 p)=>new Vector3((float)p.X,0,-(float)p.Y);
        private void Render(double alpha)
        {
            for(int i=0;i<22;i++)
            {
                athletes[i].localPosition=Ground(frames.Position(i,alpha));
                Vector3 facing=Ground(frames.Facing(i,alpha));
                if(facing.sqrMagnitude>.001f)athletes[i].localRotation=Quaternion.LookRotation(facing,Vector3.up);
            }
            ball.localPosition=BroadcastCameraView.World(frames.Ball(alpha));
            marker.localPosition=Ground(frames.Position(match.User,alpha))+new Vector3(0,.025f,0);
        }
    }
}
