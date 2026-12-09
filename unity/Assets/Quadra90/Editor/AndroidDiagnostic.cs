using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using Quadra90.Presentation;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Quadra90.Editor
{
    // Explicit owner-operated diagnostic workflow in a properly licensed
    // editor. No auto-activation, CI editor launch, or production signing.
    [InitializeOnLoad]
    public static class AndroidDiagnostic
    {
        private const string Scene="Assets/Quadra90/Generated/DiagnosticMatch.unity";
        private const string SmokeReport="NativeEvidence/editor-smoke.json";
        private const string Running="Q90SmokeRunning", Errors="Q90SmokeErrors", Proof="Q90SmokeProof", AutoExport="Q90AutoExport";
        private static double started;
        private static long ticks;
        private static int frames, commands, offscreen, confirmedShots;
        private static long lastQueuedTick;
        private static readonly long[] seenShots=new long[22];
        [Serializable] private sealed class SmokeEvidence
        {
            public bool passed;
            public string unityVersion,graphicsDevice,reason,fingerprint;
            public long ticks;
            public int frames,queuedCommands,confirmedShots,audioEvents,offscreenBallFrames,errors;
        }
        private static MatchPrototypeView view;
        private static Camera camera;
        private static Transform ball;
        static AndroidDiagnostic()
        {
            EditorApplication.playModeStateChanged+=PlayState;
            Application.logMessageReceived+=Log;
        }
        private static string Fingerprint()
        {
            var sb=new StringBuilder(AssetDatabase.GetAssetDependencyHash(Scene).ToString());
            string[] roots={"Assets","Packages","ProjectSettings"};
            foreach(string root in roots)
                foreach(string f in Directory.GetFiles(root,"*",SearchOption.AllDirectories).OrderBy(x=>x,StringComparer.Ordinal))
                    if(!f.EndsWith(".DS_Store",StringComparison.OrdinalIgnoreCase)&&!f.EndsWith("Thumbs.db",StringComparison.OrdinalIgnoreCase))
                    {
                        using(var sha=SHA256.Create())sb.Append(f).Append(Convert.ToBase64String(sha.ComputeHash(File.ReadAllBytes(f))));
                    }
            using(var sha=SHA256.Create())return Convert.ToBase64String(sha.ComputeHash(Encoding.UTF8.GetBytes(sb.ToString())));
        }
        [MenuItem("Quadra 90/Android/1 - Configure diagnostic target")]
        public static void Configure()
        {
            if(EditorApplication.isPlayingOrWillChangePlaymode)throw new InvalidOperationException("Stop Play Mode");
            if(!BuildPipeline.IsBuildTargetSupported(BuildTargetGroup.Android,BuildTarget.Android))
                throw new InvalidOperationException("Install Android Build Support, SDK, NDK and OpenJDK in the authorized Unity Hub.");
            if(EditorUserBuildSettings.activeBuildTarget!=BuildTarget.Android)
                throw new InvalidOperationException("Switch active build target to Android first, then run this menu again.");
            PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Android,"com.quadra90.unity.diagnostic");
            PlayerSettings.productName="Quadra 90 Unity Diagnostico";
            PlayerSettings.bundleVersion="0.9.0";
            PlayerSettings.Android.bundleVersionCode=90;
            PlayerSettings.SetScriptingBackend(NamedBuildTarget.Android,ScriptingImplementation.IL2CPP);
            PlayerSettings.Android.targetArchitectures=AndroidArchitecture.ARM64|AndroidArchitecture.X86_64;
            PlayerSettings.Android.useCustomKeystore=false;
            PlayerSettings.defaultInterfaceOrientation=UIOrientation.LandscapeLeft;
            EditorUserBuildSettings.buildAppBundle=false;
            AssetDatabase.SaveAssets();
            SessionState.EraseString(Proof);
            Debug.Log("Q90_ANDROID_TARGET_CONFIGURED");
        }
        private static void Preflight()
        {
            if(EditorUserBuildSettings.activeBuildTarget!=BuildTarget.Android||!BuildPipeline.IsBuildTargetSupported(BuildTargetGroup.Android,BuildTarget.Android))
                throw new InvalidOperationException("Android target/module unavailable");
            if(!(GraphicsSettings.currentRenderPipeline is UniversalRenderPipelineAsset))throw new InvalidOperationException("URP is not active");
            if(PlayerSettings.GetApplicationIdentifier(NamedBuildTarget.Android)!="com.quadra90.unity.diagnostic")
                throw new InvalidOperationException("Configure isolated diagnostic app ID first");
            if(!File.Exists(Scene))throw new FileNotFoundException("Generate diagnostic scene first",Scene);
            foreach(string path in new[]{"Athlete.glb","Athlete_LOD1.glb","Athlete_LOD2.glb"})
                if(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Quadra90/Imported/"+path)==null)throw new InvalidOperationException("Missing imported "+path);
        }
        // Explicit request; never called by project import.
        [MenuItem("Quadra 90/Android/4 - Smoke and export diagnostic APK")]
        public static void RunPipeline()
        {
            if(EditorApplication.isPlayingOrWillChangePlaymode)throw new InvalidOperationException("Stop Play Mode");
            InvalidatePreviousSmoke();
            Configure();
            try
            {
                SessionState.SetBool(AutoExport,true);
                StartSmokeCore();
                if(!SessionState.GetBool(Running,false))SessionState.SetBool(AutoExport,false);
            }
            catch{SessionState.SetBool(AutoExport,false);throw;}
        }
        [MenuItem("Quadra 90/Android/2 - Run editor smoke")]
        public static void StartSmoke()
        {
            if(EditorApplication.isPlayingOrWillChangePlaymode)throw new InvalidOperationException("Stop Play Mode");
            InvalidatePreviousSmoke();
            StartSmokeCore();
        }
        private static void InvalidatePreviousSmoke()
        {
            // Never leave a previous PASS looking like the outcome of a cancelled or blocked run.
            SessionState.EraseString(Proof);
            SessionState.SetBool(AutoExport,false);
            // On a clean Windows import the evidence directory may not exist yet.
            Directory.CreateDirectory(Path.GetDirectoryName(SmokeReport));
            File.Delete(SmokeReport);
        }
        private static void StartSmokeCore()
        {
            Preflight();
            if(!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())return;
            var scene=EditorSceneManager.OpenScene(Scene);
            var root=scene.GetRootGameObjects().SelectMany(x=>x.GetComponentsInChildren<MatchPrototypeView>(true)).Single();
            if(!root.HasAnatomicalAssets||!root.HasLodImports||!root.HasKitMaterials)throw new InvalidOperationException("Regenerate scene with all imported models and kit materials");
            SessionState.EraseString(Proof);SessionState.SetInt(Errors,0);SessionState.SetBool(Running,true);
            EditorApplication.isPlaying=true;
        }
        private static void Log(string message,string trace,LogType kind)
        {
            if(SessionState.GetBool(Running,false)&&(kind==LogType.Error||kind==LogType.Exception||kind==LogType.Assert))
                SessionState.SetInt(Errors,SessionState.GetInt(Errors,0)+1);
        }
        private static void PlayState(PlayModeStateChange state)
        {
            if(state==PlayModeStateChange.EnteredPlayMode&&SessionState.GetBool(Running,false))
            {
                started=EditorApplication.timeSinceStartup;ticks=0;frames=0;commands=0;offscreen=0;confirmedShots=0;lastQueuedTick=-37;
                Array.Clear(seenShots,0,seenShots.Length);view=null;camera=null;ball=null;
                EditorApplication.update-=Probe;EditorApplication.update+=Probe;
            }
            else if(state==PlayModeStateChange.ExitingPlayMode)
            {
                EditorApplication.update-=Probe;
                // Manual exit before the smoke completes must not export.
                if(SessionState.GetBool(Running,false))
                {
                    SessionState.EraseString(Proof);
                    SessionState.SetBool(AutoExport,false);
                }
                SessionState.SetBool(Running,false);
            }
            else if(state==PlayModeStateChange.EnteredEditMode&&SessionState.GetBool(AutoExport,false))
            {
                SessionState.SetBool(AutoExport,false);
                if(!string.IsNullOrEmpty(SessionState.GetString(Proof,"")))
                    EditorApplication.delayCall+=()=>{try{Export();}catch(Exception e){Debug.LogException(e);}};
            }
        }
        private static void Finish(bool ok,string reason)
        {
            EditorApplication.update-=Probe;
            SessionState.SetBool(Running,false);
            SessionState.EraseString(Proof);
            try
            {
                string fingerprint=ok?Fingerprint():"";
                var evidence=new SmokeEvidence{
                    passed=ok,unityVersion=Application.unityVersion,graphicsDevice=SystemInfo.graphicsDeviceName,
                    reason=reason,fingerprint=fingerprint,ticks=ticks,frames=frames,queuedCommands=commands,
                    confirmedShots=confirmedShots,audioEvents=view==null?0:view.AudioEventsPlayed,
                    offscreenBallFrames=offscreen,errors=SessionState.GetInt(Errors,0)
                };
                Directory.CreateDirectory("NativeEvidence");
                File.WriteAllText(SmokeReport,JsonUtility.ToJson(evidence,true));
                if(ok)
                {
                    SessionState.SetString(Proof,fingerprint);
                    Debug.Log($"Q90_EDITOR_SMOKE_PASS ticks={ticks} frames={frames} commands={commands} confirmed_shots={confirmedShots} audio_events={evidence.audioEvents} {reason}");
                }
                else {SessionState.SetBool(AutoExport,false);Debug.LogError("Q90_EDITOR_SMOKE_FAIL "+reason);}
            }
            catch(Exception e){SessionState.EraseString(Proof);SessionState.SetBool(AutoExport,false);Debug.LogException(e);}
            finally{EditorApplication.isPlaying=false;}
        }
        private static void Probe()
        {
            if(!EditorApplication.isPlaying)return;
            if(EditorApplication.timeSinceStartup-started>90){Finish(false,"timeout");return;}
            if(SessionState.GetInt(Errors,0)>0){Finish(false,"runtime errors");return;}
            if(view==null)
            {
                view=UnityEngine.Object.FindFirstObjectByType<MatchPrototypeView>();
                if(view==null||!view.Ready){view=null;return;}
                var input=view.GetComponent<MobileMatchInput>();if(input!=null)input.enabled=false;
                var motion=view.GetComponentsInChildren<AthleteMotionView>(true);
                if(!view.AudioReady){Finish(false,"audio not ready");return;}
                if(motion.Length!=22||motion.Any(x=>!x.HasSharedLod||!x.HasAnimationGraph)){Finish(false,"22 skinned rigs with shared LOD not bound");return;}
                if(motion.Any(x=>!x.HasUniformZones)){Finish(false,"missing jersey/shorts/socks material mapping");return;}
                camera=Camera.main;ball=view.transform.Find("Ball");
                if(camera==null||ball==null){Finish(false,"missing camera/ball");return;}
            }
            ticks=view.Model.TickNumber;
            frames++;
            view.SetIntent(ticks<140?Vector2.right:ticks<300?Vector2.up:Vector2.left,ticks<140);
            if(view.Model.Owner==view.Model.User&&!view.Model.Buffer.Pending&&ticks-lastQueuedTick>=37&&view.QueueAction("shoot",Vector2.right,.65))
            {commands++;lastQueuedTick=ticks;}
            for(int id=0;id<11;id++)
            {
                var cue=view.Model.Players[id].Motion;
                if(cue.Kind==Quadra90.Core.MotionKind.Shoot&&cue.Sequence>seenShots[id])
                {seenShots[id]=cue.Sequence;confirmedShots++;}
            }
            var projected=camera.WorldToViewportPoint(ball.position);
            if(projected.z<=0||projected.x<0||projected.x>1||projected.y<0||projected.y>1)offscreen++;
            if(ticks>=600)Finish(commands>0&&confirmedShots>0&&view.AudioEventsPlayed>0&&frames>30&&offscreen==0,"offscreen_ball_frames="+offscreen);
        }
        [MenuItem("Quadra 90/Android/3 - Export verified diagnostic APK")]
        public static void Export()
        {
            if(EditorApplication.isPlayingOrWillChangePlaymode)throw new InvalidOperationException("Stop Play Mode");
            Preflight();
            if(SessionState.GetString(Proof,"")!=Fingerprint())throw new InvalidOperationException("Run editor smoke again on this exact project revision");
            if(PlayerSettings.Android.useCustomKeystore)throw new InvalidOperationException("Diagnostic debug signing only");
            if(EditorUserBuildSettings.buildAppBundle)throw new InvalidOperationException("APK, not AAB, required");
            Directory.CreateDirectory("Builds");
            string path="Builds/Quadra90_Unity_0.9.0_diagnostic.apk";
            if(File.Exists(path))throw new IOException("Existing diagnostic APK: archive it before rebuilding");
            var report=BuildPipeline.BuildPlayer(new BuildPlayerOptions{scenes=new[]{Scene},locationPathName=path,target=BuildTarget.Android,targetGroup=BuildTargetGroup.Android,options=BuildOptions.Development});
            if(report.summary.result!=BuildResult.Succeeded||!File.Exists(path))throw new InvalidOperationException("Android build failed: "+report.summary.result);
            using(var sha=SHA256.Create())File.WriteAllText(path+".sha256",BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(path))).Replace("-","").ToLowerInvariant()+"  "+Path.GetFileName(path)+"\n");
            Debug.Log("Q90_DIAGNOSTIC_APK_BUILT "+path+"; emulator, physical-device and visual gates still required.");
        }
    }
}
