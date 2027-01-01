#!/bin/sh
# Compiles NukeFx.dll against the game's own assemblies.
set -e
cd "$(dirname "$0")"
KSP="C:/Program Files (x86)/Steam/steamapps/common/Kerbal Space Program"
M="$KSP/KSP_x64_Data/Managed"
set -- -nologo -target:library -out:NukeFx.dll -langversion:8 -optimize+ -deterministic -nostdlib -noconfig -warn:4
for a in mscorlib System System.Core Assembly-CSharp UnityEngine UnityEngine.CoreModule UnityEngine.UI UnityEngine.UIModule \
         UnityEngine.AudioModule UnityEngine.PhysicsModule UnityEngine.AnimationModule; do
  [ -f "$M/$a.dll" ] && set -- "$@" "-r:$M/$a.dll"
done
[ -f "$M/netstandard.dll" ] && set -- "$@" "-r:$M/netstandard.dll"
dotnet "C:/Program Files/dotnet/sdk/9.0.304/Roslyn/bincore/csc.dll" "$@" "-r:$KSP/GameData/000_Harmony/0Harmony.dll" NukeFx.cs Mirv.cs Fuse.cs
ls -l NukeFx.dll
