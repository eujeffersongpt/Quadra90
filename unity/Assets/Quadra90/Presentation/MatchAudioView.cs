using Quadra90.Core;
using UnityEngine;

namespace Quadra90.Presentation
{
    // One ambience channel and six reusable spatial effect voices.
    // Runtime-generated clips owned and destroyed by this component.
    public sealed class MatchAudioView : MonoBehaviour
    {
        private readonly AudioClip[] clips=new AudioClip[8];
        private readonly AudioSource[] voices=new AudioSource[6];
        private AudioSource ambience;
        private int nextVoice,generation=-1;
        private long cursor;
        private bool initialized;
        public bool Ready=>initialized;
        public int Played{get;private set;}
        public void Build()
        {
            if(initialized)return;
            for(int i=0;i<clips.Length;i++)
            {
                float[] data=SoundWave.Generate((SoundKind)i);
                clips[i]=AudioClip.Create("Q90_"+(SoundKind)i,data.Length,1,SoundWave.Rate,false);
                if(!clips[i].SetData(data,0))throw new System.InvalidOperationException("Audio PCM upload failed");
            }
            ambience=Voice("Crowd ambience",false);ambience.loop=true;ambience.clip=clips[(int)SoundKind.Crowd];ambience.volume=.34f;
            for(int i=0;i<voices.Length;i++)voices[i]=Voice("Effect "+i,true);
            initialized=true;
        }
        private AudioSource Voice(string label,bool spatial)
        {
            var go=new GameObject(label);go.transform.SetParent(transform,false);
            var source=go.AddComponent<AudioSource>();source.playOnAwake=false;source.spatialBlend=spatial?.5f:0;
            source.minDistance=12;source.maxDistance=80;source.dopplerLevel=0;source.rolloffMode=AudioRolloffMode.Linear;
            return source;
        }
        public void Silence()
        {
            if(ambience!=null)ambience.Stop();
            foreach(var voice in voices)if(voice!=null)voice.Stop();
        }
        public void Sync(Match match,bool suspended)
        {
            if(!initialized)return;
            if(generation!=match.Sounds.Generation)
            {Silence();generation=match.Sounds.Generation;cursor=0;nextVoice=0;}
            if(suspended)
            {Silence();cursor=match.Sounds.Latest;return;}
            if(match.Phase!=MatchPhase.Finished&&match.Phase!=MatchPhase.HalfTime)
            {if(!ambience.isPlaying)ambience.Play();}
            else if(ambience.isPlaying)ambience.Stop();
            while(match.Sounds.Read(ref cursor,out var e))
            {
                var voice=voices[nextVoice];nextVoice=(nextVoice+1)%voices.Length;
                voice.Stop();voice.clip=clips[(int)e.Kind];voice.transform.position=BroadcastCameraView.World(e.Point);
                voice.volume=(float)(.35+.45*e.Strength);voice.pitch=e.Kind==SoundKind.Kick?(float)(.93+.13*e.Strength):1;
                voice.Play();Played++;
            }
        }
        private void OnDisable()=>Silence();
        private void OnDestroy(){Silence();foreach(var clip in clips)if(clip!=null)Destroy(clip);}
    }
}
