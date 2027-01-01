// Air-burst fuse for BDArmory nukes: sets one off at a height above the ground (falling bombs) or after a flight time (rockets).
using System.Linq;
using System.Reflection;
using UnityEngine;

namespace NukeFx
{
    public class ModuleNukeFuse : PartModule
    {
        const float ArmTime = 1.5f;

        [KSPField(isPersistant = true, guiActive = true, guiActiveEditor = true, guiName = "#NFX_burstHeight"),
         UI_FloatRange(minValue = 0f, maxValue = 8000f, stepIncrement = 250f)]
        public float burstHeight = 0f;

        [KSPField(isPersistant = true, guiActive = true, guiActiveEditor = true, guiName = "#NFX_burstTime"),
         UI_FloatRange(minValue = 0f, maxValue = 20f, stepIncrement = 0.5f)]
        public float burstTime = 0f;

        [KSPField] public bool byHeight = false;
        [KSPField] public bool byTime = false;

        PartModule launcher;
        PropertyInfo hasFired;
        MethodInfo detonate;
        float firedAt = -1f;
        bool done;

        public override void OnStart(StartState state)
        {
            Show(nameof(burstHeight), byHeight);
            Show(nameof(burstTime), byTime);
            launcher = part.Modules.Cast<PartModule>().FirstOrDefault(m => m.moduleName == "MissileLauncher");
            if (launcher == null) return;
            hasFired = launcher.GetType().GetProperty("HasFired");
            detonate = launcher.GetType().GetMethod("Detonate", System.Type.EmptyTypes);
        }

        void Show(string field, bool on) { Fields[field].guiActive = Fields[field].guiActiveEditor = on; }

        void FixedUpdate()
        {
            if (done || !HighLogic.LoadedSceneIsFlight || hasFired == null || detonate == null || vessel == null || vessel.packed) return;
            if (firedAt < 0f)
            {
                if (!(bool)hasFired.GetValue(launcher, null)) return;
                firedAt = Time.time;
            }
            float age = Time.time - firedAt;
            if (age < ArmTime) return;
            bool go = byTime && burstTime > 0f && age >= burstTime;
            if (!go && byHeight && burstHeight > 0f)
            {
                CelestialBody body = vessel.mainBody;
                body.GetLatLonAlt(part.transform.position, out double lat, out double lon, out double alt);
                go = Vector3d.Dot(vessel.srf_velocity, body.GetSurfaceNVector(lat, lon)) < 0d
                    && alt - Ballistics.Ground(body, lat, lon) <= burstHeight;
            }
            if (!go) return;
            done = true;
            Debug.Log($"[NukeFx] fuse fired on {part.partInfo?.name} after {age:F1} s");
            detonate.Invoke(launcher, null);
        }
    }
}
