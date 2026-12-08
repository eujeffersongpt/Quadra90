using System;
using UnityEngine;
namespace Quadra90.Presentation
{
    // Only meshes are borrowed from LOD imports. The full athlete's bones,
    // materials and single animation graph are kept for all detail levels.
    public static class SharedLodMeshes
    {
        private static string Path(Transform root,Transform node)
        {
            if(node==root)return "";
            if(node==null||node.parent==null)throw new InvalidOperationException("Bone outside athlete root");
            return Path(root,node.parent)+"/"+node.name;
        }
        public static Mesh[][] Validate(GameObject full,GameObject[] lods)
        {
            if(full==null||lods==null||lods.Length!=2||lods[0]==null||lods[1]==null)throw new ArgumentException("Two reduced imports required");
            var reference=full.GetComponentsInChildren<SkinnedMeshRenderer>(true);
            if(reference.Length==0)throw new InvalidOperationException("Full mesh has no skin");
            var result=new Mesh[3][];
            result[0]=new Mesh[reference.Length];
            for(int r=0;r<reference.Length;r++)result[0][r]=reference[r].sharedMesh;
            for(int level=1;level<=2;level++)
            {
                var other=lods[level-1].GetComponentsInChildren<SkinnedMeshRenderer>(true);
                if(other.Length!=reference.Length)throw new InvalidOperationException("LOD renderer count mismatch");
                result[level]=new Mesh[reference.Length];
                for(int r=0;r<reference.Length;r++)
                {
                    var a=reference[r];var b=other[r];
                    if(Path(full.transform,a.transform)!=Path(lods[level-1].transform,b.transform)||a.bones.Length!=b.bones.Length||a.sharedMesh.subMeshCount!=b.sharedMesh.subMeshCount)
                        throw new InvalidOperationException("LOD hierarchy/submesh mismatch");
                    if(a.sharedMaterials.Length!=b.sharedMaterials.Length)throw new InvalidOperationException("LOD material count mismatch");
                    for(int i=0;i<a.sharedMaterials.Length;i++)if(a.sharedMaterials[i]==null||b.sharedMaterials[i]==null||a.sharedMaterials[i].name!=b.sharedMaterials[i].name)
                        throw new InvalidOperationException("LOD material order mismatch");
                    var bindA=a.sharedMesh.bindposes;var bindB=b.sharedMesh.bindposes;
                    if(bindA.Length!=bindB.Length||bindA.Length!=a.bones.Length)throw new InvalidOperationException("LOD bind-pose count mismatch");
                    for(int i=0;i<a.bones.Length;i++)
                    {
                        if(Path(full.transform,a.bones[i])!=Path(lods[level-1].transform,b.bones[i]))throw new InvalidOperationException("LOD bone order mismatch");
                        for(int j=0;j<16;j++)if(Mathf.Abs(bindA[i][j]-bindB[i][j])>.0002f)throw new InvalidOperationException("LOD bind pose differs");
                    }
                    if(b.sharedMesh.vertexCount>=a.sharedMesh.vertexCount)throw new InvalidOperationException("LOD did not reduce vertices");
                    result[level][r]=b.sharedMesh;
                }
            }
            return result;
        }
    }
}
