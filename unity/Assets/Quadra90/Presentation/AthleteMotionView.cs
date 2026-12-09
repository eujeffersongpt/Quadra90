using System;
using Quadra90.Core;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;

namespace Quadra90.Presentation
{
    // Imported, pre-retargeted clips share one skeleton. No donor rig or
    // per-frame import. Experimental animation controller; no contact IK yet.
    public sealed class AthleteMotionView : MonoBehaviour
    {
        public static readonly string[] Names={"idle","walk","jog","sprint","recover","kick_01","kick_02","kick_03","kick_05"};
        private PlayableGraph graph;
        private AnimationMixerPlayable mixer;
        private AnimationClipPlayable[] playables;
        private AnimationClip[] clips;
        private int active,previous,locomotion;
        private SkinnedMeshRenderer[] skins;
        private Mesh[][] lodMeshes;
        private int lod;
        public bool HasSharedLod=>lodMeshes!=null;
        public bool HasAnimationGraph=>graph.IsValid();
        public bool HasUniformZones{get;private set;}
        public int Lod=>lod;
        public void SetLod(int level)
        {
            if(lodMeshes==null)return;level=Mathf.Clamp(level,0,2);if(level==lod)return;
            for(int i=0;i<skins.Length;i++)skins[i].sharedMesh=lodMeshes[level][i];lod=level;
        }
        private float blend=1,filtered;
        private int kick=-1;
        private double kickAt=-1;
        private long observedShotSequence=-1;
        private bool anticipating;
        private readonly FootContactView contact=new FootContactView();
        private bool contactBound;
        [SerializeField] private bool experimentalFootContact=false;
        public bool FootContactBound=>contactBound;
        public void EnableExperimentalFootContact(bool enabled)=>experimentalFootContact=enabled&&contactBound;
        public void Bind(GameObject prefab,AnimationClip[] library,Material shirt,Mesh[][] sharedLods=null,Material shorts=null,Material socks=null)
        {
            if(prefab==null||library==null||library.Length!=Names.Length)throw new ArgumentException("Athlete library missing");
            clips=library;
            var visual=Instantiate(prefab,transform,false);
            visual.name="Anatomical athlete";
            contactBound=contact.Bind(visual.transform);
            // Orientation of imported mesh must be checked in Unity visually.
            foreach(var legacy in visual.GetComponentsInChildren<Animation>(true))legacy.enabled=false;
            foreach(var anim in visual.GetComponentsInChildren<Animator>(true))anim.enabled=false;
            var animRoot=visual.GetComponent<Animator>();if(animRoot==null)animRoot=visual.AddComponent<Animator>();
            animRoot.enabled=true;animRoot.applyRootMotion=false;animRoot.runtimeAnimatorController=null;animRoot.cullingMode=AnimatorCullingMode.AlwaysAnimate;
            var renderers=visual.GetComponentsInChildren<SkinnedMeshRenderer>(true);
            skins=renderers;lodMeshes=sharedLods;
            if(lodMeshes!=null&&lodMeshes[0].Length!=skins.Length)throw new InvalidOperationException("LOD binding mismatch");
            if(renderers.Length==0)throw new InvalidOperationException("Skinned mesh missing");
            int zones=0;
            foreach(var r in renderers)
            {
                var mats=r.sharedMaterials;
                for(int i=0;i<mats.Length;i++)
                {
                    if(mats[i]==null)continue;
                    switch(KitPalette.Zone(mats[i].name))
                    {
                        case KitZone.Shirt:if(shirt!=null){mats[i]=shirt;zones|=1;}break;
                        case KitZone.Shorts:if(shorts!=null){mats[i]=shorts;zones|=2;}break;
                        case KitZone.Socks:if(socks!=null){mats[i]=socks;zones|=4;}break;
                    }
                }
                r.sharedMaterials=mats;
            }
            HasUniformZones=zones==7;
            graph=PlayableGraph.Create("AthleteMotion");graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
            mixer=AnimationMixerPlayable.Create(graph,clips.Length);
            playables=new AnimationClipPlayable[clips.Length];
            for(int i=0;i<clips.Length;i++)
            {
                if(clips[i]==null||clips[i].legacy)throw new InvalidOperationException("Non-legacy clip required: "+Names[i]);
                playables[i]=AnimationClipPlayable.Create(graph,clips[i]);
                playables[i].SetSpeed(0);graph.Connect(playables[i],0,mixer,i);mixer.SetInputWeight(i,i==0?1:0);
            }
            var output=AnimationPlayableOutput.Create(graph,"Athlete",animRoot);output.SetSourcePlayable(mixer);graph.Play();
        }
        public void Sync(Athlete athlete,Match model,float dt)
        {
            if(!graph.IsValid())return;
            filtered=Mathf.Lerp(filtered,(float)athlete.Velocity.Length,1-Mathf.Exp(-Mathf.Max(0,dt)*12));
            locomotion=MotionTiming.LocomotionClip(filtered,locomotion);
            int next=locomotion;
            bool shooting=model.Buffer.Pending&&model.Buffer.Action=="shoot"&&model.Buffer.Athlete==athlete.Id&&model.Buffer.ContactAt>=0;
            double time=model.Time;
            MotionCue cue=athlete.Motion;
            bool confirmed=cue.Kind==MotionKind.Shoot&&cue.Active(time);
            if(confirmed)
            {
                if(observedShotSequence!=cue.Sequence)
                {
                    if(!anticipating)kick=MotionTiming.ShotClip(athlete.Id,cue.Sequence);
                    observedShotSequence=cue.Sequence;kickAt=cue.Contact;
                }
                anticipating=false;next=kick;
            }
            else if(shooting)
            {
                if(!anticipating){kick=MotionTiming.ShotClip(athlete.Id,model.TickNumber);kickAt=model.Buffer.ContactAt;}
                anticipating=true;next=kick;
            }
            else {anticipating=false;kick=-1;kickAt=-1;}
            if(next!=active)
            {
                double start=active>=1&&active<=3&&next>=1&&next<=3
                    ?MotionTiming.TransferGaitPhase(playables[active].GetTime(),clips[active].length,clips[next].length)
                    :0;
                previous=active;active=next;blend=0;playables[active].SetTime(start);
            }
            blend=Mathf.Min(1,blend+Mathf.Max(0,dt)*12);
            for(int i=0;i<clips.Length;i++)mixer.SetInputWeight(i,i==active?(previous==active?1:blend):i==previous?1-blend:0);
            if(active>=5)
            {
                // Candidate phase from Godot research; not a measured Unity contact.
                double windup=confirmed?cue.Contact-cue.Started:shooting?model.Buffer.ContactAt-model.Buffer.WindupStartedAt:.12;
                double t=MotionTiming.KickPhase(time,kickAt,clips[active].length,windup:windup);
                playables[active].SetTime(PlayMath.Clamp(t,0,clips[active].length));
            }
            else AdvanceGait(active,dt);
            if(blend<1&&previous!=active&&previous<=3)AdvanceGait(previous,dt);
            graph.Evaluate(0);
            if(experimentalFootContact&&confirmed&&time>=cue.Contact&&time-cue.Contact<=.085)
            {
                double weight=1-PlayMath.Smooth(.018,.085,time-cue.Contact);
                contact.Correct(BroadcastCameraView.World(cue.Point),weight);
            }
        }
        private void AdvanceGait(int clip,float dt)
        {
            double speed=clip==0?1:clip==1?Math.Max(.55,filtered/1.6):clip==2?Math.Max(.65,filtered/3.8):Math.Max(.65,filtered/6.7);
            playables[clip].SetTime((playables[clip].GetTime()+Math.Max(0,dt)*speed)%Math.Max(.01,clips[clip].length));
        }
        private void OnDestroy(){if(graph.IsValid())graph.Destroy();}
    }
}
