using System.Collections.Generic;
using Quadra90.Core;
using UnityEngine;
using UnityEngine.Rendering;

namespace Quadra90.Presentation
{
    // Original low-detail bowl. Static stand meshes and batched crowd silhouettes,
    // not commercial stadium art. No per-spectator GameObject or animation graph.
    public sealed class StadiumView : MonoBehaviour
    {
        private StadiumLayout layout;
        private readonly List<Mesh> ownedMeshes=new List<Mesh>();
        private Mesh crowdMesh;
        private Material standMaterial;
        private Material[] crowdMaterials;
        private readonly List<Matrix4x4>[] batches={new List<Matrix4x4>(),new List<Matrix4x4>(),new List<Matrix4x4>(),new List<Matrix4x4>(),new List<Matrix4x4>()};
        private readonly List<Matrix4x4[]>[] chunks={new List<Matrix4x4[]>(),new List<Matrix4x4[]>(),new List<Matrix4x4[]>(),new List<Matrix4x4[]>(),new List<Matrix4x4[]>()};
        private int quality=-1;
        public void Build(Material concrete,Material[] spectators)
        {
            if(concrete==null||spectators==null||spectators.Length!=5)throw new System.ArgumentException("stadium materials");
            standMaterial=concrete;crowdMaterials=spectators;
            layout=new StadiumLayout();
            // One combined mesh per side; no stand collider.
            for(int side=0;side<4;side++)
            {
                var vertices=new List<Vector3>();var triangles=new List<int>();
                foreach(var row in layout.Rows)if(row.Side==side)
                    Box(vertices,triangles,World(row.Center),new Vector3((float)row.Size.X,(float)row.Size.Y,(float)row.Size.Z));
                var mesh=MakeMesh("Stand "+side,vertices,triangles);
                var go=new GameObject("Stand "+side);go.transform.SetParent(transform,false);
                go.AddComponent<MeshFilter>().sharedMesh=mesh;go.AddComponent<MeshRenderer>().sharedMaterial=standMaterial;
            }
            // A single 24-triangle, two-block silhouette; never a close-up model.
            var v=new List<Vector3>();var t=new List<int>();
            Box(v,t,new Vector3(0,.22f,0),new Vector3(.31f,.44f,.24f));Box(v,t,new Vector3(0,.53f,0),new Vector3(.19f,.18f,.19f));
            crowdMesh=MakeMesh("Crowd silhouette",v,t);
            SetQuality(1);
        }
        private Mesh MakeMesh(string name,List<Vector3> v,List<int> t)
        {
            var m=new Mesh{name=name};m.SetVertices(v);m.SetTriangles(t,0);m.RecalculateNormals();m.RecalculateBounds();ownedMeshes.Add(m);return m;
        }
        private static Vector3 World(Vec3 p)=>BroadcastCameraView.World(p);
        private static void Box(List<Vector3> v,List<int> t,Vector3 p,Vector3 size)
        {
            // Separate vertices per face for hard edges.
            Vector3 h=size*.5f;
            Vector3[] c={p+new Vector3(-h.x,-h.y,-h.z),p+new Vector3(h.x,-h.y,-h.z),p+new Vector3(h.x,h.y,-h.z),p+new Vector3(-h.x,h.y,-h.z),p+new Vector3(-h.x,-h.y,h.z),p+new Vector3(h.x,-h.y,h.z),p+new Vector3(h.x,h.y,h.z),p+new Vector3(-h.x,h.y,h.z)};
            int[,] faces={{0,3,2,1},{4,5,6,7},{0,4,7,3},{1,2,6,5},{3,7,6,2},{0,1,5,4}};
            for(int f=0;f<6;f++){int n=v.Count;for(int i=0;i<4;i++)v.Add(c[faces[f,i]]);t.Add(n);t.Add(n+1);t.Add(n+2);t.Add(n);t.Add(n+2);t.Add(n+3);}
        }
        public void SetQuality(int tier)
        {
            tier=Mathf.Clamp(tier,0,2);if(layout==null||quality==tier)return;quality=tier;
            for(int i=0;i<5;i++){batches[i].Clear();chunks[i].Clear();}
            foreach(var seat in layout.Seats)
            {
                if(!StadiumLayout.Visible(seat,tier))continue;
                Vector3 p=World(seat.Position);
                Vector3 toward=new Vector3(-p.x,0,-p.z);
                var rotation=Quaternion.LookRotation(toward,Vector3.up);
                batches[seat.Palette].Add(Matrix4x4.TRS(p,rotation,Vector3.one));
            }
            for(int i=0;i<5;i++)
                for(int j=0;j<batches[i].Count;j+=1023)
                    chunks[i].Add(batches[i].GetRange(j,Mathf.Min(1023,batches[i].Count-j)).ToArray());
        }
        private void LateUpdate()
        {
            if(crowdMesh==null||crowdMaterials==null)return;
            if(!SystemInfo.supportsInstancing)return;
            for(int i=0;i<5;i++)
                foreach(var chunk in chunks[i])
                    Graphics.DrawMeshInstanced(crowdMesh,0,crowdMaterials[i],chunk,chunk.Length,null,ShadowCastingMode.Off,false,gameObject.layer);
        }
        private void OnDestroy(){foreach(var m in ownedMeshes)if(m!=null)Destroy(m);ownedMeshes.Clear();}
    }
}
