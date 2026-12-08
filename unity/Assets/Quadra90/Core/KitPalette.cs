using System;
namespace Quadra90.Core
{
    public enum KitZone { Other, Shirt, Shorts, Socks }
    // Fictional palettes only. Colors are diagnostic inputs, not a proof
    // of readability under camera, URP lighting or on a particular device.
    public static class KitPalette
    {
        public static int Index(int team,bool keeper)=>team+(keeper?2:0);
        public static KitZone Zone(string material)
        {
            if(string.IsNullOrEmpty(material))return KitZone.Other;
            if(material.IndexOf("jersey",StringComparison.OrdinalIgnoreCase)>=0)return KitZone.Shirt;
            if(material.IndexOf("shorts",StringComparison.OrdinalIgnoreCase)>=0)return KitZone.Shorts;
            if(material.IndexOf("socks",StringComparison.OrdinalIgnoreCase)>=0)return KitZone.Socks;
            return KitZone.Other;
        }
        private static readonly Vec3[] Shirts={
            new Vec3(.94,.90,.76),new Vec3(.12,.24,.68),new Vec3(1,.57,.08),new Vec3(.73,.12,.52)
        };
        private static readonly Vec3[] Shorts={
            new Vec3(.11,.14,.20),new Vec3(.88,.91,.96),new Vec3(.21,.14,.10),new Vec3(.14,.10,.22)
        };
        private static readonly Vec3[] Socks={
            new Vec3(.94,.90,.76),new Vec3(.20,.32,.79),new Vec3(1,.63,.18),new Vec3(.85,.23,.63)
        };
        public static Vec3 Color(int index,KitZone zone)
        {
            if(index<0||index>=4)throw new ArgumentOutOfRangeException(nameof(index));
            switch(zone)
            {
                case KitZone.Shirt:return Shirts[index];
                case KitZone.Shorts:return Shorts[index];
                case KitZone.Socks:return Socks[index];
                default:throw new ArgumentOutOfRangeException(nameof(zone));
            }
        }
    }
}
