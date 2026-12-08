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
        private const string Running="Q90SmokeRunning", Errors="Q90SmokeErrors", Proof="Q90SmokeProof";
        private static double started;
        private static long ticks;
        private static int frames, commands, offscreen;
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
            string[] roots={"Assets/Quadra90","Packages","ProjectSettings"};
            foreach(string root in roots)
                foreach(string f in Directory.GetFiles(root,"*",SearchOption.AllDirectories).OrderBy(x=>x,StringComparer.Ordinal))
                    if(f.EndsWith(".cs")||f.EndsWith(".json")||f.EndsWith(".asset")||f.EndsWith(".glb")||f.EndsWith(".unity")||f.EndsWith(".mat"))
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
        [MenuItem("Quadra 90/Android/2 - Run editor smoke")]
        public static void StartSmoke()
        {
            if(EditorApplication.isPlayingOrWillChangePlaymode)throw new InvalidOperationException("Stop Play Mode");
            Preflight();
            if(!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())return;
            var scene=EditorSceneManager.OpenScene(Scene);
            var root=scene.GetRootGameObjects().SelectMany(x=>x.GetComponentsInChildren<MatchPrototypeView>(true)).Single();
            if(!root.HasAnatomicalAssets||!root.HasLodImports)throw new InvalidOperationException("Regenerate scene with all imported models");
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
                started=EditorApplication.timeSinceStartup;ticks=0;frames=0;commands=0;offscreen=0;view=null;camera=null;ball=null;
                EditorApplication.update-=Probe;EditorApplication.update+=Probe;
            }
            else if(state==PlayModeStateChange.ExitingPlayMode)
            {
                EditorApplication.update-=Probe;
                SessionState.SetBool(Running,false);
            }
        }
        private static void Finish(bool ok,string reason)
        {
            EditorApplication.update-=Probe;
            SessionState.SetBool(Running,false);
            if(ok)
            {
                SessionState.SetString(Proof,Fingerprint());
                Debug.Log($"Q90_EDITOR_SMOKE_PASS ticks={ticks} frames={frames} commands={commands} {reason}");
            }
            else {SessionState.EraseString(Proof);Debug.LogError("Q90_EDITOR_SMOKE_FAIL "+reason);}
            EditorApplication.isPlaying=false;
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
                if(motion.Length!=22||motion.Any(x=>!x.HasSharedLod||!x.HasAnimationGraph)){Finish(false,"22 skinned rigs with shared LOD not bound");return;}
                camera=Camera.main;ball=view.transform.Find("Ball");
                if(camera==null||ball==null){Finish(false,"missing camera/ball");return;}
            }
            ticks=view.Model.TickNumber;
            frames++;
            view.SetIntent(ticks<140?Vector2.right:ticks<300?Vector2.up:Vector2.left,ticks<140);
            if(view.Model.Owner==view.Model.User&&!view.Model.Buffer.Pending&&ticks%37==0&&view.QueueAction("shoot",Vector2.right,.65))commands++;
            var projected=camera.WorldToViewportPoint(ball.position);
            if(projected.z<=0||projected.x<0||projected.x>1||projected.y<0||projected.y>1)offscreen++;
            if(ticks>=600)Finish(commands>0&&frames>30&&offscreen==0,"offscreen_ball_frames="+offscreen);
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
