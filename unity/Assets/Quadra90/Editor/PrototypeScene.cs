using System;
using System.IO;
using Quadra90.Presentation;
using Quadra90.Core;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Quadra90.Editor
{
    // Explicit menu or -executeMethod on an authorized, licensed editor only.
    // Never auto-runs when Unity is installed/imported.
    public static class PrototypeScene
    {
        private const string Root="Assets/Quadra90/Generated";
        private const string ScenePath=Root+"/DiagnosticMatch.unity";
        [MenuItem("Quadra 90/Create diagnostic match (U0.4 B)")]
        public static void Create()
        {
            if(!(GraphicsSettings.currentRenderPipeline is UniversalRenderPipelineAsset))
                throw new InvalidOperationException("Create a URP Asset (with Universal Renderer) and assign it in Graphics and active Quality settings first.");
            if(!Application.isBatchMode&&!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())return;
            Directory.CreateDirectory(Root);AssetDatabase.Refresh();
            Shader shader=Shader.Find("Universal Render Pipeline/Lit");
            if(shader==null)throw new InvalidOperationException("URP Lit shader unavailable");
            var materials=new Material[]{
                MaterialAsset("TurfA",new Color(.119f,.259f,.078f),shader),
                MaterialAsset("TurfB",new Color(.153f,.308f,.092f),shader),
                MaterialAsset("Line",new Color(.9f,.92f,.86f),shader),
                KitMaterial(0,KitZone.Shirt,shader),
                KitMaterial(1,KitZone.Shirt,shader),
                KitMaterial(2,KitZone.Shirt,shader),
                KitMaterial(3,KitZone.Shirt,shader),
                MaterialAsset("Ball",new Color(.94f,.94f,.91f),shader),
                MaterialAsset("Selection",new Color(.86f,.95f,.26f),shader)
            };
            var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var cam=new GameObject("Broadcast Camera");
            cam.tag="MainCamera";cam.AddComponent<Camera>().nearClipPlane=.1f;cam.GetComponent<Camera>().farClipPlane=180;
            cam.AddComponent<AudioListener>();var view=cam.AddComponent<BroadcastCameraView>();
            var sun=new GameObject("Sun").AddComponent<Light>();sun.type=LightType.Directional;sun.intensity=1.1f;sun.shadows=LightShadows.Soft;
            sun.transform.rotation=Quaternion.Euler(45,-35,0);
            RenderSettings.ambientLight=new Color(.52f,.57f,.62f);
            var game=new GameObject("Quadra90 Diagnostic Match").AddComponent<MatchPrototypeView>();
            game.Configure(view,materials);
            var shorts=new Material[4];var socks=new Material[4];
            for(int i=0;i<4;i++){shorts[i]=KitMaterial(i,KitZone.Shorts,shader);socks[i]=KitMaterial(i,KitZone.Socks,shader);}
            game.ConfigureKits(shorts,socks);
            ConfigureAthleteLibrary(game);
            var crowd=new Material[]{
                MaterialAsset("CrowdA",new Color(.15f,.32f,.21f),shader),MaterialAsset("CrowdB",new Color(.13f,.24f,.48f),shader),
                MaterialAsset("CrowdC",new Color(.72f,.71f,.62f),shader),MaterialAsset("CrowdD",new Color(.46f,.16f,.19f),shader),
                MaterialAsset("CrowdE",new Color(.18f,.20f,.23f),shader)
            };
            foreach(var mat in crowd){mat.enableInstancing=true;EditorUtility.SetDirty(mat);}
            game.ConfigureStadium(MaterialAsset("Concrete",new Color(.32f,.35f,.38f),shader),crowd);
            game.gameObject.AddComponent<MobileMatchInput>().Bind(game);
            EditorUtility.SetDirty(game);
            if(!EditorSceneManager.SaveScene(scene,ScenePath))throw new IOException("Failed to save diagnostic scene");
            EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(ScenePath,true)};
            AssetDatabase.SaveAssets();
            Debug.Log("Q90_DIAGNOSTIC_SCENE_CREATED "+ScenePath);
        }
        private static void ConfigureAthleteLibrary(MatchPrototypeView view)
        {
            const string path="Assets/Quadra90/Imported/Athlete.glb";
            var prefab=AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if(prefab==null){Debug.LogWarning("Q90_DIAGNOSTIC_ONLY: import audited Athlete.glb before creating production scene");return;}
            var assets=AssetDatabase.LoadAllAssetsAtPath(path);
            var clips=new AnimationClip[AthleteMotionView.Names.Length];
            for(int i=0;i<clips.Length;i++)
            {
                foreach(var asset in assets)
                    if(asset is AnimationClip clip&&clip.name==AthleteMotionView.Names[i]&&!clip.legacy){clips[i]=clip;break;}
                if(clips[i]==null)throw new InvalidOperationException("Missing non-legacy imported clip "+AthleteMotionView.Names[i]+"; inspect glTFast animation import settings.");
            }
            if(prefab.GetComponentsInChildren<SkinnedMeshRenderer>(true).Length==0)throw new InvalidOperationException("Imported athlete has no skin");
            view.ConfigureAthletes(prefab,clips);
            var lods=new[]{AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Quadra90/Imported/Athlete_LOD1.glb"),AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Quadra90/Imported/Athlete_LOD2.glb")};
            if(lods[0]!=null&&lods[1]!=null){SharedLodMeshes.Validate(prefab,lods);view.ConfigureLods(lods);Debug.Log("Q90_LOD_IMPORT_COMPATIBLE");}
            else Debug.LogWarning("Q90_LOD_IMPORT_MISSING");
            Debug.Log("Q90_IMPORTED_ATHLETE_CONFIGURED clips=9");
        }
        private static Material KitMaterial(int index,KitZone zone,Shader shader)
        {
            Vec3 color=KitPalette.Color(index,zone);
            return MaterialAsset("Kit"+index+"_"+zone,new Color((float)color.X,(float)color.Y,(float)color.Z),shader);
        }
        private static Material MaterialAsset(string name,Color color,Shader shader)
        {
            string path=Root+"/"+name+".mat";
            var material=AssetDatabase.LoadAssetAtPath<Material>(path);
            if(material==null){material=new Material(shader);AssetDatabase.CreateAsset(material,path);}
            material.shader=shader;material.SetColor("_BaseColor",color);material.SetFloat("_Smoothness",.1f);
            EditorUtility.SetDirty(material);return material;
        }
    }
}
