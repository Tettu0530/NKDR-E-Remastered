// A MIRV bus: once BDArmory has fired it, it lets go of its warheads one by one at a set height. Each warhead
// falls on its own ballistic path to a point on a ring around the bus's impact point and sets off a BDArmory nuke.
using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using UnityEngine;

namespace NukeFx
{
    public class ModuleMirvBus : PartModule
    {
        const string Structure = "nuke-fx bus";
        const float ArmTime = 1.5f, Interval = 0.25f, Ripple = 0.45f, MaxSideSpeed = 400f;

        [KSPField(isPersistant = true, guiActive = true, guiActiveEditor = true, guiName = "#NFX_releaseHeight"),
         UI_FloatRange(minValue = 1000f, maxValue = 10000f, stepIncrement = 500f)]
        public float releaseAltitude = 5000f;

        [KSPField(isPersistant = true, guiActive = true, guiActiveEditor = true, guiName = "#NFX_spreadRadius"),
         UI_FloatRange(minValue = 500f, maxValue = 5000f, stepIncrement = 250f)]
        public float spread = 2500f;

        [KSPField] public float yieldKt = 150f;
        [KSPField] public float thermalRadius = 500f;
        [KSPField] public float fluence = 1f;

        readonly List<Transform> loaded = new List<Transform>();
        PartModule launcher;
        PropertyInfo hasFired, source;
        float firedAt = -1f, nextAt, impactAt;
        int count, gone;

        public override void OnLoad(ConfigNode node) { BuildStructure(); }

        public override string GetInfo() => "弾頭: 6 × " + yieldKt + " kt\n投下後、設定した高度で弾頭を放出します。";

        public override void OnStart(StartState state)
        {
            BuildStructure();
            Transform model = part.transform.Find("model");
            if (model != null)
                foreach (Transform t in model)
                    if (t.name != Structure && t.gameObject.activeSelf) loaded.Add(t);
            count = loaded.Count;
            launcher = part.Modules.Cast<PartModule>().FirstOrDefault(m => m.moduleName == "MissileLauncher");
            if (launcher == null) { Debug.LogWarning("[NukeFx] MIRV bus has no MissileLauncher; it cannot be fired."); return; }
            hasFired = launcher.GetType().GetProperty("HasFired");
            source = launcher.GetType().GetProperty("SourceVessel");
        }

        /// <summary>Plate and post that hold the warheads; made from primitives, on the prefab so icons show it too.</summary>
        void BuildStructure()
        {
            Transform model = part.transform.Find("model");
            if (model == null || model.Find(Structure) != null) return;
            var root = new GameObject(Structure);
            root.transform.SetParent(model, false);
            var m = new Material(Shader.Find("KSP/Specular") ?? Shader.Find("Diffuse")) { color = new Color(0.32f, 0.33f, 0.35f) };
            Cylinder(root.transform, m, 0.76f, 0.14f, -0.33f);
            Cylinder(root.transform, m, 0.20f, 0.80f, 0.12f);
        }

        static void Cylinder(Transform parent, Material m, float radius, float height, float z)
        {
            GameObject g = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            DestroyImmediate(g.GetComponent<Collider>());
            g.transform.SetParent(parent, false);
            g.transform.localPosition = new Vector3(0f, 0f, z);
            g.transform.localRotation = Quaternion.Euler(90f, 0f, 0f);
            g.transform.localScale = new Vector3(2f * radius, height / 2f, 2f * radius);
            g.GetComponent<MeshRenderer>().sharedMaterial = m;
        }

        void FixedUpdate()
        {
            if (!HighLogic.LoadedSceneIsFlight || hasFired == null || vessel == null || vessel.packed || loaded.Count == 0) return;
            if (firedAt < 0f)
            {
                if (!(bool)hasFired.GetValue(launcher, null)) return;
                firedAt = Time.time;
            }
            if (Time.time - firedAt < ArmTime) return;

            CelestialBody body = vessel.mainBody;
            body.GetLatLonAlt(part.transform.position, out double lat, out double lon, out double alt);
            double height = alt - Ballistics.Ground(body, lat, lon);
            Vector3d v = vessel.srf_velocity, up = body.GetSurfaceNVector(lat, lon);
            double g = FlightGlobals.getGeeForceAtPosition(part.transform.position).magnitude, climb = Vector3d.Dot(v, up);
            if (gone == 0)
            {
                if (height > releaseAltitude || climb > 0d || height < 1d) return;
                impactAt = Time.time + (float)Ballistics.FallTime(height, climb, g);
                nextAt = Time.time;
                Debug.Log($"[NukeFx] MIRV release at {height:F0} m, {loaded.Count} warheads, {impactAt - Time.time:F1} s to impact");
            }
            bool hurry = impactAt - Time.time < count * Interval + 1f;      // too low to take turns
            while (loaded.Count > 0 && (hurry || Time.time >= nextAt))
            {
                Release(body, v, up, height, g);
                nextAt += Interval;
            }
        }

        void Release(CelestialBody body, Vector3d v, Vector3d up, double height, double g)
        {
            Vector3d flat = Vector3d.Exclude(up, v);
            Vector3d ahead = flat.magnitude > 1d ? flat.normalized : Vector3d.Exclude(up, body.transform.up).normalized;
            double left = Math.Max(impactAt - Time.time, 0.5d), a = 2d * Math.PI * gone / count;
            Vector3d ring = (ahead * Math.Cos(a) + Vector3d.Cross(up, ahead) * Math.Sin(a)) * Math.Min(spread, MaxSideSpeed * left);
            Vector3d speed = Ballistics.Aim(flat, ring, up, height, left, left + Ripple * gone, g);

            Transform t = loaded[0];
            loaded.RemoveAt(0);
            gone++;
            GameObject copy = Instantiate(t.gameObject, t.position, t.rotation);
            copy.transform.localScale = t.lossyScale;
            foreach (Collider c in copy.GetComponentsInChildren<Collider>(true)) Destroy(c);
            t.gameObject.SetActive(false);
            var owner = source?.GetValue(launcher, null) as Vessel;
            copy.AddComponent<Warhead>().Begin(body, t.position, speed, this, owner != null ? owner.vesselName : vessel.vesselName);
        }
    }

    /// <summary>A falling warhead. Position is kept relative to the ground, so origin shifts and vessel switching do not matter.</summary>
    public class Warhead : MonoBehaviour
    {
        const float MaxFlight = 180f;
        CelestialBody body;
        double lat, lon, alt;
        Vector3d velocity;
        float yieldKt, radius, fluence, born;
        string owner;

        public void Begin(CelestialBody b, Vector3d position, Vector3d speed, ModuleMirvBus bus, string ownerName)
        {
            name = "nuke-fx warhead";
            body = b; velocity = speed; owner = ownerName; born = Time.time;
            yieldKt = bus.yieldKt; radius = bus.thermalRadius; fluence = bus.fluence;
            body.GetLatLonAlt(position, out lat, out lon, out alt);
        }

        void FixedUpdate()
        {
            if (body == null || body != FlightGlobals.currentMainBody || Time.time - born > MaxFlight) { Destroy(gameObject); return; }
            double dt = Time.fixedDeltaTime;
            Vector3d from = body.GetWorldSurfacePosition(lat, lon, alt), g = FlightGlobals.getGeeForceAtPosition(from);
            Vector3d to = from + velocity * dt + g * (0.5d * dt * dt);     // dense and slender: drag is left out
            velocity += g * dt;
            if (Physics.Linecast(from, to, out RaycastHit hit, 1 << 15)) { Burst(hit.point); return; }
            body.GetLatLonAlt(to, out lat, out lon, out alt);
            double ground = Ballistics.Ground(body, lat, lon);
            if (alt <= ground) Burst(body.GetWorldSurfacePosition(lat, lon, ground));
        }

        void LateUpdate()
        {
            if (body == null) return;
            transform.position = body.GetWorldSurfacePosition(lat, lon, alt) + velocity * (Time.time - Time.fixedTime);
            transform.rotation = Quaternion.LookRotation(velocity);
        }

        void Burst(Vector3d at)
        {
            enabled = false;
            Destroy(gameObject);
            Vector3 up = FlightGlobals.getUpAxis(body, at);
            try { Nuke.Explode((Vector3)at + up * 2f, yieldKt, radius, fluence, owner); }
            catch (Exception e) { Debug.LogError("[NukeFx] warhead failed: " + e); }
        }
    }

    /// <summary>Calls BDArmory's NukeFX.CreateExplosion by parameter name, so BDArmory is not a hard dependency.</summary>
    static class Nuke
    {
        static MethodInfo create;
        const string Models = "nuke-fx/b83/";

        public static void Explode(Vector3 at, float yieldKt, float radius, float fluence, string owner)
        {
            if (create == null)
                create = AssemblyLoader.loadedAssemblies.Select(a => a.assembly.GetType("BDArmory.FX.NukeFX", false))
                    .First(t => t != null).GetMethod("CreateExplosion", BindingFlags.Public | BindingFlags.Static);
            var set = new Dictionary<string, object>
            {
                ["position"] = at, ["sourceVesselName"] = owner, ["sourceWeaponName"] = "MIRV", ["delay"] = 0f,
                ["blastRadius"] = radius, ["Yield"] = yieldKt, ["thermalShock"] = fluence, ["emp"] = false,
                ["blastSound"] = "BDArmory/Models/explosion/nuke/nukeBoom", ["flashModel"] = Models + "mirv-flash",
                ["shockModel"] = Models + "mirv-shock", ["blastModel"] = Models + "mirv-blast",
                ["plumeModel"] = Models + "b83-empty", ["debrisModel"] = Models + "mirv-ground",
                ["ModelPath"] = "", ["soundPath"] = ""
            };
            create.Invoke(null, create.GetParameters().Select(p =>
                p.Name == "explosionSourceType" ? Enum.Parse(p.ParameterType, "Missile")
                : set.TryGetValue(p.Name, out object v) ? v
                : p.ParameterType.IsValueType ? (p.DefaultValue is bool b ? b : Activator.CreateInstance(p.ParameterType)) : null).ToArray());
        }
    }

    public static class Ballistics
    {
        public static double Ground(CelestialBody body, double lat, double lon)
        {
            double h = body.TerrainAltitude(lat, lon, true);
            return body.ocean ? Math.Max(h, 0d) : h;
        }

        public static double FallTime(double height, double climb, double g) =>
            (climb + Math.Sqrt(climb * climb + 2d * g * Math.Max(height, 0d))) / Math.Max(g, 0.01d);

        /// <summary>Velocity that lands `ring` away from where the bus will land (after `busTime`), `time` seconds from now.</summary>
        public static Vector3d Aim(Vector3d flat, Vector3d ring, Vector3d up, double height, double busTime, double time, double g) =>
            (flat * busTime + ring) / time + up * (0.5d * g * time - height / time);
    }
}
