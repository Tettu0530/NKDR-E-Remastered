// Adds what particle models cannot do to BDArmory nuclear explosions that use nuke-fx models:
// a screen-filling flash, a long-lasting light, a refracting shock front, and sound and shake that
// arrive with distance. Purely visual/audio: damage, yield and blast timing are never touched.
using System;
using System.Linq;
using System.Reflection;
using CameraFXModules;
using HarmonyLib;
using UnityEngine;
using UnityEngine.UI;

[assembly: AssemblyTitle("NukeFx")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: KSPAssembly("NukeFx", 1, 0)]

namespace NukeFx
{
    static class Settings
    {
        public static float Flash = 1f, Light = 1f, Distortion = 1f, Sound = 1f, Shake = 1f;

        public static void Load()
        {
            foreach (ConfigNode n in GameDatabase.Instance.GetConfigNodes("NUKE_FX_SETTINGS"))
            {
                n.TryGetValue("flash", ref Flash);
                n.TryGetValue("light", ref Light);
                n.TryGetValue("distortion", ref Distortion);
                n.TryGetValue("sound", ref Sound);
                n.TryGetValue("shake", ref Shake);
            }
            Flash = Mathf.Clamp01(Flash);
        }
    }

    [KSPAddon(KSPAddon.Startup.MainMenu, true)]
    public class Installer : MonoBehaviour
    {
        void Start()
        {
            try
            {
                Settings.Load();
                Type nuke = AssemblyLoader.loadedAssemblies.Select(a => a.assembly.GetType("BDArmory.FX.NukeFX", false))
                    .FirstOrDefault(t => t != null);
                MethodInfo target = nuke == null ? null : AccessTools.Method(nuke, "CreateExplosion");
                if (target == null)
                {
                    Debug.LogWarning("[NukeFx] BDArmory's NukeFX.CreateExplosion was not found; plugin effects are off.");
                    return;
                }
                new Harmony("nuke-fx").Patch(target,
                    new HarmonyMethod(typeof(Installer), nameof(Before)), new HarmonyMethod(typeof(Installer), nameof(After)));
                Debug.Log("[NukeFx] ready; distortion shader " + (ShockFront.FindShader() != null ? "found" : "not found"));
            }
            catch (Exception e) { Debug.LogError("[NukeFx] could not start: " + e); }
        }

        static bool IsOurs(string flashModel) => flashModel != null && flashModel.StartsWith("nuke-fx/", StringComparison.Ordinal);

        // The stock code plays the boom at once, whatever the distance. Silence that copy and play it on arrival.
        static void Before(ref string blastSound, string flashModel, out AudioClip __state)
        {
            __state = null;
            if (!IsOurs(flashModel) || Settings.Sound <= 0f || string.IsNullOrEmpty(blastSound)) return;
            __state = GameDatabase.Instance.GetAudioClip(blastSound);
            if (__state != null) blastSound = "";
        }

        static void After(Vector3 position, float Yield, string flashModel, AudioClip __state)
        {
            if (!IsOurs(flashModel) || !HighLogic.LoadedSceneIsFlight) return;
            try { new GameObject("NukeFx blast").AddComponent<Blast>().Begin(position, Yield, __state); }
            catch (Exception e) { Debug.LogError("[NukeFx] effect failed: " + e); }
        }
    }

    /// <summary>One explosion. Anchored to the ground so floating-origin shifts do not move it.</summary>
    public class Blast : MonoBehaviour
    {
        const float SoundSpeed = 340f, EndTime = 240f;      // long enough for the sound to cover 80 km

        CelestialBody body;
        double lat, lon, alt;
        float start, size, air, pace, frontPace;
        bool arrived;
        Light glow;
        ShockFront front;
        AudioClip clip;
        AudioSource crack, rumble;

        float Age => Time.time - start;

        public void Begin(Vector3 position, float yieldKt, AudioClip boom)
        {
            body = FlightGlobals.currentMainBody;
            body.GetLatLonAlt(position, out lat, out lon, out alt);
            start = Time.time;
            size = Mathf.Pow(Mathf.Max(yieldKt, 0.001f) / 1200f, 1f / 3f);   // blast effects scale with the cube root of yield
            air = Mathf.Clamp01((float)(FlightGlobals.getStaticPressure(position) / 101.325));
            pace = Curves.Pace(size);
            frontPace = Curves.FrontPace(size);
            clip = boom;
            transform.position = position;

            if (Settings.Light > 0f)
            {
                glow = new GameObject("glow").AddComponent<Light>();
                glow.transform.SetParent(transform, false);
                glow.type = LightType.Point;
                glow.range = 40000f * size;
                glow.shadows = LightShadows.None;
                glow.renderMode = LightRenderMode.ForcePixel;
                glow.intensity = 0f;
            }
            if (Settings.Distortion > 0f && air > 0.02f) front = ShockFront.Create(transform);

            GameEvents.onGamePause.Add(OnPause);
            GameEvents.onGameUnpause.Add(OnUnpause);
            LateUpdate();
        }

        void LateUpdate()
        {
            if (body == null || body != FlightGlobals.currentMainBody || Age > EndTime) { Destroy(gameObject); return; }
            transform.position = body.GetWorldSurfacePosition(lat, lon, alt);
            Vector3 up = body.GetSurfaceNVector(lat, lon);
            Camera cam = CurrentCamera();
            if (cam == null) return;
            Vector3 eye = cam.transform.position, ball = transform.position + up * (size * (350f + 60f * Mathf.Min(Age / pace, 9f)));
            float dist = Vector3.Distance(eye, transform.position);

            if (glow != null)
            {
                glow.transform.position = ball;
                float q = Curves.Light(Age / pace);
                glow.intensity = 7f * Settings.Light * q;
                glow.color = Curves.Heat(Age / pace);
                glow.enabled = q > 0.001f;
            }
            if (Settings.Flash > 0f && Age <= Curves.FlashEnd * pace && !MapView.MapIsEnabled)
                Veil.Raise(Curves.Heat(Age / pace * 0.6f), Curves.Flash(Age / pace) * Settings.Flash * Exposure(cam, ball, dist));
            if (front != null) front.Set(Curves.FrontRadius(Age / frontPace) * size * Mathf.Max(air, 0.3f), 1f - Mathf.Clamp01(Age / frontPace / Curves.FrontLife));
            if (!arrived && Age * SoundSpeed >= dist) { arrived = true; Arrive(dist, eye); }
        }

        static Camera CurrentCamera()
        {
            bool inside = CameraManager.Instance != null && (CameraManager.Instance.currentCameraMode == CameraManager.CameraMode.IVA
                || CameraManager.Instance.currentCameraMode == CameraManager.CameraMode.Internal);
            // The internal camera lives in its own space, so distances always use the flight camera.
            insideView = inside;
            return FlightCamera.fetch != null ? FlightCamera.fetch.mainCamera : null;
        }
        static bool insideView;

        /// <summary>How much the viewer is dazzled: distance, where they look, and whether terrain is in the way.</summary>
        float Exposure(Camera cam, Vector3 ball, float dist)
        {
            float e = 1.7f * Mathf.Exp(-dist / (26000f * size));
            float facing = Vector3.Dot(cam.transform.forward, (ball - cam.transform.position).normalized);
            e *= Mathf.Lerp(0.35f, 1f, Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(-0.3f, 0.75f, facing)));
            if (Physics.Linecast(cam.transform.position, ball, 1 << 15)) e *= 0.4f;
            if (insideView) e *= 0.75f;
            return Mathf.Clamp(e, 0f, 0.97f);
        }

        void Arrive(float dist, Vector3 eye)
        {
            float airHere = Mathf.Clamp01((float)(FlightGlobals.getStaticPressure(eye) / 101.325));
            float power = Mathf.Sqrt(airHere * air) * Mathf.Exp(-dist / (14000f * size));
            if (power < 0.01f) return;
            if (clip != null)
            {
                float vol = Mathf.Clamp01(power * 1.4f) * Settings.Sound * GameSettings.SHIP_VOLUME;
                float cutoff = Mathf.Lerp(12000f, 500f, Mathf.Clamp01(dist / 12000f));      // air eats the treble
                crack = Play("crack", vol, 0.85f, cutoff, 0f);
                rumble = Play("rumble", vol * 0.8f, 0.45f, cutoff * 0.35f, 0.9f);
            }
            if (Settings.Shake > 0f && CameraFX.Instance != null && CameraFX.Instance.FX != null)
            {
                var wobble = new Wobble("nukefx", 1.6f * power * Settings.Shake, 14f, WobbleModes.All,
                    Views.FlightExternal | Views.FlightInternal, UnityEngine.Random.value * 100f, 0.7f, 0.25f);
                CameraFX.Instance.FX.AddFX(new Fade(wobble, 2f + 3.5f * power, 2f));
            }
        }

        AudioSource Play(string label, float volume, float pitch, float cutoff, float delay)
        {
            var go = new GameObject(label);
            go.transform.SetParent(transform, false);
            AudioSource s = go.AddComponent<AudioSource>();
            go.AddComponent<AudioLowPassFilter>().cutoffFrequency = Mathf.Max(cutoff, 120f);
            s.clip = clip; s.volume = Mathf.Clamp01(volume); s.pitch = pitch; s.spatialBlend = 0f; s.priority = 10;
            s.PlayDelayed(delay);
            return s;
        }

        void OnPause() { if (crack) crack.Pause(); if (rumble) rumble.Pause(); }
        void OnUnpause() { if (crack) crack.UnPause(); if (rumble) rumble.UnPause(); }

        void OnDestroy()
        {
            GameEvents.onGamePause.Remove(OnPause);
            GameEvents.onGameUnpause.Remove(OnUnpause);
            if (front != null) front.Dispose();
        }
    }

    /// <summary>The white-out. All blasts share one overlay and only the strongest shows, so a salvo does not strobe.</summary>
    class Veil : MonoBehaviour
    {
        static Veil fetch;
        Image image;
        Color hot = Color.white;
        float wanted;

        public static void Raise(Color color, float strength)
        {
            if (fetch == null) fetch = Make();
            if (strength <= fetch.wanted) return;
            fetch.wanted = strength;
            fetch.hot = color;
        }

        static Veil Make()
        {
            var canvas = new GameObject("NukeFx flash");
            Canvas c = canvas.AddComponent<Canvas>();
            c.renderMode = RenderMode.ScreenSpaceOverlay;
            c.sortingOrder = -100;
            var child = new GameObject("veil");
            child.transform.SetParent(canvas.transform, false);
            Image i = child.AddComponent<Image>();
            i.raycastTarget = false;                        // never swallow clicks
            i.rectTransform.anchorMin = Vector2.zero;
            i.rectTransform.anchorMax = Vector2.one;
            i.rectTransform.offsetMin = i.rectTransform.offsetMax = Vector2.zero;
            i.color = Color.clear;
            Veil v = canvas.AddComponent<Veil>();
            v.image = i;
            return v;
        }

        // Each blast raises the level once per frame; show what was asked for, then start over.
        void LateUpdate()
        {
            if (wanted <= 0f) { Destroy(gameObject); fetch = null; return; }
            image.color = new Color(hot.r, hot.g, hot.b, Mathf.Clamp01(wanted));
            wanted = 0f;
        }
    }

    /// <summary>Time curves, in seconds after detonation. Free of Unity scene calls so they can be checked outside the game.</summary>
    public static class Curves
    {
        public const float FlashEnd = 3.4f, FrontLife = 13f;

        // How much slower than the 1200 kt reference a blast plays out. Mid-size warheads keep the reference timing.
        // build_big.py uses the same numbers for its sprites: 1.4 for 15 Mt, 1.7 for 50 Mt, 0.35 and 0.15 for 1.5 kt.
        public static float Pace(float size) => size > 1.05f ? Mathf.Pow(size, 0.42f) : size < 0.3f ? 0.35f : 1f;
        public static float FrontPace(float size) => size > 1.05f ? Mathf.Pow(size, 0.42f) : size < 0.3f ? 0.15f : 1f;

        static float Keys(float t, params float[] k)
        {
            if (t <= k[0]) return k[1];
            for (int i = 2; i < k.Length; i += 2)
                if (t <= k[i])
                {
                    float q = (t - k[i - 2]) / (k[i] - k[i - 2]);
                    q = q * q * (3f - 2f * q);
                    return k[i - 1] + (k[i + 1] - k[i - 1]) * q;
                }
            return k[k.Length - 1];
        }

        // double pulse: the shock briefly hides the fireball, then it shines through again
        public static float Flash(float t) => Keys(t, 0f, 1f, 0.06f, 1f, 0.2f, 0.72f, 0.5f, 1f, 1.1f, 1f, 2.2f, 0.35f, FlashEnd, 0f);
        public static float Light(float t) => Keys(t, 0f, 1f, 0.06f, 1f, 0.2f, 0.45f, 0.6f, 1f, 1.5f, 0.9f, 4f, 0.38f, 9f, 0.08f, 16f, 0f);

        public static Color Heat(float t) => new Color(1f, Keys(t, 0f, 1f, 1.5f, 0.97f, 4f, 0.78f, 9f, 0.48f, 16f, 0.35f),
            Keys(t, 0f, 1f, 1.5f, 0.90f, 4f, 0.48f, 9f, 0.18f, 16f, 0.10f));

        // Same growth as the thin ring in b83-shock.mu, so the refraction sits on the visible line.
        public static float FrontRadius(float t)
        {
            float q = Mathf.Min(1f, t / FrontLife);
            return 0.95f * 450f * (1f + 9f * q * q * (3f - 2f * q));
        }
    }

    /// <summary>Expanding sphere drawn with Waterfall's distortion shader, which bends the picture behind it.</summary>
    class ShockFront
    {
        static Mesh sphere;
        readonly GameObject go;
        readonly Material mat;

        ShockFront(GameObject g, Material m) { go = g; mat = m; }

        public static Shader FindShader()
        {
            Type loader = AssemblyLoader.loadedAssemblies.Select(a => a.assembly.GetType("Waterfall.ShaderLoader", false))
                .FirstOrDefault(t => t != null);
            MethodInfo get = loader?.GetMethod("GetShader", new[] { typeof(string) });
            try { return get?.Invoke(null, new object[] { "Waterfall/Distortion (Dynamic)" }) as Shader; }
            catch (TargetInvocationException) { return null; }
        }

        public static ShockFront Create(Transform parent)
        {
            Shader sh = FindShader();
            if (sh == null) return null;
            var m = new Material(sh);
            Texture noise = GameDatabase.Instance.GetTexture("Waterfall/FX/fx-noise-1", false);
            if (noise != null) { m.SetTexture("_DistortionTex", noise); m.SetTextureScale("_DistortionTex", new Vector2(6f, 3f)); }
            foreach (string zero in new[] { "_Blur", "_Swirl", "_Highlight", "_ExpandLinear", "_ExpandSquare", "_ExpandBounded",
                "_ExpandOffset", "_Falloff", "_FadeIn", "_FadeOut" })
                m.SetFloat(zero, 0f);
            m.SetFloat("_TileX", 6f); m.SetFloat("_TileY", 3f);
            m.SetFloat("_SpeedX", 0f); m.SetFloat("_SpeedY", 2f);
            m.SetFloat("_Fresnel", 0.3f);
            m.SetFloat("_FresnelInvert", 4f);               // bend at the limb, leave the middle clear
            var g = new GameObject("shock front") { layer = 1 };
            g.transform.SetParent(parent, false);
            g.AddComponent<MeshFilter>().sharedMesh = sphere != null ? sphere : sphere = MakeSphere(96, 48);
            MeshRenderer r = g.AddComponent<MeshRenderer>();
            r.sharedMaterial = m;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            r.receiveShadows = false;
            return new ShockFront(g, m);
        }

        public void Set(float radius, float strength)
        {
            if (go == null) return;
            go.SetActive(strength > 0.01f);
            go.transform.localScale = Vector3.one * radius;
            mat.SetFloat("_Strength", 0.35f * Settings.Distortion * Mathf.Sqrt(strength));
        }

        public void Dispose() { if (mat != null) UnityEngine.Object.Destroy(mat); }

        static Mesh MakeSphere(int around, int rows)
        {
            var v = new Vector3[(around + 1) * (rows + 1)];
            var uv = new Vector2[v.Length];
            var tri = new int[around * rows * 6];
            int n = 0, k = 0;
            for (int y = 0; y <= rows; y++)
                for (int x = 0; x <= around; x++, n++)
                {
                    float a = 2f * Mathf.PI * x / around, b = Mathf.PI * y / rows;
                    v[n] = new Vector3(Mathf.Sin(b) * Mathf.Cos(a), Mathf.Cos(b), Mathf.Sin(b) * Mathf.Sin(a));
                    uv[n] = new Vector2((float)x / around, (float)y / rows);
                    if (x == around || y == rows) continue;
                    int i = n, j = n + around + 1;
                    tri[k++] = i; tri[k++] = i + 1; tri[k++] = j;
                    tri[k++] = i + 1; tri[k++] = j + 1; tri[k++] = j;
                }
            var m = new Mesh { name = "NukeFx sphere", vertices = v, normals = v, uv = uv, triangles = tri };
            m.colors = Enumerable.Repeat(Color.white, v.Length).ToArray();
            m.RecalculateTangents();
            m.RecalculateBounds();
            return m;
        }
    }
}
